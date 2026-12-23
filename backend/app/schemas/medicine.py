"""
Medicine Schemas
Request/Response models for medicine API
"""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


def _coerce_date_only(value):
    """Accept date-only strings ('YYYY-MM-DD') for datetime fields."""
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return None
        try:
            return datetime.strptime(value, '%Y-%m-%d')
        except ValueError:
            pass
    return value


# Medicine Schemas

class MedicineCreate(BaseModel):
    """Create medicine request"""
    medicine_name: str
    active_ingredient: Optional[str] = None
    dosage: str
    frequency: str
    timing: List[str] = []
    food_relation: Optional[str] = None
    start_date: datetime
    end_date: Optional[datetime] = None
    is_continuous: bool = False
    prescribing_doctor: Optional[str] = None
    purpose: Optional[str] = None
    notes: Optional[str] = None
    reminders_enabled: bool = True

    @field_validator('start_date', 'end_date', mode='before')
    @classmethod
    def coerce_date_only(cls, v):
        return _coerce_date_only(v)


class MedicineUpdate(BaseModel):
    """Update medicine request"""
    medicine_name: Optional[str] = None
    active_ingredient: Optional[str] = None
    dosage: Optional[str] = None
    frequency: Optional[str] = None
    timing: Optional[List[str]] = None
    food_relation: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    is_continuous: Optional[bool] = None
    prescribing_doctor: Optional[str] = None
    purpose: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = None
    reminders_enabled: Optional[bool] = None

    @field_validator('start_date', 'end_date', mode='before')
    @classmethod
    def coerce_date_only(cls, v):
        return _coerce_date_only(v)


class MedicineResponse(BaseModel):
    """Medicine response"""
    id: str
    user_id: str
    medicine_name: str
    active_ingredient: Optional[str] = None
    dosage: str
    frequency: str
    timing: List[str] = []
    food_relation: Optional[str] = None
    start_date: datetime
    end_date: Optional[datetime] = None
    is_continuous: bool
    prescribing_doctor: Optional[str] = None
    purpose: Optional[str] = None
    notes: Optional[str] = None
    status: str
    reminders_enabled: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class MedicineListResponse(BaseModel):
    """List of medicines"""
    medicines: List[MedicineResponse]
    total: int
    active_count: int
    completed_count: int


# Reminder Schemas

class ReminderCreate(BaseModel):
    """Create reminder request"""
    medicine_id: str
    reminder_time: str
    reminder_date: datetime


class ReminderUpdate(BaseModel):
    """Update reminder request"""
    status: str
    notes: Optional[str] = None


class ReminderResponse(BaseModel):
    """Reminder response"""
    id: str
    user_id: str
    medicine_id: str
    reminder_time: str
    reminder_date: datetime
    status: str
    taken_at: Optional[datetime] = None
    skipped_at: Optional[datetime] = None
    snoozed_at: Optional[datetime] = None
    snoozed_until: Optional[datetime] = None
    marked_missed_at: Optional[datetime] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ReminderWithMedicine(BaseModel):
    """Reminder with medicine details"""
    reminder: ReminderResponse
    medicine: MedicineResponse


class ReminderListResponse(BaseModel):
    """List of reminders"""
    reminders: List[ReminderWithMedicine]
    total: int
    pending_count: int
    upcoming_count: int


# Interaction Schemas

class InteractionCheck(BaseModel):
    """Check interaction request"""
    new_medicine_name: Optional[str] = None
    medicine_ids: Optional[List[str]] = []
    # Bulk check by names (used by the medicines overview screen)
    medicine_names: Optional[List[str]] = []


class InteractionResponse(BaseModel):
    """Interaction response"""
    medicine_a: str
    medicine_b: str
    severity: str
    description: str
    possible_effects: List[str]
    recommendation: str


class InteractionCheckResponse(BaseModel):
    """Interaction check result"""
    has_interactions: bool
    interactions: List[InteractionResponse]
    checked_medicines: List[str]
    disclaimer: str


# Adherence Schemas

class AdherenceResponse(BaseModel):
    """Adherence statistics response"""
    medicine_id: str
    medicine_name: str
    period_start: datetime
    period_end: datetime
    total_doses: int
    taken_doses: int
    skipped_doses: int
    missed_doses: int
    adherence_rate: float
    
    class Config:
        from_attributes = True


class AdherenceHistoryResponse(BaseModel):
    """Adherence history response"""
    adherence_data: List[AdherenceResponse]
    overall_adherence_rate: float


# Dashboard Schemas

class MedicineDashboardResponse(BaseModel):
    """Dashboard overview response"""
    active_medicines: List[MedicineResponse]
    upcoming_reminders: List[ReminderWithMedicine]
    missed_today: List[ReminderWithMedicine]
    taken_today: int
    pending_today: int
    adherence_rate_7days: float
