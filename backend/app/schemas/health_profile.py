"""
Health Profile schemas for request/response validation
"""
from pydantic import BaseModel, Field, validator
from typing import Optional, List


class EmergencyContactSchema(BaseModel):
    """Emergency contact schema"""
    name: str = Field(..., min_length=2, max_length=100)
    relationship: str = Field(..., min_length=2, max_length=50)
    phone: str
    email: Optional[str] = None


class HealthProfileCreateSchema(BaseModel):
    """Schema for creating health profile"""
    # Basic Information
    age: Optional[int] = Field(None, gt=0, le=150, description="Age in years")
    height: Optional[float] = Field(None, gt=0, le=300, description="Height in cm")
    weight: Optional[float] = Field(None, gt=0, le=500, description="Weight in kg")
    blood_group: Optional[str] = None
    
    # Medical Information
    existing_conditions: List[str] = Field(default_factory=list)
    allergies: List[str] = Field(default_factory=list)
    previous_surgeries: List[str] = Field(default_factory=list)
    chronic_conditions: List[str] = Field(default_factory=list)
    family_medical_history: List[str] = Field(default_factory=list)
    current_medicines: List[str] = Field(default_factory=list)
    medical_notes: Optional[str] = Field(None, max_length=2000)
    
    # Lifestyle
    smoking_status: Optional[str] = None
    alcohol_consumption: Optional[str] = None
    physical_activity: Optional[str] = None
    sleep_hours: Optional[float] = Field(None, ge=0, le=24)
    dietary_preferences: Optional[str] = None
    
    # Emergency Contact
    emergency_contact: Optional[EmergencyContactSchema] = None

    @validator('blood_group')
    def validate_blood_group(cls, v):
        if v:
            valid_groups = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']
            if v.upper() not in valid_groups:
                raise ValueError(f'Blood group must be one of: {", ".join(valid_groups)}')
            return v.upper()
        return v

    @validator('smoking_status')
    def validate_smoking(cls, v):
        if v and v.lower() not in ['never', 'former', 'current']:
            raise ValueError('Smoking status must be: never, former, or current')
        return v.lower() if v else v

    @validator('alcohol_consumption')
    def validate_alcohol(cls, v):
        if v and v.lower() not in ['none', 'occasional', 'regular']:
            raise ValueError('Alcohol consumption must be: none, occasional, or regular')
        return v.lower() if v else v

    @validator('physical_activity')
    def validate_activity(cls, v):
        if v and v.lower() not in ['sedentary', 'moderate', 'active', 'very active']:
            raise ValueError('Physical activity must be: sedentary, moderate, active, or very active')
        return v.lower() if v else v


class HealthProfileUpdateSchema(BaseModel):
    """Schema for updating health profile (all fields optional)"""
    age: Optional[int] = Field(None, gt=0, le=150)
    height: Optional[float] = Field(None, gt=0, le=300)
    weight: Optional[float] = Field(None, gt=0, le=500)
    blood_group: Optional[str] = None
    existing_conditions: Optional[List[str]] = None
    allergies: Optional[List[str]] = None
    previous_surgeries: Optional[List[str]] = None
    chronic_conditions: Optional[List[str]] = None
    family_medical_history: Optional[List[str]] = None
    current_medicines: Optional[List[str]] = None
    medical_notes: Optional[str] = Field(None, max_length=2000)
    smoking_status: Optional[str] = None
    alcohol_consumption: Optional[str] = None
    physical_activity: Optional[str] = None
    sleep_hours: Optional[float] = Field(None, ge=0, le=24)
    dietary_preferences: Optional[str] = None
    emergency_contact: Optional[EmergencyContactSchema] = None

    @validator('blood_group')
    def validate_blood_group(cls, v):
        if v:
            valid_groups = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']
            if v.upper() not in valid_groups:
                raise ValueError(f'Blood group must be one of: {", ".join(valid_groups)}')
            return v.upper()
        return v


class HealthProfileResponseSchema(BaseModel):
    """Schema for health profile response"""
    id: str
    user_id: str
    age: Optional[int] = None
    height: Optional[float] = None
    weight: Optional[float] = None
    blood_group: Optional[str] = None
    existing_conditions: List[str] = []
    allergies: List[str] = []
    previous_surgeries: List[str] = []
    chronic_conditions: List[str] = []
    family_medical_history: List[str] = []
    current_medicines: List[str] = []
    medical_notes: Optional[str] = None
    smoking_status: Optional[str] = None
    alcohol_consumption: Optional[str] = None
    physical_activity: Optional[str] = None
    sleep_hours: Optional[float] = None
    dietary_preferences: Optional[str] = None
    emergency_contact: Optional[EmergencyContactSchema] = None
    created_at: str
    updated_at: str

    # Computed fields
    bmi: Optional[float] = None

    class Config:
        from_attributes = True
