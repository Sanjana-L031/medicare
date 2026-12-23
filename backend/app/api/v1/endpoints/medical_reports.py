"""
Medical Reports API Endpoints
Upload, process, and manage medical reports
"""
import os
import logging
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from fastapi.responses import FileResponse
from bson import ObjectId
from pathlib import Path

from app.core.dependencies import get_current_user
from app.core.database import get_database
from app.models.user import UserInDB as User
from app.models.medical_report import MedicalReport, MedicalParameter, ReportMetadata
from app.schemas.medical_report import (
    MedicalReportResponse,
    MedicalReportListResponse,
    MedicalReportUpdate,
    ProcessingStatusResponse
)
from app.services.ocr_service import ocr_service

logger = logging.getLogger(__name__)

router = APIRouter()

# File upload configuration
UPLOAD_DIR = Path("uploads/medical_reports")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_TYPES = {
    'application/pdf',
    'image/jpeg',
    'image/jpg',
    'image/png'
}


def validate_file(file: UploadFile):
    """Validate uploaded file"""
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: PDF, JPG, JPEG, PNG"
        )


async def process_report_background(
    report_id: str,
    file_path: str,
    mime_type: str,
    mask_pii: bool,
    db
):
    """
    Background task to process report with OCR and optional PII masking
    
    Args:
        report_id: Report ID
        file_path: Path to uploaded file
        mime_type: File MIME type
        mask_pii: Whether to mask PII
        db: Database connection
    """
    try:
        # Update status to processing
        await db.medical_reports.update_one(
            {"_id": ObjectId(report_id)},
            {"$set": {"processing_status": "processing"}}
        )
        
        # Process report with OCR and optional PII masking
        result = ocr_service.process_report(file_path, mime_type, mask_pii=mask_pii)
        
        if not result['success']:
            # Processing failed
            await db.medical_reports.update_one(
                {"_id": ObjectId(report_id)},
                {
                    "$set": {
                        "processing_status": "failed",
                        "processing_error": result.get('error', 'Unknown error'),
                        "processed_at": datetime.utcnow()
                    }
                }
            )
            logger.error(f"Report processing failed: {result.get('error')}")
            return
        
        # Determine which text and metadata to store
        # Note: OCR service now returns masked text directly in extracted_text when masking is enabled
        extracted_text = result.get('extracted_text')  # Already masked if mask_pii=True
        metadata_dict = result.get('metadata', {})
        pii_masked = result.get('pii_masked', False)
        masking_summary = result.get('masking_summary', None) if pii_masked else None
        
        # Convert parameters to model format
        parameters = [
            MedicalParameter(**param) for param in result.get('parameters', [])
        ]
        
        # Convert metadata to model format
        metadata = ReportMetadata(**metadata_dict) if metadata_dict else None
        
        # Update report with extracted data
        update_data = {
            "extracted_text": extracted_text,  # Store masked or original based on setting
            "parameters": [param.dict() for param in parameters],
            "ocr_confidence": result['confidence'],
            "processing_status": "completed",
            "processed_at": datetime.utcnow(),
            "pii_masked": pii_masked
        }
        
        # Add masking summary if PII was masked
        if pii_masked and masking_summary:
            update_data["masking_summary"] = masking_summary
        
        if metadata:
            update_data["metadata"] = metadata.dict()
            # Try to parse and set report_date
            if metadata.report_date:
                try:
                    # Try common date formats
                    from dateutil import parser
                    parsed_date = parser.parse(metadata.report_date, fuzzy=True)
                    update_data["report_date"] = parsed_date
                except:
                    pass
        
        await db.medical_reports.update_one(
            {"_id": ObjectId(report_id)},
            {"$set": update_data}
        )
        
        logger.info(f"Report {report_id} processed successfully")
        
    except Exception as e:
        logger.error(f"Background processing error: {str(e)}")
        await db.medical_reports.update_one(
            {"_id": ObjectId(report_id)},
            {
                "$set": {
                    "processing_status": "failed",
                    "processing_error": str(e),
                    "processed_at": datetime.utcnow()
                }
            }
        )


