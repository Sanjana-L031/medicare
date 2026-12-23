"""
Medical Report Model
Stores uploaded medical reports with extracted data
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from bson import ObjectId


class PyObjectId(ObjectId):
    """Custom ObjectId type for Pydantic v2"""
    @classmethod
    def __get_pydantic_core_schema__(cls, source_type, handler):
        from pydantic_core import core_schema
        return core_schema.union_schema([
            core_schema.is_instance_schema(ObjectId),
            core_schema.no_info_plain_validator_function(cls.validate),
        ])

    @classmethod
    def validate(cls, v):
        if isinstance(v, ObjectId):
            return v
        if isinstance(v, str) and ObjectId.is_valid(v):
            return ObjectId(v)
        raise ValueError("Invalid ObjectId")


class MedicalParameter(BaseModel):
    """Individual test parameter/result"""
    test_name: str
    value: Optional[str] = None
    unit: Optional[str] = None
    reference_range: Optional[str] = None
    status: Optional[str] = None  # normal, high, low, abnormal
    is_uncertain: bool = False  # Flag if OCR was uncertain


class ReportMetadata(BaseModel):
    """Extracted metadata from report"""
    patient_name: Optional[str] = None
    report_date: Optional[str] = None
    laboratory_name: Optional[str] = None
    laboratory_address: Optional[str] = None
    doctor_name: Optional[str] = None
    report_id: Optional[str] = None


class MedicalReport(BaseModel):
    """Medical Report Document"""
    id: Optional[PyObjectId] = Field(alias="_id", default=None)
    user_id: PyObjectId
    
    # Report information
    report_type: str  # blood_test, urine_test, imaging, prescription, etc.
    file_reference: str  # Path to stored file
    original_filename: str
    file_size: int  # bytes
    mime_type: str
    
    # Extracted data
    extracted_text: str  # Raw OCR text
    metadata: Optional[ReportMetadata] = None
    parameters: List[MedicalParameter] = []
    
    # Processing status
    processing_status: str = "pending"  # pending, processing, completed, failed
    processing_error: Optional[str] = None
    ocr_confidence: Optional[float] = None  # 0-100
    
    # Timestamps
    report_date: Optional[datetime] = None  # Actual report date from document
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)
    processed_at: Optional[datetime] = None
    
    # Additional info
    notes: Optional[str] = None
    tags: List[str] = []
    
    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {
            ObjectId: str,
            datetime: lambda v: v.isoformat()
        }


class MedicalReportInDB(MedicalReport):
    """Medical Report as stored in database"""
    pass
