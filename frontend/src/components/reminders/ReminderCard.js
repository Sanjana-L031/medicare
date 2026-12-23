import React, { useState } from 'react';
import { medicinesAPI } from '../../services/api';
import styles from './ReminderCard.module.css';

const ReminderCard = ({ reminder, onUpdate }) => {
  const [loading, setLoading] = useState(false);
  const [showNotes, setShowNotes] = useState(false);
  const [notes, setNotes] = useState('');
  const [snoozeMinutes, setSnoozeMinutes] = useState(15);

  const handleTake = async () => {
    if (loading) return;

    try {
      setLoading(true);
      await medicinesAPI.updateReminder(reminder.id, {
        status: 'taken',
        notes: notes || undefined
      });

      // Show success notification
      if ('Notification' in window && Notification.permission === 'granted') {
        new Notification('Medicine Taken ✅', {
          body: `${reminder.medicine_name} marked as taken`,
          icon: '/logo192.png'
        });
      }

      alert('Reminder marked as taken!');
      setNotes('');
      setShowNotes(false);
      if (onUpdate) onUpdate();
    } catch (err) {
      console.error('Error marking reminder as taken:', err);
      alert('Failed to mark reminder as taken. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleSkip = async () => {
    if (loading) return;

    const reason = window.prompt('Why are you skipping this dose? (optional)');
    
    try {
      setLoading(true);
      await medicinesAPI.updateReminder(reminder.id, {
        status: 'skipped',
        notes: reason || undefined
      });

      // Show notification
      if ('Notification' in window && Notification.permission === 'granted') {
        new Notification('Medicine Skipped', {
          body: `${reminder.medicine_name} marked as skipped`,
          icon: '/logo192.png'
        });
      }

      alert('Reminder marked as skipped');
      if (onUpdate) onUpdate();
    } catch (err) {
      console.error('Error marking reminder as skipped:', err);
      alert('Failed to mark reminder as skipped. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleSnooze = async () => {
    if (loading) return;

    try {
      setLoading(true);
      await medicinesAPI.updateReminder(reminder.id, {
        status: 'snoozed',
        snooze_minutes: snoozeMinutes
      });

      // Show notification
      if ('Notification' in window && Notification.permission === 'granted') {
        new Notification('Reminder Snoozed 💤', {
          body: `${reminder.medicine_name} snoozed for ${snoozeMinutes} minutes`,
          icon: '/logo192.png'
        });
      }

      alert(`Reminder snoozed for ${snoozeMinutes} minutes`);
      if (onUpdate) onUpdate();
    } catch (err) {
      console.error('Error snoozing reminder:', err);
      alert('Failed to snooze reminder. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const formatTime = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleTimeString('en-US', {
      hour: '2-digit',
      minute: '2-digit',
      hour12: true
    });
  };

  const isPending = reminder.status === 'pending';
  const isSnoozed = reminder.status === 'snoozed';

  return (
    <div className={`${styles.reminderCard} ${styles[reminder.status]}`}>
      <div className={styles.cardHeader}>
        <div className={styles.timeSection}>
          <span className={styles.timeIcon}>🕐</span>
          <span className={styles.time}>{reminder.reminder_time || formatTime(reminder.reminder_date)}</span>
        </div>
        <span className={`${styles.statusBadge} ${styles[reminder.status]}`}>
          {reminder.status}
        </span>
      </div>

      <div className={styles.cardBody}>
        <h4 className={styles.medicineName}>{reminder.medicine_name}</h4>
        {reminder.medicine_dosage && (
          <p className={styles.dosage}>{reminder.medicine_dosage}</p>
        )}
        
        {reminder.food_relation && reminder.food_relation !== 'no_preference' && (
          <div className={styles.foodInfo}>
            <span className={styles.foodIcon}>🍽️</span>
            <span className={styles.foodText}>
              {(reminder.food_relation === 'before' || reminder.food_relation === 'before_food') && 'Take before food'}
              {(reminder.food_relation === 'after' || reminder.food_relation === 'after_food') && 'Take after food'}
              {(reminder.food_relation === 'with' || reminder.food_relation === 'with_food') && 'Take with food'}
            </span>
          </div>
        )}

        {reminder.notes && (
          <div className={styles.notes}>
            <strong>Notes:</strong> {reminder.notes}
          </div>
        )}

        {isSnoozed && reminder.snoozed_until && (
          <div className={styles.snoozeInfo}>
            💤 Snoozed until {formatTime(reminder.snoozed_until)}
          </div>
        )}
      </div>

      {(isPending || isSnoozed) && (
        <div className={styles.cardActions}>
          <button
            className={`${styles.actionBtn} ${styles.takeBtn}`}
            onClick={() => setShowNotes(!showNotes)}
            disabled={loading}
          >
            ✅ Take
          </button>
          
          <button
            className={`${styles.actionBtn} ${styles.skipBtn}`}
            onClick={handleSkip}
            disabled={loading}
          >
            ⏭️ Skip
          </button>

          <div className={styles.snoozeGroup}>
            <select
              className={styles.snoozeSelect}
              value={snoozeMinutes}
              onChange={(e) => setSnoozeMinutes(parseInt(e.target.value))}
              disabled={loading}
            >
              <option value={5}>5 min</option>
              <option value={10}>10 min</option>
              <option value={15}>15 min</option>
              <option value={30}>30 min</option>
              <option value={60}>1 hour</option>
            </select>
            <button
              className={`${styles.actionBtn} ${styles.snoozeBtn}`}
              onClick={handleSnooze}
              disabled={loading}
            >
              💤 Snooze
            </button>
          </div>
        </div>
      )}

      {showNotes && (
        <div className={styles.notesSection}>
          <textarea
            className={styles.notesInput}
            placeholder="Add notes (optional)"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            rows="2"
          />
          <div className={styles.notesActions}>
            <button
              className={styles.confirmTakeBtn}
              onClick={handleTake}
              disabled={loading}
            >
              Confirm Taken
            </button>
            <button
              className={styles.cancelBtn}
              onClick={() => {
                setShowNotes(false);
                setNotes('');
              }}
              disabled={loading}
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {loading && (
        <div className={styles.loadingOverlay}>
          <div className={styles.spinner}></div>
        </div>
      )}
    </div>
  );
};

export default ReminderCard;
