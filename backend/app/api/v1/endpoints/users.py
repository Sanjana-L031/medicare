"""
User management endpoints
"""
from fastapi import APIRouter, status, Depends
from app.schemas.auth import UserResponseSchema
from app.core.dependencies import get_current_user, get_current_user_id
from app.core.database import get_users_collection, get_health_profiles_collection
from datetime import datetime

router = APIRouter()


@router.get("/me", response_model=UserResponseSchema)
async def get_current_user_profile(current_user: dict = Depends(get_current_user)):
    """
    Get current user profile
    """
    return UserResponseSchema(
        id=str(current_user["_id"]),
        name=current_user["name"],
        email=current_user["email"],
        phone=current_user.get("phone"),
        date_of_birth=current_user.get("date_of_birth"),
        gender=current_user.get("gender"),
        preferred_language=current_user.get("preferred_language", "en"),
        is_active=current_user.get("is_active", True),
        is_verified=current_user.get("is_verified", False),
        created_at=current_user["created_at"].isoformat()
    )


@router.get("/dashboard")
async def get_dashboard_data(current_user: dict = Depends(get_current_user)):
    """
    Get unified dashboard data for the current user
    
    Aggregates data from:
    - User profile and health profile
    - Active medicines and reminders
    - Recent medical reports
    - Health timeline events
    """
    from bson import ObjectId
    from app.core.database import get_database
    
    user_id = str(current_user["_id"])
    user_object_id = ObjectId(current_user["_id"])
    db = get_database()
    
    # Calculate age if date_of_birth exists
    age = None
    if current_user.get("date_of_birth"):
        try:
            from datetime import datetime
            dob = datetime.fromisoformat(current_user["date_of_birth"])
            today = datetime.now()
            age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
        except:
            pass
    
    # Get health profile
    health_profile = await db.health_profiles.find_one({"user_id": user_id})
    
    # Calculate BMI if health profile exists
    bmi = None
    bmi_category = None
    if health_profile and health_profile.get("height") and health_profile.get("weight"):
        height_m = health_profile["height"] / 100
        bmi = round(health_profile["weight"] / (height_m ** 2), 2)
        
        # BMI categories
        if bmi < 18.5:
            bmi_category = "Underweight"
        elif bmi < 25:
            bmi_category = "Normal"
        elif bmi < 30:
            bmi_category = "Overweight"
        else:
            bmi_category = "Obese"
    
    # Get active medicines count
    active_medicines_count = await db.medicines.count_documents({
        "user_id": user_object_id,
        "status": "active"
    })
    
    # Get active medicines list (first 5)
    active_medicines_cursor = db.medicines.find({
        "user_id": user_object_id,
        "status": "active"
    }).limit(5)
    active_medicines = await active_medicines_cursor.to_list(length=5)
    
    # Convert ObjectIds in medicines
    for med in active_medicines:
        med['id'] = str(med['_id'])
        del med['_id']
        med['user_id'] = str(med['user_id'])
    
    # Get today's reminders status
    from datetime import datetime, timedelta
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)
    
    reminders_cursor = db.medicine_reminders.find({
        "user_id": user_object_id,
        "reminder_date": {
            "$gte": today_start,
            "$lt": today_end
        }
    })
    today_reminders = await reminders_cursor.to_list(length=100)
    
    missed_count = sum(1 for r in today_reminders if r['status'] == 'missed')
    pending_count = sum(1 for r in today_reminders if r['status'] == 'pending')
    
    # Get next upcoming reminder
    next_reminder = None
    now = datetime.utcnow()
    next_reminder_doc = await db.medicine_reminders.find_one({
        "user_id": user_object_id,
        "status": "pending",
        "reminder_date": {"$gte": now}
    }, sort=[("reminder_date", 1)])
    
    if next_reminder_doc:
        medicine = await db.medicines.find_one({"_id": next_reminder_doc['medicine_id']})
        if medicine:
            next_reminder = {
                "medicine_name": medicine.get('medicine_name', medicine.get('name')),
                "dosage": medicine.get('dosage'),
                "time": next_reminder_doc['reminder_time'],
                "date": next_reminder_doc['reminder_date'].isoformat()
            }
    
    # Get recent medical reports (last 3)
    reports_cursor = db.medical_reports.find({
        "user_id": user_object_id,
        "processing_status": "completed"
    }).sort("report_date", -1).limit(3)
    recent_reports = await reports_cursor.to_list(length=3)
    
    # Convert ObjectIds in reports and get abnormal values
    latest_abnormal_values = []
    for report in recent_reports:
        report['id'] = str(report['_id'])
        del report['_id']
        report['user_id'] = str(report['user_id'])
        
        # Get abnormal values from latest report
        if report == recent_reports[0] and report.get('parameters'):
            for param in report['parameters']:
                if param.get('status') in ['high', 'low']:
                    latest_abnormal_values.append({
                        "test_name": param['test_name'],
                        "value": param['value'],
                        "unit": param.get('unit'),
                        "status": param['status'],
                        "reference_range": param.get('reference_range')
                    })
    
    # Get health timeline events (last 10)
    timeline_events = []
    
    # Add report events
    reports_for_timeline = await db.medical_reports.find({
        "user_id": user_object_id,
        "processing_status": "completed"
    }).sort("report_date", -1).limit(10).to_list(length=10)
    
    for report in reports_for_timeline:
        timeline_events.append({
            "type": "report",
            "id": str(report['_id']),
            "date": report['report_date'].isoformat() if report.get('report_date') else report['uploaded_at'].isoformat(),
            "title": f"{report.get('report_type', 'Medical Report').replace('_', ' ').title()}",
            "description": f"{len(report.get('parameters', []))} parameters",
            "metadata": {
                "report_type": report.get('report_type'),
                "parameter_count": len(report.get('parameters', []))
            }
        })
    
    # Add medicine events
    medicines_for_timeline = await db.medicines.find({
        "user_id": user_object_id
    }).sort("created_at", -1).limit(10).to_list(length=10)
    
    for med in medicines_for_timeline:
        timeline_events.append({
            "type": "medicine",
            "id": str(med['_id']),
            "date": med['created_at'].isoformat(),
            "title": f"Medicine: {med.get('medicine_name', med.get('name'))}",
            "description": f"{med['dosage']} - {med['frequency']}",
            "metadata": {
                "medicine_name": med.get('medicine_name', med.get('name')),
                "status": med.get('status'),
                "purpose": med.get('purpose')
            }
        })
    
    # Sort timeline by date (most recent first)
    timeline_events.sort(key=lambda x: x['date'], reverse=True)
    timeline_events = timeline_events[:10]  # Keep only top 10
    
    # Get weight history for chart (from reports and health profile)
    weight_history = []
    if health_profile and health_profile.get('weight'):
        weight_history.append({
            "date": health_profile.get('updated_at', health_profile.get('created_at')).isoformat(),
            "value": health_profile['weight'],
            "source": "profile"
        })
    
    # Aggregate dashboard data
    dashboard_data = {
        "user": {
            "name": current_user["name"],
            "email": current_user["email"],
            "age": age,
            "gender": current_user.get("gender"),
            "preferred_language": current_user.get("preferred_language", "en")
        },
        "health_summary": {
            "age": health_profile.get("age") if health_profile else None,
            "blood_group": health_profile.get("blood_group") if health_profile else None,
            "height": health_profile.get("height") if health_profile else None,
            "weight": health_profile.get("weight") if health_profile else None,
            "bmi": bmi,
            "bmi_category": bmi_category,
            "allergies": health_profile.get("allergies", []) if health_profile else [],
            "chronic_conditions": health_profile.get("chronic_conditions", []) if health_profile else [],
            "existing_conditions": health_profile.get("existing_conditions", []) if health_profile else [],
            "emergency_contact": health_profile.get("emergency_contact") if health_profile else None,
            "has_profile": health_profile is not None
        },
        "medicines_overview": {
            "active_count": active_medicines_count,
            "active_medicines": active_medicines,
            "next_reminder": next_reminder,
            "missed_today": missed_count,
            "pending_today": pending_count
        },
        "reports_overview": {
            "total_reports": len(recent_reports),
            "latest_report": recent_reports[0] if recent_reports else None,
            "recent_reports": recent_reports,
            "abnormal_values": latest_abnormal_values[:5]  # Top 5
        },
        "health_timeline": timeline_events,
        "charts_data": {
            "weight_history": weight_history
        }
    }
    
    return dashboard_data


@router.get("/preferences")
async def get_preferences(current_user: dict = Depends(get_current_user)):
    """
    Get user preferences (language, notifications, etc.)
    """
    return {
        "preferred_language": current_user.get("preferred_language", "en"),
        "email": current_user["email"],
        "is_verified": current_user.get("is_verified", False)
    }


@router.put("/preferences")
async def update_preferences(
    preferred_language: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Update user preferences
    """
    users_collection = get_users_collection()
    
    # Update preferences
    await users_collection.update_one(
        {"_id": current_user_id},
        {"$set": {
            "preferred_language": preferred_language,
            "updated_at": datetime.utcnow()
        }}
    )
    
    return {"message": "Preferences updated successfully"}
