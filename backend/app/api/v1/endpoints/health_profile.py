"""
Health profile management endpoints
"""
from fastapi import APIRouter, HTTPException, status, Depends
from app.schemas.health_profile import (
    HealthProfileCreateSchema,
    HealthProfileUpdateSchema,
    HealthProfileResponseSchema
)
from app.models.health_profile import HealthProfileInDB
from app.core.dependencies import get_current_user, get_current_user_id
from app.core.database import get_health_profiles_collection
from datetime import datetime
from bson import ObjectId

router = APIRouter()


@router.get("/", response_model=HealthProfileResponseSchema)
async def get_health_profile(current_user_id: str = Depends(get_current_user_id)):
    """
    Get user's health profile
    """
    profiles_collection = get_health_profiles_collection()
    
    profile = await profiles_collection.find_one({"user_id": current_user_id})
    
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Health profile not found. Please create one first."
        )
    
    # Calculate BMI if height and weight are available
    bmi = None
    if profile.get("height") and profile.get("weight"):
        height_m = profile["height"] / 100  # Convert cm to meters
        bmi = round(profile["weight"] / (height_m ** 2), 2)
    
    return HealthProfileResponseSchema(
        id=str(profile["_id"]),
        user_id=profile["user_id"],
        height=profile.get("height"),
        weight=profile.get("weight"),
        blood_group=profile.get("blood_group"),
        existing_conditions=profile.get("existing_conditions", []),
        allergies=profile.get("allergies", []),
        previous_surgeries=profile.get("previous_surgeries", []),
        chronic_conditions=profile.get("chronic_conditions", []),
        family_medical_history=profile.get("family_medical_history", []),
        current_medicines=profile.get("current_medicines", []),
        medical_notes=profile.get("medical_notes"),
        smoking_status=profile.get("smoking_status"),
        alcohol_consumption=profile.get("alcohol_consumption"),
        physical_activity=profile.get("physical_activity"),
        sleep_hours=profile.get("sleep_hours"),
        dietary_preferences=profile.get("dietary_preferences"),
        emergency_contact=profile.get("emergency_contact"),
        created_at=profile["created_at"].isoformat(),
        updated_at=profile["updated_at"].isoformat(),
        bmi=bmi
    )


@router.post("/", response_model=HealthProfileResponseSchema, status_code=status.HTTP_201_CREATED)
async def create_health_profile(
    profile_data: HealthProfileCreateSchema,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Create health profile
    
    Only one profile per user is allowed
    """
    profiles_collection = get_health_profiles_collection()
    
    # Check if profile already exists
    existing_profile = await profiles_collection.find_one({"user_id": current_user_id})
    if existing_profile:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Health profile already exists. Use PUT to update."
        )
    
    # Create profile document
    profile_dict = profile_data.dict()
    profile_dict["user_id"] = current_user_id
    profile_dict["created_at"] = datetime.utcnow()
    profile_dict["updated_at"] = datetime.utcnow()
    
    # Insert profile
    result = await profiles_collection.insert_one(profile_dict)
    
    # Get created profile
    created_profile = await profiles_collection.find_one({"_id": result.inserted_id})
    
    # Calculate BMI
    bmi = None
    if created_profile.get("height") and created_profile.get("weight"):
        height_m = created_profile["height"] / 100
        bmi = round(created_profile["weight"] / (height_m ** 2), 2)
    
    return HealthProfileResponseSchema(
        id=str(created_profile["_id"]),
        user_id=created_profile["user_id"],
        height=created_profile.get("height"),
        weight=created_profile.get("weight"),
        blood_group=created_profile.get("blood_group"),
        existing_conditions=created_profile.get("existing_conditions", []),
        allergies=created_profile.get("allergies", []),
        previous_surgeries=created_profile.get("previous_surgeries", []),
        chronic_conditions=created_profile.get("chronic_conditions", []),
        family_medical_history=created_profile.get("family_medical_history", []),
        current_medicines=created_profile.get("current_medicines", []),
        medical_notes=created_profile.get("medical_notes"),
        smoking_status=created_profile.get("smoking_status"),
        alcohol_consumption=created_profile.get("alcohol_consumption"),
        physical_activity=created_profile.get("physical_activity"),
        sleep_hours=created_profile.get("sleep_hours"),
        dietary_preferences=created_profile.get("dietary_preferences"),
        emergency_contact=created_profile.get("emergency_contact"),
        created_at=created_profile["created_at"].isoformat(),
        updated_at=created_profile["updated_at"].isoformat(),
        bmi=bmi
    )


@router.put("/", response_model=HealthProfileResponseSchema)
async def update_health_profile(
    profile_data: HealthProfileUpdateSchema,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Update health profile
    
    Updates only the provided fields
    """
    profiles_collection = get_health_profiles_collection()
    
    # Check if profile exists
    existing_profile = await profiles_collection.find_one({"user_id": current_user_id})
    if not existing_profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Health profile not found. Please create one first."
        )
    
    # Prepare update data (exclude None values)
    update_data = {k: v for k, v in profile_data.dict().items() if v is not None}
    update_data["updated_at"] = datetime.utcnow()
    
    # Update profile
    await profiles_collection.update_one(
        {"user_id": current_user_id},
        {"$set": update_data}
    )
    
    # Get updated profile
    updated_profile = await profiles_collection.find_one({"user_id": current_user_id})
    
    # Calculate BMI
    bmi = None
    if updated_profile.get("height") and updated_profile.get("weight"):
        height_m = updated_profile["height"] / 100
        bmi = round(updated_profile["weight"] / (height_m ** 2), 2)
    
    return HealthProfileResponseSchema(
        id=str(updated_profile["_id"]),
        user_id=updated_profile["user_id"],
        height=updated_profile.get("height"),
        weight=updated_profile.get("weight"),
        blood_group=updated_profile.get("blood_group"),
        existing_conditions=updated_profile.get("existing_conditions", []),
        allergies=updated_profile.get("allergies", []),
        previous_surgeries=updated_profile.get("previous_surgeries", []),
        chronic_conditions=updated_profile.get("chronic_conditions", []),
        family_medical_history=updated_profile.get("family_medical_history", []),
        current_medicines=updated_profile.get("current_medicines", []),
        medical_notes=updated_profile.get("medical_notes"),
        smoking_status=updated_profile.get("smoking_status"),
        alcohol_consumption=updated_profile.get("alcohol_consumption"),
        physical_activity=updated_profile.get("physical_activity"),
        sleep_hours=updated_profile.get("sleep_hours"),
        dietary_preferences=updated_profile.get("dietary_preferences"),
        emergency_contact=updated_profile.get("emergency_contact"),
        created_at=updated_profile["created_at"].isoformat(),
        updated_at=updated_profile["updated_at"].isoformat(),
        bmi=bmi
    )


@router.delete("/", status_code=status.HTTP_204_NO_CONTENT)
async def delete_health_profile(current_user_id: str = Depends(get_current_user_id)):
    """
    Delete health profile
    """
    profiles_collection = get_health_profiles_collection()
    
    # Check if profile exists
    existing_profile = await profiles_collection.find_one({"user_id": current_user_id})
    if not existing_profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Health profile not found"
        )
    
    # Delete profile
    await profiles_collection.delete_one({"user_id": current_user_id})
    
    return None


@router.get("/history")
async def get_health_history(current_user_id: str = Depends(get_current_user_id)):
    """
    Get health history (future feature for tracking changes over time)
    """
    return {
        "message": "Health history tracking coming soon",
        "user_id": current_user_id
    }
