"""
Medicine Model
Stores user's medicine information with dosage, schedule, and reminders
"""
from datetime import datetime
from typing import List, Optional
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


class Medicine(BaseModel):
    """Medicine Document"""
    id: Optional[PyObjectId] = Field(alias="_id", default=None)
    user_id: PyObjectId
    
    # Basic Information
    medicine_name: str
    active_ingredient: Optional[str] = None
    dosage: str  # e.g., "10mg", "500mg", "2 tablets"
    
    # Schedule
    frequency: str  # e.g., "once_daily", "twice_daily", "three_times_daily", "four_times_daily", "as_needed"
    timing: List[str] = []  # e.g., ["08:00", "20:00"] for twice daily
    food_relation: Optional[str] = None  # "before_food", "after_food", "with_food", "no_preference"
    
    # Duration
    start_date: datetime
    end_date: Optional[datetime] = None
    is_continuous: bool = False  # True if no end date
    
    # Medical Information
    prescribing_doctor: Optional[str] = None
    purpose: Optional[str] = None  # Why the medicine is prescribed
    notes: Optional[str] = None
    
    # Status
    status: str = "active"  # active, completed, discontinued
    
    # Tracking
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Reminders enabled
    reminders_enabled: bool = True
    
    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {
            ObjectId: str,
            datetime: lambda v: v.isoformat()
        }


class MedicineReminder(BaseModel):
    """Medicine Reminder Document"""
    id: Optional[PyObjectId] = Field(alias="_id", default=None)
    user_id: PyObjectId
    medicine_id: PyObjectId
    
    # Schedule
    reminder_time: str  # Time in HH:MM format
    reminder_date: datetime  # Specific date and time for this reminder
    
    # Status
    status: str = "pending"  # pending, taken, skipped, missed, snoozed
    
    # Action timestamps
    taken_at: Optional[datetime] = None
    skipped_at: Optional[datetime] = None
    snoozed_at: Optional[datetime] = None
    snoozed_until: Optional[datetime] = None
    marked_missed_at: Optional[datetime] = None
    
    # Notes
    notes: Optional[str] = None  # User notes when taking/skipping
    
    # Tracking
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {
            ObjectId: str,
            datetime: lambda v: v.isoformat()
        }


class MedicineAdherence(BaseModel):
    """Medicine Adherence History"""
    id: Optional[PyObjectId] = Field(alias="_id", default=None)
    user_id: PyObjectId
    medicine_id: PyObjectId
    
    # Period
    period_start: datetime
    period_end: datetime
    
    # Statistics
    total_doses: int = 0
    taken_doses: int = 0
    skipped_doses: int = 0
    missed_doses: int = 0
    adherence_rate: float = 0.0  # Percentage
    
    # Tracking
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {
            ObjectId: str,
            datetime: lambda v: v.isoformat()
        }


class MedicineInteraction(BaseModel):
    """Medicine Interaction Warning (in-memory, not stored)"""
    medicine_a: str
    medicine_b: str
    severity: str  # mild, moderate, severe
    description: str
    possible_effects: List[str] = []
    recommendation: str
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
