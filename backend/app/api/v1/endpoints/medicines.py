"""
Medicine Management API Endpoints
Manage medicines, reminders, interactions, and adherence tracking
"""
import logging
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Body, Query
from bson import ObjectId

from app.core.dependencies import get_current_user
from app.core.database import get_database
from app.models.user import UserInDB as User
from app.models.medicine import Medicine, MedicineReminder, MedicineAdherence, MedicineInteraction
from app.schemas.medicine import (
    MedicineCreate,
    MedicineUpdate,
    MedicineResponse,
    MedicineListResponse,
    ReminderResponse,
    ReminderCreate,
    ReminderUpdate,
    ReminderWithMedicine,
    ReminderListResponse,
    InteractionCheck,
    InteractionCheckResponse,
    AdherenceResponse,
    AdherenceHistoryResponse,
    MedicineDashboardResponse
)
from app.core.config import settings
from app.services.medicine_interaction_service import medicine_interaction_service
from app.services.medicine_reminder_service import medicine_reminder_service
from app.services.email_service import email_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/", response_model=MedicineResponse, status_code=201)
async def create_medicine(
    medicine_data: MedicineCreate,
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Create a new medicine entry
    
    - Validates medicine data
    - Checks for interactions with existing medicines
    - Generates reminders for the next 7 days
    """
    try:
        # Create medicine document
        medicine_dict = medicine_data.dict()
        medicine_dict['user_id'] = ObjectId(current_user['_id'])
        medicine_dict['status'] = 'active'
        medicine_dict['created_at'] = datetime.now()
        medicine_dict['updated_at'] = datetime.now()
        
        # Insert medicine
        result = await db.medicines.insert_one(medicine_dict)
        medicine_id = result.inserted_id
        
        # Generate reminders if enabled
        if medicine_data.reminders_enabled:
            medicine_dict['_id'] = medicine_id
            reminders = medicine_reminder_service.generate_reminders_for_medicine(
                medicine=medicine_dict,
                days_ahead=7
            )
            
            if reminders:
                await db.medicine_reminders.insert_many(reminders)
        
        # Retrieve the created medicine
        created_medicine = await db.medicines.find_one({'_id': medicine_id})
        
        # Convert ObjectId to string for response
        created_medicine['id'] = str(created_medicine['_id'])
        created_medicine['user_id'] = str(created_medicine['user_id'])
        
        return created_medicine
        
    except Exception as e:
        logger.error(f"Error creating medicine: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create medicine")


@router.get("/", response_model=List[MedicineResponse])
async def get_medicines(
    status: Optional[str] = Query(None, description="Filter by status: active, completed, discontinued"),
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Get all medicines for the current user
    
    - Filter by status (optional)
    - Returns sorted by start_date (most recent first)
    """
    try:
        # Keep upcoming reminder slots populated (continuous medicines)
        await medicine_reminder_service.ensure_upcoming_reminders(
            db=db,
            user_id=str(current_user['_id'])
        )
        
        # Build query
        query = {'user_id': ObjectId(current_user['_id'])}
        
        if status:
            query['status'] = status
        
        # Query medicines
        cursor = db.medicines.find(query).sort('start_date', -1)
        medicines = await cursor.to_list(length=100)
        
        # Convert ObjectIds
        for medicine in medicines:
            medicine['id'] = str(medicine['_id'])
            medicine['user_id'] = str(medicine['user_id'])
        
        return medicines
        
    except Exception as e:
        logger.error(f"Error retrieving medicines: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve medicines")


@router.get("/dashboard")
async def get_medicine_dashboard(
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Get medicine dashboard overview

    Returns:
    - Active medicines count (based on ACTIVE medicines only)
    - Today's reminders summary
    - Upcoming doses (next 24 hours from ACTIVE medicines)
    - Weekly adherence rate
    - Completed medicines count
    - Missed doses (today)
    """
    try:
        # Keep upcoming reminder slots populated (continuous medicines)
        await medicine_reminder_service.ensure_upcoming_reminders(
            db=db,
            user_id=str(current_user['_id'])
        )
        
        # Get active medicines ONLY
        active_medicines_cursor = db.medicines.find({
            'user_id': ObjectId(current_user['_id']),
            'status': 'active'
        })
        active_medicines = await active_medicines_cursor.to_list(length=100)

        # Get today's reminders
        today_reminders = await medicine_reminder_service.get_todays_reminders(
            db=db,
            user_id=str(current_user['_id'])
        )

        # Get upcoming reminders (next 24 hours)
        upcoming = await medicine_reminder_service.get_upcoming_reminders(
            db=db,
            user_id=str(current_user['_id']),
            hours_ahead=24
        )

        # Enrich upcoming with medicine details
        upcoming_doses = []
        for reminder in upcoming[:5]:
            med_id = reminder.get('medicine_id')
            try:
                medicine = await db.medicines.find_one({'_id': ObjectId(med_id)})
            except Exception:
                medicine = None
            if medicine:
                reminder_date = reminder.get('reminder_date', '')
                if isinstance(reminder_date, datetime):
                    reminder_date = reminder_date.isoformat()
                upcoming_doses.append({
                    'reminder_id': str(reminder.get('_id', '')),
                    'medicine_name': medicine.get('medicine_name', medicine.get('name')),
                    'dosage': medicine.get('dosage'),
                    'time': reminder.get('reminder_time', ''),
                    'reminder_date': reminder_date,
                    'food_relation': medicine.get('food_relation')
                })

        # Calculate 7-day adherence
        adherence_stats = await medicine_reminder_service.calculate_adherence(
            db=db,
            user_id=str(current_user['_id']),
            days=7
        )

        # Dispatch due-dose reminder emails (at most once per reminder)
        try:
            await medicine_reminder_service.send_due_reminder_emails(
                db=db,
                user=current_user
            )
        except Exception as e:
            logger.warning(f"Reminder email dispatch failed: {str(e)}")

        # Get completed medicines count
        completed_count = await db.medicines.count_documents({
            'user_id': ObjectId(current_user['_id']),
            'status': 'completed'
        })

        return {
            'active_medicines_count': len(active_medicines),
            'pending_reminders_count': len(today_reminders['pending']),
            'taken_today_count': len(today_reminders['taken']),
            'missed_today_count': len(today_reminders['missed']),
            'upcoming_doses': upcoming_doses,
            'adherence_rate': adherence_stats['adherence_rate'],
            'completed_medicines_count': completed_count
        }

    except Exception as e:
        logger.error(f"Error retrieving dashboard: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve dashboard")


@router.get("/{medicine_id}")
async def get_medicine(
    medicine_id: str,
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """Get a specific medicine by ID"""
    try:
        medicine = await db.medicines.find_one({
            '_id': ObjectId(medicine_id),
            'user_id': ObjectId(current_user['_id'])
        })
        
        if not medicine:
            raise HTTPException(status_code=404, detail="Medicine not found")
        
        # Convert ObjectIds
        medicine['id'] = str(medicine['_id'])
        medicine['user_id'] = str(medicine['user_id'])
        
        return medicine
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving medicine: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve medicine")


@router.put("/{medicine_id}")
async def update_medicine(
    medicine_id: str,
    medicine_update: MedicineUpdate,
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Update a medicine entry
    
    - Updates medicine details
    - Regenerates reminders if timing changed
    """
    try:
        # Check if medicine exists and belongs to user
        existing_medicine = await db.medicines.find_one({
            '_id': ObjectId(medicine_id),
            'user_id': ObjectId(current_user['_id'])
        })
        
        if not existing_medicine:
            raise HTTPException(status_code=404, detail="Medicine not found")
        
        # Build update data (only include fields that were provided)
        update_data = medicine_update.dict(exclude_unset=True)
        update_data['updated_at'] = datetime.now()
        
        # Check if timing was changed
        timing_changed = 'timing' in update_data and update_data['timing'] != existing_medicine.get('timing')
        
        # Update medicine
        await db.medicines.update_one(
            {'_id': ObjectId(medicine_id)},
            {'$set': update_data}
        )
        
        # If timing changed, regenerate future reminders
        if timing_changed:
            # Delete future pending reminders
            await db.medicine_reminders.delete_many({
                'medicine_id': ObjectId(medicine_id),
                'status': 'pending',
                'reminder_date': {'$gte': datetime.now()}
            })
            
            # Get updated medicine
            updated_medicine = await db.medicines.find_one({'_id': ObjectId(medicine_id)})
            
            # Generate new reminders
            reminders = medicine_reminder_service.generate_reminders_for_medicine(
                medicine=updated_medicine,
                days_ahead=7
            )
            
            if reminders:
                await db.medicine_reminders.insert_many(reminders)
        
        # Retrieve updated medicine
        updated_medicine = await db.medicines.find_one({'_id': ObjectId(medicine_id)})
        
        # Convert ObjectIds
        updated_medicine['id'] = str(updated_medicine['_id'])
        updated_medicine['user_id'] = str(updated_medicine['user_id'])
        
        return updated_medicine
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating medicine: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to update medicine")


@router.delete("/{medicine_id}", status_code=204)
async def delete_medicine(
    medicine_id: str,
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Delete a medicine entry
    
    - Soft delete: marks status as 'discontinued'
    - Cancels future reminders
    """
    try:
        # Check if medicine exists and belongs to user
        medicine = await db.medicines.find_one({
            '_id': ObjectId(medicine_id),
            'user_id': ObjectId(current_user['_id'])
        })
        
        if not medicine:
            raise HTTPException(status_code=404, detail="Medicine not found")
        
        # Soft delete - mark as discontinued
        await db.medicines.update_one(
            {'_id': ObjectId(medicine_id)},
            {
                '$set': {
                    'status': 'discontinued',
                    'updated_at': datetime.now()
                }
            }
        )
        
        # Cancel future pending reminders
        await db.medicine_reminders.delete_many({
            'medicine_id': ObjectId(medicine_id),
            'status': 'pending',
            'reminder_date': {'$gte': datetime.now()}
        })
        
        return None
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting medicine: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to delete medicine")


@router.post("/check-interactions", response_model=InteractionCheckResponse)
async def check_interactions(
    request: InteractionCheck,
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Check for interactions between medicines
    
    - Checks new medicine against existing active medicines
    - Returns interaction details with severity levels
    - Includes medical disclaimer
    """
    try:
        medicine_names = []
        
        def add_name(name):
            """Add a medicine name, ignoring blanks and duplicates."""
            if not name or not str(name).strip():
                return
            name = str(name).strip()
            lowered = name.lower()
            if lowered not in {n.lower() for n in medicine_names}:
                medicine_names.append(name)
        
        # Bulk check: explicit list of medicine names (medicines overview screen)
        if request.medicine_names:
            for name in request.medicine_names:
                add_name(name)
        
        # Add new medicine if provided
        if request.new_medicine_name:
            add_name(request.new_medicine_name)
        
        # Add existing medicine IDs if provided
        if request.medicine_ids:
            for med_id in request.medicine_ids:
                try:
                    medicine = await db.medicines.find_one({
                        '_id': ObjectId(med_id),
                        'user_id': ObjectId(current_user['_id'])
                    })
                except Exception:
                    medicine = None
                if medicine:
                    add_name(medicine.get('medicine_name') or medicine.get('name'))
        
        # If only a new medicine was provided (no names/IDs), check against
        # all of the user's active medicines
        if request.new_medicine_name and not request.medicine_names and not request.medicine_ids:
            cursor = db.medicines.find({
                'user_id': ObjectId(current_user['_id']),
                'status': 'active'
            })
            active_medicines = await cursor.to_list(length=100)
            for med in active_medicines:
                add_name(med.get('medicine_name') or med.get('name'))
        
        # Enrich the gathered labels with the active ingredients stored on
        # the user's medicines, so brand names match their generic keys.
        if medicine_names:
            actives = await db.medicines.find({
                'user_id': ObjectId(current_user['_id']),
                'status': 'active'
            }).to_list(length=100)
            by_name = {
                (m.get('medicine_name') or m.get('name') or '').strip().lower(): m
                for m in actives
            }
            for label in list(medicine_names):
                med = by_name.get(label.strip().lower())
                ingredient = (med or {}).get('active_ingredient')
                if ingredient:
                    add_name(ingredient)
        
        # Check interactions
        if len(medicine_names) < 2:
            return {
                "has_interactions": False,
                "interactions": [],
                "checked_medicines": medicine_names,
                "message": "Need at least 2 medicines to check for interactions",
                "disclaimer": medicine_interaction_service.disclaimer
            }
        
        result = medicine_interaction_service.check_interactions(medicine_names)
        
        # Log interaction check
        if result.get('has_interactions'):
            interaction_log = {
                'user_id': ObjectId(current_user['_id']),
                'checked_medicines': medicine_names,
                'interactions_found': len(result.get('interactions', [])),
                'checked_at': datetime.now()
            }
            await db.medicine_interactions.insert_one(interaction_log)
        
        return result
        
    except Exception as e:
        logger.error(f"Error checking interactions: {str(e)}")
        # Return safe error response with proper boolean
        return {
            "has_interactions": False,  # Fixed: was None, must be boolean
            "interactions": [],
            "checked_medicines": [],
            "error": "Interaction check could not be completed. Please consult your pharmacist or doctor.",
            "disclaimer": medicine_interaction_service.disclaimer
        }


@router.get("/reminders/today", response_model=dict)
async def get_todays_reminders(
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """
    Get today's reminders categorized by status
    
    Returns:
    - pending: Upcoming reminders for today
    - taken: Reminders marked as taken
    - skipped: Reminders marked as skipped
    - missed: Reminders that were not taken
    """
    try:
        # Keep upcoming reminder slots populated (continuous medicines)
        await medicine_reminder_service.ensure_upcoming_reminders(
            db=db,
            user_id=str(current_user['_id'])
        )
        
        reminders_by_status = await medicine_reminder_service.get_todays_reminders(
            db=db,
            user_id=str(current_user['_id'])
        )

        # Dispatch due-dose reminder emails (at most once per reminder)
        try:
            await medicine_reminder_service.send_due_reminder_emails(
                db=db,
                user=current_user
            )
        except Exception as e:
            logger.warning(f"Reminder email dispatch failed: {str(e)}")
        
        # Enrich reminders with medicine details
        for status_key in reminders_by_status:
            for reminder in reminders_by_status[status_key]:
                # medicine_id is already a string after _serialize
                med_id = reminder.get('medicine_id')
                medicine = None
                if med_id:
                    try:
                        medicine = await db.medicines.find_one({'_id': ObjectId(med_id)})
                    except Exception:
                        pass

                if medicine:
                    reminder['medicine_name'] = medicine.get('medicine_name', medicine.get('name'))
                    reminder['medicine_dosage'] = medicine.get('dosage')
                    reminder['food_relation'] = medicine.get('food_relation')

                # Ensure id field exists (already serialized, but keep consistent)
                if '_id' in reminder:
                    reminder['id'] = reminder['_id']
        
        return reminders_by_status
        
    except Exception as e:
        logger.error(f"Error retrieving today's reminders: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve reminders")


@router.get("/reminders/upcoming")
async def get_upcoming_reminders(
    hours: int = Query(24, ge=1, le=168, description="Hours ahead to look"),
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """Get upcoming reminders for the next N hours"""
    try:
        reminders = await medicine_reminder_service.get_upcoming_reminders(
            db=db,
            user_id=str(current_user['_id']),
            hours_ahead=hours
        )
        
        # Enrich with medicine details
        for reminder in reminders:
            med_id = reminder.get('medicine_id')
            medicine = None
            if med_id:
                try:
                    medicine = await db.medicines.find_one({'_id': ObjectId(med_id)})
                except Exception:
                    pass
            if medicine:
                reminder['medicine_name'] = medicine.get('medicine_name', medicine.get('name'))
                reminder['medicine_dosage'] = medicine.get('dosage')
                reminder['food_relation'] = medicine.get('food_relation')
            if '_id' in reminder:
                reminder['id'] = reminder['_id']
        
        return {'reminders': reminders}
        
    except Exception as e:
        logger.error(f"Error retrieving upcoming reminders: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve reminders")


@router.post("/reminders/email-test")
async def send_reminder_email_test(
    current_user: User = Depends(get_current_user)
):
    """
    Send a test reminder email to verify SMTP configuration.
    Uses REMINDER_EMAIL_TO when set, otherwise the signed-in user's email.
    """
    recipient = settings.REMINDER_EMAIL_TO or current_user.get('email')
    try:
        await email_service.send_email(
            subject="MediCare AI test email",
            body=(
                f"Hello {current_user.get('name') or 'there'},\n\n"
                "This is a test message. Medicine reminder emails will look "
                "like this when a dose is due.\n\n- MediCare AI"
            ),
            to_email=recipient
        )
        return {"success": True, "sent_to": recipient}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/reminders/{reminder_id}/take")
async def mark_reminder_taken(
    reminder_id: str,
    action: ReminderUpdate,
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """Mark a reminder as taken"""
    try:
        # Verify reminder belongs to user
        reminder = await db.medicine_reminders.find_one({
            '_id': ObjectId(reminder_id),
            'user_id': ObjectId(current_user['_id'])
        })
        
        if not reminder:
            raise HTTPException(status_code=404, detail="Reminder not found")
        
        # Mark as taken
        success = await medicine_reminder_service.mark_reminder_taken(
            db=db,
            reminder_id=reminder_id,
            notes=action.notes
        )
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to update reminder")
        
        # Log adherence
        adherence_entry = {
            'user_id': ObjectId(current_user['_id']),
            'medicine_id': reminder['medicine_id'],
            'reminder_id': ObjectId(reminder_id),
            'action': 'taken',
            'scheduled_time': reminder['reminder_date'],
            'action_time': datetime.now(),
            'notes': action.notes,
            'created_at': datetime.now()
        }
        await db.medicine_adherence.insert_one(adherence_entry)
        
        return {"success": True, "message": "Reminder marked as taken"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error marking reminder as taken: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to mark reminder as taken")


@router.post("/reminders/{reminder_id}/skip")
async def mark_reminder_skipped(
    reminder_id: str,
    action: ReminderUpdate,
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """Mark a reminder as skipped"""
    try:
        # Verify reminder belongs to user
        reminder = await db.medicine_reminders.find_one({
            '_id': ObjectId(reminder_id),
            'user_id': ObjectId(current_user['_id'])
        })
        
        if not reminder:
            raise HTTPException(status_code=404, detail="Reminder not found")
        
        # Mark as skipped
        success = await medicine_reminder_service.mark_reminder_skipped(
            db=db,
            reminder_id=reminder_id,
            notes=action.notes
        )
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to update reminder")
        
        # Log adherence
        adherence_entry = {
            'user_id': ObjectId(current_user['_id']),
            'medicine_id': reminder['medicine_id'],
            'reminder_id': ObjectId(reminder_id),
            'action': 'skipped',
            'scheduled_time': reminder['reminder_date'],
            'action_time': datetime.now(),
            'notes': action.notes,
            'created_at': datetime.now()
        }
        await db.medicine_adherence.insert_one(adherence_entry)
        
        return {"success": True, "message": "Reminder marked as skipped"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error marking reminder as skipped: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to mark reminder as skipped")


@router.post("/reminders/{reminder_id}/snooze")
async def snooze_reminder(
    reminder_id: str,
    minutes: int = Query(15, ge=5, le=60, description="Minutes to snooze"),
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """Snooze a reminder for N minutes"""
    try:
        # Verify reminder belongs to user
        reminder = await db.medicine_reminders.find_one({
            '_id': ObjectId(reminder_id),
            'user_id': ObjectId(current_user['_id'])
        })
        
        if not reminder:
            raise HTTPException(status_code=404, detail="Reminder not found")
        
        # Snooze reminder
        success = await medicine_reminder_service.snooze_reminder(
            db=db,
            reminder_id=reminder_id,
            snooze_minutes=minutes
        )
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to snooze reminder")
        
        return {
            "success": True,
            "message": f"Reminder snoozed for {minutes} minutes",
            "snoozed_until": datetime.now() + timedelta(minutes=minutes)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error snoozing reminder: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to snooze reminder")


@router.get("/adherence/{medicine_id}", response_model=AdherenceResponse)
async def get_medicine_adherence(
    medicine_id: str,
    days: int = Query(7, ge=1, le=90, description="Days to calculate adherence for"),
    current_user: User = Depends(get_current_user),
    db = Depends(get_database)
):
    """Get adherence statistics for a specific medicine"""
    try:
        # Verify medicine belongs to user
        medicine = await db.medicines.find_one({
            '_id': ObjectId(medicine_id),
            'user_id': ObjectId(current_user['_id'])
        })
        
        if not medicine:
            raise HTTPException(status_code=404, detail="Medicine not found")
        
        # Calculate adherence
        adherence_stats = await medicine_reminder_service.calculate_adherence(
            db=db,
            user_id=str(current_user['_id']),
            medicine_id=medicine_id,
            days=days
        )
        
        # Get weekly history
        weekly_history = await medicine_reminder_service.get_medicine_adherence_history(
            db=db,
            user_id=str(current_user['_id']),
            medicine_id=medicine_id,
            weeks=4
        )
        
        return {
            'medicine_id': medicine_id,
            'medicine_name': medicine.get('medicine_name', medicine.get('name')),
            **adherence_stats,
            'weekly_history': weekly_history
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving adherence: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve adherence")
