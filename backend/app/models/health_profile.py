"""
Health Profile database model
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from bson import ObjectId


class PyObjectId(ObjectId):
    @classmethod
    def __get_pydantic_core_schema__(cls, source_type, handler):
        from pydantic_core import core_schema
        return core_schema.with_info_plain_validator_function(
            cls.validate,
            serialization=core_schema.plain_serializer_function_ser_schema(
                lambda x: str(x)
            ),
        )

    @classmethod
    def validate(cls, v, info):
        if isinstance(v, ObjectId):
            return v
        if isinstance(v, str) and ObjectId.is_valid(v):
            return ObjectId(v)
        raise ValueError("Invalid ObjectId")


class EmergencyContact(BaseModel):
    """Emergency contact information"""
    name: str
    relationship: str
    phone: str
    email: Optional[str] = None


class HealthProfileInDB(BaseModel):
    """
    Health Profile model as stored in database
    """
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    user_id: str  # Reference to User
    
    # Basic Information
    age: Optional[int] = None  # in years
    height: Optional[float] = None  # in cm
    weight: Optional[float] = None  # in kg
    blood_group: Optional[str] = None
    
    # Medical Information
    existing_conditions: List[str] = Field(default_factory=list)
    allergies: List[str] = Field(default_factory=list)
    previous_surgeries: List[str] = Field(default_factory=list)
    chronic_conditions: List[str] = Field(default_factory=list)
    family_medical_history: List[str] = Field(default_factory=list)
    current_medicines: List[str] = Field(default_factory=list)
    medical_notes: Optional[str] = None
    
    # Lifestyle
    smoking_status: Optional[str] = None  # never, former, current
    alcohol_consumption: Optional[str] = None  # none, occasional, regular
    physical_activity: Optional[str] = None  # sedentary, moderate, active
    sleep_hours: Optional[float] = None
    dietary_preferences: Optional[str] = None  # vegetarian, vegan, non-vegetarian, etc.
    
    # Emergency Contact
    emergency_contact: Optional[EmergencyContact] = None
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
