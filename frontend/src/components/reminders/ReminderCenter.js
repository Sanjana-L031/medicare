import React, { useCallback, useEffect, useState } from 'react';
import { useLanguage } from '../../context/LanguageContext';
import { medicinesAPI } from '../../services/api';
import styles from './ReminderCenter.module.css';

/**
 * Global dose prompt.
 *
 * Runs on every authenticated page. When a dose becomes due (now or within
 * the 30-minute grace window the backend keeps it 'pending'), this shows an
 * in-app dialog asking the user to record the dose:
 *   Take   -> POST /reminders/{id}/take     (counts toward adherence)
 *   Skip   -> POST /reminders/{id}/skip     (counts toward adherence)
 *   Snooze -> POST /reminders/{id}/snooze   (asks again at the new time)
 * A browser notification is raised alongside the dialog when permitted.
 * Each due slot prompts exactly once (localStorage dedupe), so closing the
 * dialog with 'Remind me later' re-prompts on the next poll cycle.
 */
const GRACE_MINUTES = 30;
const PROMPT_KEY_PREFIX = 'dose_prompt_';

const ReminderCenter = () => {
  const { t } = useLanguage();
  const [dueReminder, setDueReminder] = useState(null);
  const [acting, setActing] = useState(false);

  const isDueNow = (reminder) => {
    const dueAt = reminder.snoozed_until || reminder.reminder_date;
    const diffMinutes = (new Date(dueAt) - new Date()) / (1000 * 60);
    return diffMinutes <= 1 && diffMinutes >= -GRACE_MINUTES;
  };

  const promptKey = (reminder) => {
    const dueAt = reminder.snoozed_until || reminder.reminder_date;
    return `${PROMPT_KEY_PREFIX}${reminder.id}_${new Date(dueAt).getTime()}`;
  };

  const raiseBrowserNotification = (reminder) => {
    if (!('Notification' in window) || Notification.permission !== 'granted') return;
    const dueAt = reminder.snoozed_until || reminder.reminder_date;
    const key = `reminder_${reminder.id}_${new Date(dueAt).getTime()}`;
    if (localStorage.getItem(key)) return;
    new Notification(`💊 ${t('medicines.medicineReminderNotification')}`, {
      body: `${t('medicines.timeToTake')} ${reminder.medicine_name} (${reminder.medicine_dosage})`,
      icon: '/logo192.png',
      tag: reminder.id,
      requireInteraction: true
    });
    localStorage.setItem(key, 'true');
  };

  const checkReminders = useCallback(async () => {
    try {
      const response = await medicinesAPI.getTodayReminders();
      const candidates = [
        ...(response.data.pending || []),
        ...(response.data.snoozed || [])
      ];
      const due = candidates.find(
        (r) => isDueNow(r) && !localStorage.getItem(promptKey(r))
      );
      if (due) {
        setDueReminder(due);
        raiseBrowserNotification(due);
      }
    } catch (err) {
      console.debug('Reminder check skipped:', err?.message);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [t]);

  useEffect(() => {
    checkReminders();
    const interval = setInterval(checkReminders, 30000);
    return () => clearInterval(interval);
  }, [checkReminders]);

  const markPromptShown = (reminder) => {
    localStorage.setItem(promptKey(reminder), 'true');
  };

  const handleAction = async (status, snoozeMinutes) => {
    if (!dueReminder || acting) return;
    setActing(true);
    try {
      await medicinesAPI.updateReminder(dueReminder.id, {
        status,
        snooze_minutes: snoozeMinutes
      });
      markPromptShown(dueReminder);
      setDueReminder(null);
    } catch (err) {
      console.error('Failed to record dose:', err);
      alert('Could not record your answer. Please try again.');
    } finally {
      setActing(false);
    }
  };

  const handleDismiss = () => {
    markPromptShown(dueReminder);
    setDueReminder(null);
  };

  if (!dueReminder) return null;

  const foodText = dueReminder.food_relation
    ? ` • ${dueReminder.food_relation.replace(/_/g, ' ')}`
    : '';

  return (
    <div className={styles.overlay}>
      <div className={styles.dialog}>
        <div className={styles.header}>
          <span>💊</span>
          <h3 className={styles.title}>
            {t('medicines.medicineReminderNotification') || 'Medicine Reminder'}
          </h3>
        </div>
        <div className={styles.medicine}>{dueReminder.medicine_name}</div>
        <div className={styles.meta}>
          {dueReminder.medicine_dosage} • {dueReminder.reminder_time}{foodText}
        </div>
        <div className={styles.meta}>
          Did you take this dose? Recording your answer keeps your adherence
          rate accurate.
        </div>
        <div className={styles.actions}>
          <button
            className={`${styles.btn} ${styles.take}`}
            onClick={() => handleAction('taken')}
            disabled={acting}
          >
            ✅ Yes, taken
          </button>
          <button
            className={`${styles.btn} ${styles.skip}`}
            onClick={() => handleAction('skipped')}
            disabled={acting}
          >
            ⏭️ Skipped
          </button>
          <button
            className={`${styles.btn} ${styles.snooze}`}
            onClick={() => handleAction('snoozed', 15)}
            disabled={acting}
          >
            💤 Snooze 15m
          </button>
        </div>
        <button className={styles.later} onClick={handleDismiss} disabled={acting}>
          Remind me later
        </button>
      </div>
    </div>
  );
};

export default ReminderCenter;
