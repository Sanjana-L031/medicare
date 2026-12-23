"""
Medicine Reminder Service
Manages medicine reminders, scheduling, and adherence tracking
"""
import logging
from datetime import datetime, timedelta, time as dt_time
from typing import List, Dict, Any, Optional
from bson import ObjectId

logger = logging.getLogger(__name__)


def _serialize(doc: Dict) -> Dict:
    """Recursively convert ObjectId and datetime to JSON-serializable types."""
    out = {}
    for k, v in doc.items():
        if isinstance(v, ObjectId):
            out[k] = str(v)
        elif isinstance(v, datetime):
            out[k] = v.isoformat()
        elif isinstance(v, dict):
            out[k] = _serialize(v)
        elif isinstance(v, list):
            out[k] = [_serialize(i) if isinstance(i, dict) else (str(i) if isinstance(i, ObjectId) else i) for i in v]
        else:
            out[k] = v
    return out


class MedicineReminderService:
    """Service for managing medicine reminders and adherence"""
    
    def __init__(self):
        """Initialize reminder service"""
        pass
    
    def generate_reminders_for_medicine(
        self,
        medicine: Dict[str, Any],
        days_ahead: int = 7
    ) -> List[Dict[str, Any]]:
        """
        Generate reminders for a medicine for the next N days
        
        Args:
            medicine: Medicine document
            days_ahead: Number of days to generate reminders for
            
        Returns:
            List of reminder documents to create
        """
        reminders = []
        
        # Check if reminders are enabled
        if not medicine.get('reminders_enabled', True):
            return reminders
        
        # Get timing (list of times like ["08:00", "20:00"])
        timing = medicine.get('timing', [])
        if not timing:
            return reminders
        
        # Get date range
        start_date = medicine.get('start_date')
        end_date = medicine.get('end_date')
        is_continuous = medicine.get('is_continuous', False)
        
        if not start_date:
            return reminders
        
        # Convert start_date to datetime if it's not already
        if isinstance(start_date, str):
            start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        
        # Generate reminders for each day
        today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        
        for day_offset in range(days_ahead):
            current_date = today + timedelta(days=day_offset)
            
            # Check if we're within the medicine's date range
            if current_date < start_date.replace(hour=0, minute=0, second=0, microsecond=0):
                continue
            
            if not is_continuous and end_date:
                if isinstance(end_date, str):
                    end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
                if current_date > end_date:
                    continue
            
            # Generate reminder for each time slot
            for time_str in timing:
                try:
                    # Parse time (format: "HH:MM")
                    hour, minute = map(int, time_str.split(':'))
                    reminder_datetime = current_date.replace(hour=hour, minute=minute, second=0, microsecond=0)
                    
                    # Only create reminders for future times
                    if reminder_datetime > datetime.utcnow():
                        reminders.append({
                            'user_id': medicine['user_id'],
                            'medicine_id': medicine['_id'],
                            'reminder_time': time_str,
                            'reminder_date': reminder_datetime,
                            'status': 'pending',
                            'created_at': datetime.utcnow(),
                            'updated_at': datetime.utcnow()
                        })
                        
                except (ValueError, AttributeError) as e:
                    logger.error(f"Error parsing time {time_str}: {str(e)}")
                    continue
        
        return reminders
    
    async def get_upcoming_reminders(
        self,
        db,
        user_id: str,
        hours_ahead: int = 24
    ) -> List[Dict[str, Any]]:
        """
        Get upcoming reminders for a user
        
        Args:
            db: Database connection
            user_id: User ID
            hours_ahead: Number of hours to look ahead
            
        Returns:
            List of upcoming reminders with medicine details
        """
        now = datetime.utcnow()
        until = now + timedelta(hours=hours_ahead)
        
        # Query reminders
        cursor = db.medicine_reminders.find({
            'user_id': ObjectId(user_id),
            'status': 'pending',
            'reminder_date': {
                '$gte': now,
                '$lte': until
            }
        }).sort('reminder_date', 1).limit(10)
        
        reminders = await cursor.to_list(length=10)
        return [_serialize(r) for r in reminders]
    
    async def get_todays_reminders(
        self,
        db,
        user_id: str
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Get today's reminders categorized by status
        
        Args:
            db: Database connection
            user_id: User ID
            
        Returns:
            Dictionary with pending, taken, skipped, missed reminders
        """
        # Get start and end of today
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start + timedelta(days=1)
        
        # Query all of today's reminders
        cursor = db.medicine_reminders.find({
            'user_id': ObjectId(user_id),
            'reminder_date': {
                '$gte': today_start,
                '$lt': today_end
            }
        })
        
        all_reminders = await cursor.to_list(length=100)
        
        # Categorize by status
        pending = []
        taken = []
        skipped = []
        missed = []
        
        now = datetime.utcnow()
        
        for reminder in all_reminders:
            # Auto-mark as missed if past and still pending
            if reminder['status'] == 'pending' and reminder['reminder_date'] < now:
                # Mark as missed
                await db.medicine_reminders.update_one(
                    {'_id': reminder['_id']},
                    {
                        '$set': {
                            'status': 'missed',
                            'marked_missed_at': now,
                            'updated_at': now
                        }
                    }
                )
                reminder['status'] = 'missed'
                reminder['marked_missed_at'] = now
            
            # Categorize
            if reminder['status'] == 'pending':
                pending.append(reminder)
            elif reminder['status'] == 'taken':
                taken.append(reminder)
            elif reminder['status'] == 'skipped':
                skipped.append(reminder)
            elif reminder['status'] == 'missed':
                missed.append(reminder)
        
        return {
            'pending': [_serialize(r) for r in pending],
            'taken': [_serialize(r) for r in taken],
            'skipped': [_serialize(r) for r in skipped],
            'missed': [_serialize(r) for r in missed]
        }
    
    async def mark_reminder_taken(
        self,
        db,
        reminder_id: str,
        notes: Optional[str] = None
    ) -> bool:
        """
        Mark a reminder as taken
        
        Args:
            db: Database connection
            reminder_id: Reminder ID
            notes: Optional notes
            
        Returns:
            True if successful
        """
        now = datetime.utcnow()
        
        update_data = {
            'status': 'taken',
            'taken_at': now,
            'updated_at': now
        }
        
        if notes:
            update_data['notes'] = notes
        
        result = await db.medicine_reminders.update_one(
            {'_id': ObjectId(reminder_id)},
            {'$set': update_data}
        )
        
        return result.modified_count > 0
    
    async def mark_reminder_skipped(
        self,
        db,
        reminder_id: str,
        notes: Optional[str] = None
    ) -> bool:
        """
        Mark a reminder as skipped
        
        Args:
            db: Database connection
            reminder_id: Reminder ID
            notes: Optional notes
            
        Returns:
            True if successful
        """
        now = datetime.utcnow()
        
        update_data = {
            'status': 'skipped',
            'skipped_at': now,
            'updated_at': now
        }
        
        if notes:
            update_data['notes'] = notes
        
        result = await db.medicine_reminders.update_one(
            {'_id': ObjectId(reminder_id)},
            {'$set': update_data}
        )
        
        return result.modified_count > 0
    
    async def snooze_reminder(
        self,
        db,
        reminder_id: str,
        snooze_minutes: int = 15
    ) -> bool:
        """
        Snooze a reminder
        
        Args:
            db: Database connection
            reminder_id: Reminder ID
            snooze_minutes: Minutes to snooze
            
        Returns:
            True if successful
        """
        now = datetime.utcnow()
        snoozed_until = now + timedelta(minutes=snooze_minutes)
        
        result = await db.medicine_reminders.update_one(
            {'_id': ObjectId(reminder_id)},
            {
                '$set': {
                    'status': 'snoozed',
                    'snoozed_at': now,
                    'snoozed_until': snoozed_until,
                    'updated_at': now
                }
            }
        )
        
        return result.modified_count > 0
    
    async def calculate_adherence(
        self,
        db,
        user_id: str,
        medicine_id: Optional[str] = None,
        days: int = 7
    ) -> Dict[str, Any]:
        """
        Calculate adherence rate for a medicine or all medicines
        
        Args:
            db: Database connection
            user_id: User ID
            medicine_id: Optional medicine ID (if None, calculate for all)
            days: Number of days to calculate for
            
        Returns:
            Adherence statistics
        """
        # Get date range
        end_date = datetime.utcnow().replace(hour=23, minute=59, second=59, microsecond=999999)
        start_date = end_date - timedelta(days=days)
        start_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
        
        # Build query
        query = {
            'user_id': ObjectId(user_id),
            'reminder_date': {
                '$gte': start_date,
                '$lte': end_date
            }
        }
        
        if medicine_id:
            query['medicine_id'] = ObjectId(medicine_id)
        
        # Get all reminders in date range
        cursor = db.medicine_reminders.find(query)
        reminders = await cursor.to_list(length=1000)
        
        # Count by status
        total = len(reminders)
        taken = sum(1 for r in reminders if r['status'] == 'taken')
        skipped = sum(1 for r in reminders if r['status'] == 'skipped')
        missed = sum(1 for r in reminders if r['status'] == 'missed')
        pending = sum(1 for r in reminders if r['status'] == 'pending')
        
        # Calculate adherence rate (taken / (total - pending))
        completed = total - pending
        adherence_rate = (taken / completed * 100) if completed > 0 else 0.0
        
        return {
            'period_start': start_date.isoformat(),
            'period_end': end_date.isoformat(),
            'total_doses': total,
            'taken_doses': taken,
            'skipped_doses': skipped,
            'missed_doses': missed,
            'pending_doses': pending,
            'adherence_rate': round(adherence_rate, 1)
        }
    
    async def get_medicine_adherence_history(
        self,
        db,
        user_id: str,
        medicine_id: str,
        weeks: int = 4
    ) -> List[Dict[str, Any]]:
        """
        Get weekly adherence history for a medicine
        
        Args:
            db: Database connection
            user_id: User ID
            medicine_id: Medicine ID
            weeks: Number of weeks to retrieve
            
        Returns:
            List of weekly adherence data
        """
        history = []
        
        for week in range(weeks):
            # Calculate week range
            end_date = datetime.utcnow() - timedelta(weeks=week)
            start_date = end_date - timedelta(days=7)
            
            # Get adherence for this week
            adherence = await self.calculate_adherence(
                db=db,
                user_id=user_id,
                medicine_id=medicine_id,
                days=7
            )
            
            adherence['week_number'] = weeks - week
            history.append(adherence)
        
        return list(reversed(history))
    
    def get_next_reminder_time(
        self,
        timing: List[str]
    ) -> Optional[datetime]:
        """
        Get the next reminder time from a list of daily times
        
        Args:
            timing: List of times in HH:MM format
            
        Returns:
            Next reminder datetime or None
        """
        if not timing:
            return None
        
        now = datetime.utcnow()
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        tomorrow = today + timedelta(days=1)
        
        next_times = []
        
        for time_str in timing:
            try:
                hour, minute = map(int, time_str.split(':'))
                
                # Try today
                reminder_time = today.replace(hour=hour, minute=minute)
                if reminder_time > now:
                    next_times.append(reminder_time)
                else:
                    # Try tomorrow
                    reminder_time = tomorrow.replace(hour=hour, minute=minute)
                    next_times.append(reminder_time)
                    
            except (ValueError, AttributeError):
                continue
        
        return min(next_times) if next_times else None


# Singleton instance
medicine_reminder_service = MedicineReminderService()
