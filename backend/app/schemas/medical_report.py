"""
Medical Report Schemas
Request/Response models for medical report API
"""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class MedicalParameterSchema(BaseModel):
    """Medical test parameter"""
    test_name: str
    value: Optional[str] = None
    unit: Optional[str] = None
    reference_range: Optional[str] = None
    status: Optional[str] = None
    is_uncertain: bool = False


class ReportMetadataSchema(BaseModel):
    """Report metadata"""
    patient_name: Optional[str] = None
    report_date: Optional[str] = None
    laboratory_name: Optional[str] = None
    laboratory_address: Optional[str] = None
    doctor_name: Optional[str] = None
    report_id: Optional[str] = None


class MedicalReportCreate(BaseModel):
    """Create medical report request"""
    report_type: str = "general"
    notes: Optional[str] = None
    tags: List[str] = []


class MedicalReportUpdate(BaseModel):
    """Update medical report request"""
    report_type: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[List[str]] = None


class MedicalReportResponse(BaseModel):
    """Medical report response"""
    id: str
    user_id: str
    report_type: str
    original_filename: str
    file_size: int
    mime_type: str
    
    extracted_text: str
    metadata: Optional[ReportMetadataSchema] = None
    parameters: List[MedicalParameterSchema] = []
    
    processing_status: str
    processing_error: Optional[str] = None
    ocr_confidence: Optional[float] = None
    
    report_date: Optional[datetime] = None
    uploaded_at: datetime
    processed_at: Optional[datetime] = None
    
    notes: Optional[str] = None
    tags: List[str] = []
    
    class Config:
        from_attributes = True


class MedicalReportListResponse(BaseModel):
    """List of medical reports"""
    reports: List[MedicalReportResponse]
    total: int
    page: int
    page_size: int


class ProcessingStatusResponse(BaseModel):
    """Processing status response"""
    report_id: str
    status: str
    progress: int  # 0-100
    message: str
    error: Optional[str] = None