@router.post("/upload", response_model=MedicalReportResponse, status_code=201)
async def upload_report(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    report_type: str = Form("general"),
    notes: Optional[str] = Form(None),
    mask_pii: bool = Form(True),
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Upload a medical report for processing
    
    Args:
        file: Uploaded file (PDF, JPG, JPEG, PNG)
        report_type: Type of report (blood_test, urine_test, imaging, etc.)
        notes: Optional notes
        mask_pii: Whether to mask personally identifiable information (default: True)
        current_user: Authenticated user
        db: Database connection
        
    Returns:
        Created medical report with PII masked (if enabled)
    """
    # Validate file
    validate_file(file)
    
    # Check file size
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Seek back to start
    
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size: {MAX_FILE_SIZE / (1024*1024)}MB"
        )
    
    try:
        # Generate unique filename
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        file_ext = Path(file.filename).suffix
        unique_filename = f"{current_user['_id']}_{timestamp}{file_ext}"
        file_path = UPLOAD_DIR / unique_filename
        
        # Save file
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Create report document
        report = MedicalReport(
            user_id=ObjectId(current_user["_id"]),
            report_type=report_type,
            file_reference=str(file_path),
            original_filename=file.filename,
            file_size=file_size,
            mime_type=file.content_type,
            extracted_text="",
            processing_status="pending",
            notes=notes
        )
        
        # Insert into database
        result = await db.medical_reports.insert_one(report.dict(by_alias=True, exclude={"id"}))
        report_id = str(result.inserted_id)
        
        # Schedule background processing with PII masking option
        background_tasks.add_task(
            process_report_background,
            report_id,
            str(file_path),
            file.content_type,
            mask_pii,
            db
        )
        
        # Fetch and return created report
        created_report = await db.medical_reports.find_one({"_id": result.inserted_id})
        created_report["id"] = str(created_report.pop("_id"))
        created_report["user_id"] = str(created_report["user_id"])
        
        return MedicalReportResponse(**created_report)
        
    except Exception as e:
        logger.error(f"Upload error: {str(e)}")
        # Clean up file if database insert failed
        if file_path.exists():
            file_path.unlink()
        raise HTTPException(status_code=500, detail="Failed to upload report")


@router.get("/", response_model=MedicalReportListResponse)
async def get_reports(
    page: int = 1,
    page_size: int = 20,
    report_type: Optional[str] = None,
    status: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Get user's medical reports
    
    Args:
        page: Page number (1-indexed)
        page_size: Items per page
        report_type: Filter by report type
        status: Filter by processing status
        current_user: Authenticated user
        db: Database connection
        
    Returns:
        List of medical reports
    """
    # Build query
    query = {"user_id": ObjectId(current_user["_id"])}
    
    if report_type:
        query["report_type"] = report_type
    
    if status:
        query["processing_status"] = status
    
    # Get total count
    total = await db.medical_reports.count_documents(query)
    
    # Get paginated results
    skip = (page - 1) * page_size
    cursor = db.medical_reports.find(query).sort("uploaded_at", -1).skip(skip).limit(page_size)
    
    reports = []
    async for doc in cursor:
        doc["id"] = str(doc.pop("_id"))
        doc["user_id"] = str(doc["user_id"])
        reports.append(MedicalReportResponse(**doc))
    
    return MedicalReportListResponse(
        reports=reports,
        total=total,
        page=page,
        page_size=page_size
    )


@router.get("/{report_id}", response_model=MedicalReportResponse)
async def get_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Get a specific medical report
    
    Args:
        report_id: Report ID
        current_user: Authenticated user
        db: Database connection
        
    Returns:
        Medical report details
    """
    if not ObjectId.is_valid(report_id):
        raise HTTPException(status_code=400, detail="Invalid report ID")
    
    report = await db.medical_reports.find_one({
        "_id": ObjectId(report_id),
        "user_id": ObjectId(current_user["_id"])
    })
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    report["id"] = str(report.pop("_id"))
    report["user_id"] = str(report["user_id"])
    
    return MedicalReportResponse(**report)


@router.get("/{report_id}/status", response_model=ProcessingStatusResponse)
async def get_processing_status(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Get processing status of a report
    
    Args:
        report_id: Report ID
        current_user: Authenticated user
        db: Database connection
        
    Returns:
        Processing status
    """
    if not ObjectId.is_valid(report_id):
        raise HTTPException(status_code=400, detail="Invalid report ID")
    
    report = await db.medical_reports.find_one(
        {
            "_id": ObjectId(report_id),
            "user_id": ObjectId(current_user["_id"])
        },
        {"processing_status": 1, "processing_error": 1}
    )
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    status = report["processing_status"]
    progress = 0
    message = ""
    
    if status == "pending":
        progress = 10
        message = "Waiting to process"
    elif status == "processing":
        progress = 50
        message = "Processing report with OCR"
    elif status == "completed":
        progress = 100
        message = "Processing completed successfully"
    elif status == "failed":
        progress = 0
        message = "Processing failed"
    
    return ProcessingStatusResponse(
        report_id=report_id,
        status=status,
        progress=progress,
        message=message,
        error=report.get("processing_error")
    )


@router.put("/{report_id}", response_model=MedicalReportResponse)
async def update_report(
    report_id: str,
    update_data: MedicalReportUpdate,
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Update medical report metadata
    
    Args:
        report_id: Report ID
        update_data: Update data
        current_user: Authenticated user
        db: Database connection
        
    Returns:
        Updated medical report
    """
    if not ObjectId.is_valid(report_id):
        raise HTTPException(status_code=400, detail="Invalid report ID")
    
    # Check ownership
    report = await db.medical_reports.find_one({
        "_id": ObjectId(report_id),
        "user_id": ObjectId(current_user["_id"])
    })
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    # Build update dict
    update_dict = update_data.dict(exclude_unset=True)
    
    if not update_dict:
        raise HTTPException(status_code=400, detail="No fields to update")
    
    # Update report
    await db.medical_reports.update_one(
        {"_id": ObjectId(report_id)},
        {"$set": update_dict}
    )
    
    # Fetch updated report
    updated_report = await db.medical_reports.find_one({"_id": ObjectId(report_id)})
    updated_report["id"] = str(updated_report.pop("_id"))
    updated_report["user_id"] = str(updated_report["user_id"])
    
    return MedicalReportResponse(**updated_report)


@router.delete("/{report_id}", status_code=204)
async def delete_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Delete a medical report
    
    Args:
        report_id: Report ID
        current_user: Authenticated user
        db: Database connection
    """
    if not ObjectId.is_valid(report_id):
        raise HTTPException(status_code=400, detail="Invalid report ID")
    
    # Check ownership and get file path
    report = await db.medical_reports.find_one({
        "_id": ObjectId(report_id),
        "user_id": ObjectId(current_user["_id"])
    })
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    # Delete file
    file_path = Path(report["file_reference"])
    if file_path.exists():
        try:
            file_path.unlink()
        except Exception as e:
            logger.error(f"Failed to delete file: {str(e)}")
    
    # Delete from database
    await db.medical_reports.delete_one({"_id": ObjectId(report_id)})
    
    return None


@router.get("/{report_id}/download")
async def download_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Download original report file
    
    Args:
        report_id: Report ID
        current_user: Authenticated user
        db: Database connection
        
    Returns:
        File download
    """
    if not ObjectId.is_valid(report_id):
        raise HTTPException(status_code=400, detail="Invalid report ID")
    
    report = await db.medical_reports.find_one({
        "_id": ObjectId(report_id),
        "user_id": ObjectId(current_user["_id"])
    })
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    file_path = Path(report["file_reference"])
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        path=file_path,
        filename=report["original_filename"],
        media_type=report["mime_type"]
    )


@router.get("/{report_id}/analyze")
async def analyze_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Analyze a medical report with AI-powered explanations
    
    Args:
        report_id: Report ID
        current_user: Authenticated user
        db: Database connection
        
    Returns:
        Analysis with parameter explanations and AI insights
    """
    from app.services.report_analysis_service import report_analysis_service
    
    if not ObjectId.is_valid(report_id):
        raise HTTPException(status_code=400, detail="Invalid report ID")
    
    # Get report
    report = await db.medical_reports.find_one({
        "_id": ObjectId(report_id),
        "user_id": ObjectId(current_user["_id"])
    })
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    # Check if report is processed
    if report.get("processing_status") != "completed":
        raise HTTPException(
            status_code=400,
            detail="Report must be successfully processed before analysis"
        )
    
    parameters = report.get("parameters", [])
    
    if not parameters:
        extracted_text = report.get("extracted_text", "")
        if not extracted_text or extracted_text.startswith("[OCR not available"):
            raise HTTPException(
                status_code=400,
                detail="OCR processing was not successful. The report image may be unclear or Tesseract OCR may not be properly configured."
            )
        # Return basic analysis without parameters
        return {
            "report_id": report_id,
            "report_type": report.get("report_type"),
            "report_date": report.get("report_date"),
            "analyzed_parameters": [],
            "findings": {
                "within_range_count": 0,
                "outside_range_count": 0,
                "needs_attention_count": 0,
                "needs_attention": []
            },
            "ai_explanation": "No medical test parameters were automatically detected in this report. "
                             "The extracted text is available but parameter parsing was unsuccessful. "
                             "You can view the full extracted text in the report details.",
            "disclaimer": "This report could not be fully analyzed automatically. Please review the extracted text manually."
        }
    
    try:
        # Analyze each parameter
        analyzed_parameters = [
            report_analysis_service.analyze_parameter(param)
            for param in parameters
        ]
        
        # Get important findings
        findings = report_analysis_service.get_important_findings(analyzed_parameters)
        
        # Generate AI explanation
        ai_explanation = await report_analysis_service.generate_ai_explanation(
            report_data=report,
            parameters=analyzed_parameters
        )
        
        return {
            "report_id": report_id,
            "report_type": report.get("report_type"),
            "report_date": report.get("report_date"),
            "analyzed_parameters": analyzed_parameters,
            "findings": findings,
            "ai_explanation": ai_explanation,
            "disclaimer": report_analysis_service.medical_disclaimer
        }
        
    except Exception as e:
        logger.error(f"Error analyzing report: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to analyze report")


@router.get("/{report_id}/compare")
async def compare_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Compare a report with previous reports
    
    Args:
        report_id: Current report ID
        current_user: Authenticated user
        db: Database connection
        
    Returns:
        Comparison data with changes and trends
    """
    from app.services.report_analysis_service import report_analysis_service
    
    if not ObjectId.is_valid(report_id):
        raise HTTPException(status_code=400, detail="Invalid report ID")
    
    # Get current report
    current_report = await db.medical_reports.find_one({
        "_id": ObjectId(report_id),
        "user_id": ObjectId(current_user["_id"])
    })
    
    if not current_report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    # Check if report is processed
    if current_report.get("processing_status") != "completed":
        raise HTTPException(
            status_code=400,
            detail="Report must be successfully processed before comparison"
        )
    
    # Get previous reports of the same type
    report_type = current_report.get("report_type")
    current_date = current_report.get("uploaded_at")
    
    # Find previous reports (exclude current one)
    cursor = db.medical_reports.find({
        "user_id": ObjectId(current_user["_id"]),
        "report_type": report_type,
        "processing_status": "completed",
        "_id": {"$ne": ObjectId(report_id)},
        "uploaded_at": {"$lt": current_date}
    }).sort("uploaded_at", -1).limit(5)
    
    previous_reports = []
    async for doc in cursor:
        doc["id"] = str(doc.pop("_id"))
        doc["user_id"] = str(doc["user_id"])
        previous_reports.append(doc)
    
    if not previous_reports:
        return {
            "report_id": report_id,
            "has_previous": False,
            "message": "No previous reports of the same type available for comparison"
        }
    
    try:
        # Prepare current report
        current_report["id"] = str(current_report.pop("_id"))
        current_report["user_id"] = str(current_report["user_id"])
        
        # Compare reports
        comparison_data = report_analysis_service.compare_reports(
            current_report=current_report,
            previous_reports=previous_reports
        )
        
        # Generate AI insight about trends
        comparison_insight = await report_analysis_service.generate_comparison_insight(
            comparison_data
        )
        
        return {
            "report_id": report_id,
            **comparison_data,
            "comparison_insight": comparison_insight,
            "disclaimer": "Changes in test values should be interpreted by a healthcare professional. "
                         "This comparison is for informational purposes only."
        }
        
    except Exception as e:
        logger.error(f"Error comparing reports: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to compare reports")


@router.post("/{report_id}/explain-parameter")
async def explain_parameter(
    report_id: str,
    parameter_name: str,
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Get AI explanation for a specific parameter
    
    Args:
        report_id: Report ID
        parameter_name: Name of the parameter to explain
        current_user: Authenticated user
        db: Database connection
        
    Returns:
        Detailed explanation of the parameter
    """
    from app.services.ai_service import ai_service
    
    if not ObjectId.is_valid(report_id):
        raise HTTPException(status_code=400, detail="Invalid report ID")
    
    # Get report
    report = await db.medical_reports.find_one({
        "_id": ObjectId(report_id),
        "user_id": ObjectId(current_user["_id"])
    })
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    # Find parameter
    parameters = report.get("parameters", [])
    parameter = None
    
    for param in parameters:
        if param.get("test_name").lower() == parameter_name.lower():
            parameter = param
            break
    
    if not parameter:
        raise HTTPException(status_code=404, detail="Parameter not found in report")
    
    try:
        # Build explanation prompt
        test_name = parameter.get("test_name")
        value = parameter.get("value")
        unit = parameter.get("unit", "")
        reference_range = parameter.get("reference_range", "")
        status = parameter.get("status", "")
        
        unit_str = f" {unit}" if unit else ""
        range_str = f" (Reference range: {reference_range})" if reference_range else ""
        
        prompt = f"""Explain this medical test result to a patient in simple terms:

Test: {test_name}
Value: {value}{unit_str}
Status: {status}
{range_str}

Provide a clear explanation that covers:
1. What this test measures (in simple terms)
2. What the result shows
3. What it might indicate (without diagnosing)
4. General significance
5. Whether this warrants discussion with a healthcare provider

Keep it brief (2-3 paragraphs) and patient-friendly. Do NOT diagnose conditions."""

        result = await ai_service.generate_response(
            message=prompt,
            conversation_history=[],
            language="en",
            use_rag=True
        )
        
        explanation = result.get('response', 'Unable to generate explanation.')
        
        return {
            "parameter_name": test_name,
            "value": value,
            "unit": unit,
            "reference_range": reference_range,
            "status": status,
            "explanation": explanation,
            "disclaimer": "This explanation is for informational purposes only. "
                         "Always consult with a healthcare professional for medical advice."
        }
        
    except Exception as e:
        logger.error(f"Error explaining parameter: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to generate explanation")
