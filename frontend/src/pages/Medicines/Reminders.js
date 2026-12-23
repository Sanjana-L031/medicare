import React, { useState, useEffect } from 'react';
import { useLanguage } from '../../context/LanguageContext';
import { medicinesAPI } from '../../services/api';
import ReminderCard from '../../components/reminders/ReminderCard';
import styles from './Reminders.module.css';

const Reminders = () => {
  const { t } = useLanguage();
  const [reminders, setReminders] = useState({
    pending: [],
    taken: [],
    skipped: [],
    missed: [],
    snoozed: []
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [notificationPermission, setNotificationPermission] = useState(
    'Notification' in window ? Notification.permission : 'denied'
  );

  useEffect(() => {
    fetchReminders();
    
    // Check for reminders every 60 seconds
    const interval = setInterval(() => {
      fetchReminders();
    }, 60000);

    return () => clearInterval(interval);
  }, []);

  const fetchReminders = async () => {
    try {
      setLoading(true);
      const response = await medicinesAPI.getTodayReminders();
      setReminders(response.data);
      
      // Check for pending reminders and notify if enabled
      if (response.data.pending && response.data.pending.length > 0) {
        checkAndNotify(response.data.pending);
      }
      if (response.data.snoozed && response.data.snoozed.length > 0) {
        checkAndNotify(response.data.snoozed);
      }
      
      setError(null);
    } catch (err) {
      console.error('Error fetching reminders:', err);
      setError(t('medicines.failedToLoadReminders'));
    } finally {
      setLoading(false);
    }
  };

  const checkAndNotify = (pendingReminders) => {
    if (notificationPermission !== 'granted') return;

    const now = new Date();
    
    pendingReminders.forEach((reminder) => {
      const reminderTime = new Date(reminder.reminder_date);
      const diffMinutes = (reminderTime - now) / (1000 * 60);

      // Notify if reminder is within 5 minutes or past due
      if (diffMinutes <= 5 && diffMinutes >= -5) {
        const notificationKey = `reminder_${reminder.id}_${reminderTime.getTime()}`;
        
        // Check if we've already shown this notification (using localStorage)
        if (!localStorage.getItem(notificationKey)) {
          new Notification(`💊 ${t('medicines.medicineReminderNotification')}`, {
            body: `${t('medicines.timeToTake')} ${reminder.medicine_name} (${reminder.medicine_dosage})`,
            icon: '/logo192.png',
            tag: reminder.id,
            requireInteraction: true
          });

          // Mark as notified
          localStorage.setItem(notificationKey, 'true');
          
          // Clean up old notification flags (older than 24 hours)
          cleanupOldNotifications();
        }
      }
    });
  };

  const cleanupOldNotifications = () => {
    const keys = Object.keys(localStorage);
    const oneDayAgo = Date.now() - (24 * 60 * 60 * 1000);
    
    keys.forEach((key) => {
      if (key.startsWith('reminder_')) {
        const timestamp = parseInt(key.split('_')[2]);
        if (timestamp && timestamp < oneDayAgo) {
          localStorage.removeItem(key);
        }
      }
    });
  };

  const requestNotificationPermission = async () => {
    if (!('Notification' in window)) {
      alert(t('medicines.browserNotSupportsNotifications'));
      return;
    }

    try {
      const permission = await Notification.requestPermission();
      setNotificationPermission(permission);
      
      if (permission === 'granted') {
        new Notification(t('medicines.notificationsEnabledSuccess'), {
          body: t('medicines.notificationsEnabledMessage'),
          icon: '/logo192.png'
        });
      }
    } catch (err) {
      console.error('Error requesting notification permission:', err);
    }
  };

  const getTotalCount = () => {
    return (
      reminders.pending.length +
      reminders.taken.length +
      reminders.skipped.length +
      reminders.missed.length +
      reminders.snoozed.length
    );
  };

  const getAdherenceRate = () => {
    const total = getTotalCount();
    if (total === 0) return 0;
    return Math.round((reminders.taken.length / total) * 100);
  };

  if (loading) {
    return <div className={styles.loading}>{t('medicines.loadingReminders')}</div>;
  }

  if (error) {
    return <div className={styles.error}>{error}</div>;
  }

  return (
    <div className={styles.remindersPage}>
      <div className={styles.pageHeader}>
        <h1>⏰ {t('medicines.todaysReminders')}</h1>
        {notificationPermission !== 'granted' && (
          <button
            className={styles.enableNotificationsBtn}
            onClick={requestNotificationPermission}
          >
            🔔 {t('medicines.enableNotifications')}
          </button>
        )}
      </div>

      <div className={styles.statsBar}>
        <div className={styles.stat}>
          <span className={styles.statValue}>{reminders.pending.length}</span>
          <span className={styles.statLabel}>{t('medicines.pending')}</span>
        </div>
        <div className={styles.stat}>
          <span className={styles.statValue}>{reminders.taken.length}</span>
          <span className={styles.statLabel}>{t('medicines.taken')}</span>
        </div>
        <div className={styles.stat}>
          <span className={styles.statValue}>{reminders.skipped.length}</span>
          <span className={styles.statLabel}>{t('medicines.skipped')}</span>
        </div>
        <div className={styles.stat}>
          <span className={styles.statValue}>{reminders.missed.length}</span>
          <span className={styles.statLabel}>{t('medicines.missed')}</span>
        </div>
        <div className={`${styles.stat} ${styles.adherenceStat}`}>
          <span className={styles.statValue}>{getAdherenceRate()}%</span>
          <span className={styles.statLabel}>{t('medicines.todaysAdherence')}</span>
        </div>
        <div className={styles.stat}>
          <span className={styles.statValue}>{reminders.snoozed.length}</span>
          <span className={styles.statLabel}>Snoozed</span>
        </div>
      </div>

      {getTotalCount() === 0 ? (
        <div className={styles.emptyState}>
          <div className={styles.emptyIcon}>💊</div>
          <h3>{t('medicines.noRemindersToday')}</h3>
          <p>{t('medicines.noRemindersDesc')}</p>
        </div>
      ) : (
        <div className={styles.reminderSections}>
          {reminders.pending.length > 0 && (
            <div className={styles.reminderSection}>
              <h2 className={styles.sectionTitle}>
                <span className={styles.sectionIcon}>⏰</span>
                {t('medicines.pending')} ({reminders.pending.length})
              </h2>
              <div className={styles.reminderGrid}>
                {reminders.pending.map((reminder) => (
                  <ReminderCard
                    key={reminder.id}
                    reminder={reminder}
                    onUpdate={fetchReminders}
                  />
                ))}
              </div>
            </div>
          )}

          {reminders.taken.length > 0 && (
            <div className={styles.reminderSection}>
              <h2 className={styles.sectionTitle}>
                <span className={styles.sectionIcon}>✅</span>
                {t('medicines.taken')} ({reminders.taken.length})
              </h2>
              <div className={styles.reminderGrid}>
                {reminders.taken.map((reminder) => (
                  <ReminderCard
                    key={reminder.id}
                    reminder={reminder}
                    onUpdate={fetchReminders}
                  />
                ))}
              </div>
            </div>
          )}

          {reminders.skipped.length > 0 && (
            <div className={styles.reminderSection}>
              <h2 className={styles.sectionTitle}>
                <span className={styles.sectionIcon}>⏭️</span>
                {t('medicines.skipped')} ({reminders.skipped.length})
              </h2>
              <div className={styles.reminderGrid}>
                {reminders.skipped.map((reminder) => (
                  <ReminderCard
                    key={reminder.id}
                    reminder={reminder}
                    onUpdate={fetchReminders}
                  />
                ))}
              </div>
            </div>
          )}

          {reminders.snoozed.length > 0 && (
            <div className={styles.reminderSection}>
              <h2 className={styles.sectionTitle}>
                <span className={styles.sectionIcon}>💤</span>
                Snoozed ({reminders.snoozed.length})
              </h2>
              <div className={styles.reminderGrid}>
                {reminders.snoozed.map((reminder) => (
                  <ReminderCard
                    key={reminder.id}
                    reminder={reminder}
                    onUpdate={fetchReminders}
                  />
                ))}
              </div>
            </div>
          )}

          {reminders.missed.length > 0 && (
            <div className={styles.reminderSection}>
              <h2 className={styles.sectionTitle}>
                <span className={styles.sectionIcon}>❌</span>
                {t('medicines.missed')} ({reminders.missed.length})
              </h2>
              <div className={styles.reminderGrid}>
                {reminders.missed.map((reminder) => (
                  <ReminderCard
                    key={reminder.id}
                    reminder={reminder}
                    onUpdate={fetchReminders}
                  />
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {notificationPermission === 'granted' && (
        <div className={styles.notificationStatus}>
          ✅ {t('medicines.browserNotificationsEnabled')}
        </div>
      )}
    </div>
  );
};

export default Reminders;
