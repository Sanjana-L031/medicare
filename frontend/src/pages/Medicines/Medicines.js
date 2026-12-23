import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useLanguage } from '../../context/LanguageContext';
import { medicinesAPI } from '../../services/api';
import styles from './Medicines.module.css';

const Medicines = () => {
  const { t } = useLanguage();
  const [searchParams, setSearchParams] = useSearchParams();
  const [activeTab, setActiveTab] = useState(searchParams.get('tab') || 'medicines');
  
  // Data states
  const [dashboard, setDashboard] = useState(null);
  const [medicines, setMedicines] = useState([]);
  const [reminders, setReminders] = useState([]);
  const [interactions, setInteractions] = useState([]);
  const [adherence, setAdherence] = useState(null);
  
  // UI states
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [showAddForm, setShowAddForm] = useState(false);
  const [selectedMedicine, setSelectedMedicine] = useState(null);
  const [showInteractionCheck, setShowInteractionCheck] = useState(false);
  const [interactionResult, setInteractionResult] = useState(null);
  
  // Form state
  const [formData, setFormData] = useState({
    name: '',
    active_ingredient: '',
    dosage: '',
    frequency: '',
    timing: [''],
    food_relation: 'no_preference',
    start_date: new Date().toISOString().split('T')[0],
    end_date: '',
    is_continuous: false,
    prescribing_doctor: '',
    purpose: '',
    notes: '',
    reminders_enabled: true
  });

  useEffect(() => {
    fetchData();
  }, []);

  useEffect(() => {
    const tab = searchParams.get('tab') || 'medicines';
    setActiveTab(tab);
  }, [searchParams]);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [dashboardRes, medicinesRes, remindersRes] = await Promise.all([
        medicinesAPI.getDashboard().catch(() => ({ data: null })),
        medicinesAPI.getAll().catch(() => ({ data: [] })),
        medicinesAPI.getTodayReminders().catch(() => ({ data: { pending: [], taken: [], missed: [], skipped: [], snoozed: [] } })),
      ]);

      setDashboard(dashboardRes.data);
      const allMeds = medicinesRes.data || [];
      setMedicines(allMeds);

      // Flatten reminders — backend returns { pending, taken, missed, skipped }
      const remData = remindersRes.data || { pending: [], taken: [], missed: [], skipped: [], snoozed: [] };
      const allReminders = [
        ...(remData.pending || []),
        ...(remData.taken || []),
        ...(remData.missed || []),
        ...(remData.skipped || []),
        ...(remData.snoozed || []),
      ];
      setReminders(allReminders);

      // Adherence: calculated from today's reminder data
      const taken = (remData.taken || []).length;
      const missed = (remData.missed || []).length;
      const skipped = (remData.skipped || []).length;
      const total = taken + missed + skipped;
      setAdherence({
        doses_scheduled: total,
        doses_taken: taken,
        doses_missed: missed,
        doses_skipped: skipped,
        adherence_percentage: total > 0
          ? Math.round((taken / total) * 100)
          : (dashboardRes.data?.adherence_rate ?? null)
      });

      // Interactions — fetch whenever there are 2+ active medicines
      const activeMeds = allMeds.filter(m => m.status === 'active');
      if (activeMeds.length >= 2) {
        try {
          const names = activeMeds.map(m => m.medicine_name || m.name).filter(Boolean);
          const intRes = await medicinesAPI.checkInteractions({ medicine_names: names });
          setInteractions(intRes.data?.has_interactions ? (intRes.data.interactions || []) : []);
        } catch {
          setInteractions([]);
        }
      } else {
        setInteractions([]);
      }

      setLoading(false);
    } catch (err) {
      console.error('Error fetching data:', err);
      setError(t('errors.failedToLoad') || 'Failed to load medicines');
      setLoading(false);
    }
  };

  const handleTabChange = (tab) => {
    setActiveTab(tab);
    setSearchParams({ tab });
    setError(null);
    setSuccess(null);
  };

  const handleInputChange = (e) => {
    const { name, value, type, checked } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value
    }));
  };

  const handleTimingChange = (index, value) => {
    const newTiming = [...formData.timing];
    newTiming[index] = value;
    setFormData(prev => ({ ...prev, timing: newTiming }));
  };

  const handleTimePickerChange = (index, field, value) => {
    const newTiming = [...formData.timing];
    const currentTime = newTiming[index] || { hour: '12', minute: '00', period: 'AM' };
    
    // Parse existing time if it's in HH:MM format
    let timeObj;
    if (typeof currentTime === 'string') {
      const [hours, minutes] = currentTime.split(':');
      const hour24 = parseInt(hours);
      timeObj = {
        hour: (hour24 % 12 || 12).toString(),
        minute: minutes || '00',
        period: hour24 >= 12 ? 'PM' : 'AM'
      };
    } else {
      timeObj = { ...currentTime };
    }
    
    timeObj[field] = value;
    
    // Convert to 24-hour format for backend
    let hour24 = parseInt(timeObj.hour);
    if (timeObj.period === 'PM' && hour24 !== 12) {
      hour24 += 12;
    } else if (timeObj.period === 'AM' && hour24 === 12) {
      hour24 = 0;
    }
    
    const time24 = `${hour24.toString().padStart(2, '0')}:${timeObj.minute}`;
    newTiming[index] = time24;
    setFormData(prev => ({ ...prev, timing: newTiming }));
  };

  const addTimingSlot = () => {
    setFormData(prev => ({
      ...prev,
      timing: [...prev.timing, '']
    }));
  };

  const removeTimingSlot = (index) => {
    const newTiming = formData.timing.filter((_, i) => i !== index);
    setFormData(prev => ({ ...prev, timing: newTiming }));
  };

  const checkInteractions = async (medicineName) => {
    try {
      const response = await medicinesAPI.checkInteractions({
        new_medicine_name: medicineName,
        medicine_ids: []
      });
      setInteractionResult(response.data);
      setShowInteractionCheck(true);
    } catch (err) {
      console.error('Error checking interactions:', err);
      // Don't block adding medicine if interaction check fails
      setInteractionResult({ has_interactions: false, interactions: [], disclaimer: '' });
      setShowInteractionCheck(true);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!formData.name || !formData.dosage || !formData.frequency) {
      setError(t('medicines.form.nameRequired'));
      return;
    }

    const cleanedTiming = formData.timing.filter(t => t.trim() !== '');
    if (cleanedTiming.length === 0) {
      setError(t('medicines.form.timingRequired') || 'Please add at least one timing');
      return;
    }

    await checkInteractions(formData.name);
  };

  const confirmAddMedicine = async () => {
    try {
      const cleanedTiming = formData.timing.filter(t => t.trim() !== '');
      const submitData = {
        medicine_name: formData.name,  // Fixed: backend expects medicine_name
        active_ingredient: formData.active_ingredient,
        dosage: formData.dosage,
        frequency: formData.frequency,
        timing: cleanedTiming,
        food_relation: formData.food_relation,
        start_date: formData.start_date,
        end_date: formData.end_date || null,
        is_continuous: formData.is_continuous,
        prescribing_doctor: formData.prescribing_doctor,
        purpose: formData.purpose,
        notes: formData.notes,
        reminders_enabled: formData.reminders_enabled
      };

      await medicinesAPI.create(submitData);

      setSuccess(t('medicines.addSuccess'));
      setShowAddForm(false);
      setShowInteractionCheck(false);
      setInteractionResult(null);
      resetForm();
      await fetchData();  // Fixed: await the refresh
      
      setTimeout(() => setSuccess(null), 3000);
    } catch (err) {
      console.error('Error adding medicine:', err);
      setError(err.response?.data?.detail || t('medicines.addError'));
    }
  };

  const resetForm = () => {
    setFormData({
      name: '',
      active_ingredient: '',
      dosage: '',
      frequency: '',
      timing: [''],
      food_relation: 'no_preference',
      start_date: new Date().toISOString().split('T')[0],
      end_date: '',
      is_continuous: false,
      prescribing_doctor: '',
      purpose: '',
      notes: '',
      reminders_enabled: true
    });
  };

  const deleteMedicine = async (medicineId) => {
    if (!window.confirm(t('medicines.deleteConfirm'))) {
      return;
    }

    try {
      await medicinesAPI.delete(medicineId);
      setSuccess(t('medicines.deleteSuccess'));
      await fetchData();  // Fixed: await the refresh
      
      setTimeout(() => setSuccess(null), 3000);
    } catch (err) {
      console.error('Error deleting medicine:', err);
      setError(t('medicines.deleteError'));
    }
  };

  const markReminderStatus = async (reminderId, status) => {
    try {
      await medicinesAPI.updateReminder(reminderId, { status });
      setSuccess(t('medicines.takenSuccess'));
      await fetchData();  // Fixed: await the refresh
      
      setTimeout(() => setSuccess(null), 3000);
    } catch (err) {
      console.error('Error updating reminder:', err);
      setError(t('medicines.takenError'));
    }
  };

  const viewMedicineDetails = (medicine) => {
    setSelectedMedicine(medicine);
  };

  // Categorize medicines
  const activeMedicines = medicines.filter(m => m.status === 'active');
  const completedMedicines = medicines.filter(m => m.status === 'completed');
  const discontinuedMedicines = medicines.filter(m => m.status === 'discontinued');

  // Categorize reminders
  const now = new Date();
  const todayReminders = reminders.filter(r => {
    const reminderDate = new Date(r.reminder_date);
    return reminderDate.toDateString() === now.toDateString();
  });

  const upcomingReminders = reminders.filter(r => {
    const reminderDate = new Date(r.reminder_date);
    return reminderDate > now && reminderDate.toDateString() !== now.toDateString();
  });

  const takenReminders = todayReminders.filter(r => r.status === 'taken');
  const skippedReminders = todayReminders.filter(r => r.status === 'skipped');
  const snoozedReminders = todayReminders.filter(r => r.status === 'snoozed');
  const missedReminders = todayReminders.filter(r => {
    const reminderTime = new Date(`${r.reminder_date}T${r.reminder_time}`);
    return r.status === 'pending' && reminderTime < now;
  });
  const pendingReminders = todayReminders.filter(r => {
    const reminderTime = new Date(`${r.reminder_date}T${r.reminder_time}`);
    return r.status === 'pending' && reminderTime >= now;
  });

  // Format date
  const formatDate = (dateString) => {
    if (!dateString) return 'N/A';
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    });
  };

  // Format time
  const formatTime = (timeString) => {
    if (!timeString) return '';
    const [hours, minutes] = timeString.split(':');
    const hour = parseInt(hours);
    const ampm = hour >= 12 ? 'PM' : 'AM';
    const displayHour = hour % 12 || 12;
    return `${displayHour}:${minutes} ${ampm}`;
  };

  // Render Medicine Card
  const renderMedicineCard = (medicine) => (
    <div key={medicine.id} className={styles.medicineCard}>
      <div className={styles.medicineHeader}>
        <div>
          <h4>{medicine.name}</h4>
          {medicine.active_ingredient && (
            <span className={styles.activeIngredient}>{medicine.active_ingredient}</span>
          )}
        </div>
        <span className={`${styles.statusBadge} ${styles[medicine.status]}`}>
          {medicine.status}
        </span>
      </div>

      <div className={styles.medicineBody}>
        <div className={styles.medicineRow}>
          <span className={styles.icon}>💊</span>
          <div>
            <div className={styles.label}>{t('medicines.dosage')}</div>
            <div className={styles.value}>{medicine.dosage}</div>
          </div>
        </div>

        <div className={styles.medicineRow}>
          <span className={styles.icon}>🔄</span>
          <div>
            <div className={styles.label}>{t('medicines.frequency')}</div>
            <div className={styles.value}>{medicine.frequency}</div>
          </div>
        </div>

        {medicine.timing && medicine.timing.length > 0 && (
          <div className={styles.medicineRow}>
            <span className={styles.icon}>⏰</span>
            <div>
              <div className={styles.label}>{t('medicines.timing')}</div>
              <div className={styles.timingList}>
                {medicine.timing.map((time, idx) => (
                  <span key={idx} className={styles.timeTag}>{formatTime(time)}</span>
                ))}
              </div>
            </div>
          </div>
        )}

        <div className={styles.medicineRow}>
          <span className={styles.icon}>📅</span>
          <div>
            <div className={styles.label}>{t('medicines.duration')}</div>
            <div className={styles.value}>
              {formatDate(medicine.start_date)} 
              {medicine.end_date ? ` - ${formatDate(medicine.end_date)}` : ` (${t('medicines.ongoing') || 'Ongoing'})`}
            </div>
          </div>
        </div>

        {medicine.food_relation && medicine.food_relation !== 'no_preference' && (
          <div className={styles.medicineRow}>
            <span className={styles.icon}>🍽️</span>
            <div>
              <div className={styles.label}>{t('medicines.foodRelation') || 'Food Relation'}</div>
              <div className={styles.value}>
                {medicine.food_relation.replace('_', ' ')}
              </div>
            </div>
          </div>
        )}

        {medicine.purpose && (
          <div className={styles.medicineRow}>
            <span className={styles.icon}>📝</span>
            <div>
              <div className={styles.label}>{t('medicines.purpose')}</div>
              <div className={styles.value}>{medicine.purpose}</div>
            </div>
          </div>
        )}

        {medicine.notes && (
          <div className={styles.medicineNotes}>
            <strong>{t('medicines.instructions')}:</strong> {medicine.notes}
          </div>
        )}
      </div>

      <div className={styles.medicineActions}>
        <button
          className={styles.viewBtn}
          onClick={() => viewMedicineDetails(medicine)}
        >
          {t('medicines.viewDetails')}
        </button>
        {medicine.status === 'active' && (
          <button
            className={styles.deleteBtn}
            onClick={() => deleteMedicine(medicine.id)}
          >
            {t('medicines.discontinue')}
          </button>
        )}
      </div>
    </div>
  );

  // Render Medicines Tab
  const renderMedicinesTab = () => (
    <div className={styles.medicinesTab}>
      {/* Active Medicines */}
      {activeMedicines.length > 0 && (
        <div className={styles.medicineSection}>
          <h3>💊 {t('medicines.activeMedicines')} ({activeMedicines.length})</h3>
          <div className={styles.medicineGrid}>
            {activeMedicines.map(renderMedicineCard)}
          </div>
        </div>
      )}

      {/* Upcoming Dose */}
      {dashboard?.upcoming_doses && dashboard.upcoming_doses.length > 0 && (
        <div className={styles.medicineSection}>
          <h3>⏰ {t('medicines.upcomingDose') || 'Upcoming Dose'}</h3>
          <div className={styles.upcomingDose}>
            <div className={styles.doseTime}>
              <span className={styles.timeIcon}>🕐</span>
              <span className={styles.timeText}>{formatTime(dashboard.upcoming_doses[0].time)}</span>
            </div>
            <div className={styles.doseDetails}>
              <div className={styles.doseName}>{dashboard.upcoming_doses[0].medicine_name}</div>
              <div className={styles.doseDosage}>{dashboard.upcoming_doses[0].dosage}</div>
              {dashboard.upcoming_doses[0].food_relation && dashboard.upcoming_doses[0].food_relation !== 'no_preference' && (
                <div className={styles.doseFood}>
                  {dashboard.upcoming_doses[0].food_relation === 'before' && `🍽️ ${t('medicines.beforeFood')}`}
                  {dashboard.upcoming_doses[0].food_relation === 'after' && `🍽️ ${t('medicines.afterFood')}`}
                  {dashboard.upcoming_doses[0].food_relation === 'with' && `🍽️ ${t('medicines.withFood')}`}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Missed Doses */}
        {missedReminders.length > 0 && (
          <div className={styles.medicineSection}>
            <h3>❌ {t('medicines.missedReminders')} ({missedReminders.length})</h3>
            <div className={styles.missedList}>
              {missedReminders.map(reminder => (
                <div key={reminder.id} className={styles.missedItem}>
                  <div className={styles.missedInfo}>
                    <div className={styles.missedName}>{reminder.medicine_name || reminder.medicine?.name || 'Unknown'}</div>
                    <div className={styles.missedTime}>{formatTime(reminder.reminder_time)}</div>
                  </div>
                  <button
                    className={styles.markTakenBtn}
                    onClick={() => markReminderStatus(reminder.id, 'taken')}
                  >
                    {t('medicines.markTaken')}
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

      {/* Completed Medicines */}
      {completedMedicines.length > 0 && (
        <div className={styles.medicineSection}>
          <h3>✅ {t('medicines.completedMedicines')} ({completedMedicines.length})</h3>
          <div className={styles.medicineGrid}>
            {completedMedicines.map(renderMedicineCard)}
          </div>
        </div>
      )}

      {/* Empty State */}
      {medicines.length === 0 && (
        <div className={styles.emptyState}>
          <div className={styles.emptyIcon}>💊</div>
          <h3>{t('medicines.noMedicines')}</h3>
          <p>{t('medicines.addYourFirst')}</p>
          <button
            className={styles.primaryBtn}
            onClick={() => setShowAddForm(true)}
          >
            + {t('medicines.addMedicine')}
          </button>
        </div>
      )}
    </div>
  );

  // Render Reminders Tab
  const renderRemindersTab = () => {
    // Helper to get medicine name from reminder (backend puts it at top level)
    const getMedName = r => r.medicine_name || r.medicine?.name || 'Unknown';
    const getMedDosage = r => r.medicine_dosage || r.medicine?.dosage || '';

    return (
    <div className={styles.remindersTab}>
      {/* Today's Reminders */}
      <div className={styles.reminderSection}>
        <h3>📅 Today's Reminders</h3>

        {/* Pending */}
        {pendingReminders.length > 0 && (
          <div className={styles.reminderCategory}>
            <h4>⏰ Pending ({pendingReminders.length})</h4>
            <div className={styles.reminderList}>
              {pendingReminders.map(reminder => (
                <div key={reminder.id} className={`${styles.reminderCard} ${styles.pending}`}>
                  <div className={styles.reminderTime}>{formatTime(reminder.reminder_time)}</div>
                  <div className={styles.reminderDetails}>
                    <div className={styles.reminderName}>{getMedName(reminder)}</div>
                    <div className={styles.reminderDosage}>{getMedDosage(reminder)}</div>
                  </div>
                  <div className={styles.reminderActions}>
                    <button onClick={() => markReminderStatus(reminder.id, 'taken')} className={styles.takenBtn}>
                      ✓ Taken
                    </button>
                    <button onClick={() => markReminderStatus(reminder.id, 'skipped')} className={styles.skipBtn}>
                      Skip
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Taken */}
        {takenReminders.length > 0 && (
          <div className={styles.reminderCategory}>
            <h4>✅ Taken ({takenReminders.length})</h4>
            <div className={styles.reminderList}>
              {takenReminders.map(reminder => (
                <div key={reminder.id} className={`${styles.reminderCard} ${styles.taken}`}>
                  <div className={styles.reminderTime}>{formatTime(reminder.reminder_time)}</div>
                  <div className={styles.reminderDetails}>
                    <div className={styles.reminderName}>{getMedName(reminder)}</div>
                    <div className={styles.reminderDosage}>{getMedDosage(reminder)}</div>
                  </div>
                  <div className={styles.statusTag}>Taken</div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Skipped */}
        {skippedReminders.length > 0 && (
          <div className={styles.reminderCategory}>
            <h4>⊘ Skipped ({skippedReminders.length})</h4>
            <div className={styles.reminderList}>
              {skippedReminders.map(reminder => (
                <div key={reminder.id} className={`${styles.reminderCard} ${styles.skipped}`}>
                  <div className={styles.reminderTime}>{formatTime(reminder.reminder_time)}</div>
                  <div className={styles.reminderDetails}>
                    <div className={styles.reminderName}>{getMedName(reminder)}</div>
                    <div className={styles.reminderDosage}>{getMedDosage(reminder)}</div>
                  </div>
                  <div className={styles.statusTag}>Skipped</div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Missed */}
        {missedReminders.length > 0 && (
          <div className={styles.reminderCategory}>
            <h4>❌ Missed ({missedReminders.length})</h4>
            <div className={styles.reminderList}>
              {missedReminders.map(reminder => (
                <div key={reminder.id} className={`${styles.reminderCard} ${styles.missed}`}>
                  <div className={styles.reminderTime}>{formatTime(reminder.reminder_time)}</div>
                  <div className={styles.reminderDetails}>
                    <div className={styles.reminderName}>{getMedName(reminder)}</div>
                    <div className={styles.reminderDosage}>{getMedDosage(reminder)}</div>
                  </div>
                  <button
                    className={styles.markTakenBtn}
                    onClick={() => markReminderStatus(reminder.id, 'taken')}
                  >
                    Mark as Taken
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {todayReminders.length === 0 && (
          <div className={styles.emptyState}>
            <div className={styles.emptyIcon}>✅</div>
            <p>No reminders for today</p>
            <p className={styles.subtext}>
              Add medicines with reminders enabled to see today's schedule here.
            </p>
          </div>
        )}
      </div>

      {/* Upcoming Reminders */}
      {upcomingReminders.length > 0 && (
        <div className={styles.reminderSection}>
          <h3>📆 Upcoming Reminders</h3>
          <div className={styles.reminderList}>
            {upcomingReminders.slice(0, 10).map(reminder => (
              <div key={reminder.id} className={`${styles.reminderCard} ${styles.upcoming}`}>
                <div className={styles.reminderDate}>
                  {formatDate(reminder.reminder_date)}
                </div>
                <div className={styles.reminderTime}>{formatTime(reminder.reminder_time)}</div>
                <div className={styles.reminderDetails}>
                  <div className={styles.reminderName}>{getMedName(reminder)}</div>
                  <div className={styles.reminderDosage}>{getMedDosage(reminder)}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
    );
  };

  // Render Interactions Tab
  const renderInteractionsTab = () => {
    const activeMeds = medicines.filter(m => m.status === 'active');

    return (
    <div className={styles.interactionsTab}>
      <div className={styles.interactionsHeader}>
        <h3>⚠️ {t('medicines.interactionsTitle')}</h3>
        <p className={styles.interactionsSubtitle}>
          {t('medicines.interactionsSubtitle')}
        </p>
      </div>

      {/* Show which medicines were checked */}
      {activeMeds.length > 0 && (
        <div style={{
          background: '#f8fafc', border: '1px solid #e2e8f0',
          borderRadius: '8px', padding: '12px 16px', marginBottom: '1rem'
        }}>
          <div style={{ fontSize: '0.85rem', color: '#475569', marginBottom: '6px' }}>
            <strong>Active medicines checked ({activeMeds.length}):</strong>
          </div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
            {activeMeds.map(m => (
              <span key={m.id} style={{
                background: '#dbeafe', color: '#1d4ed8',
                padding: '3px 10px', borderRadius: '12px', fontSize: '0.8rem', fontWeight: 500
              }}>
                {m.medicine_name || m.name}
              </span>
            ))}
          </div>
          {activeMeds.length < 2 && (
            <p style={{ marginTop: '8px', fontSize: '0.8rem', color: '#94a3b8' }}>
              ℹ️ Add 2 or more active medicines to check for interactions.
            </p>
          )}
        </div>
      )}

      {interactions && interactions.length > 0 ? (
        <div className={styles.interactionsList}>
          {interactions.map((interaction, index) => (
            <div key={index} className={`${styles.interactionCard} ${styles[interaction.severity]}`}>
              <div className={styles.interactionHeader}>
                <span className={`${styles.severityBadge} ${styles[interaction.severity]}`}>
                  {interaction.severity?.toUpperCase()}
                </span>
              </div>

              <div className={styles.interactionMedicines}>
                <div className={styles.medicinePill}>{interaction.medicine_a}</div>
                <span className={styles.interactionSymbol}>⚡</span>
                <div className={styles.medicinePill}>{interaction.medicine_b}</div>
              </div>

              <div className={styles.interactionBody}>
                <div className={styles.interactionSection}>
                  <strong>{t('medicines.description')}:</strong>
                  <p>{interaction.description}</p>
                </div>

                {interaction.possible_effects && interaction.possible_effects.length > 0 && (
                  <div className={styles.interactionSection}>
                    <strong>{t('medicines.possibleEffects')}:</strong>
                    <ul>
                      {interaction.possible_effects.map((effect, idx) => (
                        <li key={idx}>{effect}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <div className={styles.interactionSection}>
                  <strong>{t('medicines.action')}:</strong>
                  <p>{interaction.recommendation || t('medicines.discussWithDoctor')}</p>
                </div>
              </div>

              <div className={styles.interactionDisclaimer}>
                ⚠️ <strong>{t('common.important')}:</strong> {t('medicines.doNotStopMedicines')}
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className={styles.emptyState}>
          <div className={styles.emptyIcon}>✅</div>
          <h3>{activeMeds.length < 2 ? 'No interactions to check yet' : t('medicines.noInteractionsTitle')}</h3>
          <p>{activeMeds.length < 2
            ? 'You need at least 2 active medicines to check for interactions.'
            : t('medicines.noInteractionsDesc')}</p>
          <div className={styles.interactionsNote}>
            <strong>{t('common.note')}:</strong> {t('medicines.interactionsNote')}
          </div>
        </div>
      )}
    </div>
    );
  };

  // Render Adherence Tab
  const renderAdherenceTab = () => {
    const pct = adherence?.adherence_percentage;
    const hasTodayData = adherence && (adherence.doses_scheduled > 0);
    const dashRate = dashboard?.adherence_rate;

    return (
    <div className={styles.adherenceTab}>
      <div className={styles.adherenceHeader}>
        <h3>📊 Medicine Adherence</h3>
        <p className={styles.adherenceSubtitle}>Track your medicine-taking compliance</p>
      </div>

      {/* Today's stats */}
      <div className={styles.adherenceContent}>
        <div className={styles.adherenceStats}>
          <div className={styles.adherenceCard}>
            <div className={styles.adherenceIcon}>📅</div>
            <div className={styles.adherenceValue}>{adherence?.doses_scheduled ?? 0}</div>
            <div className={styles.adherenceLabel}>Scheduled Today</div>
          </div>
          <div className={styles.adherenceCard}>
            <div className={styles.adherenceIcon}>✅</div>
            <div className={styles.adherenceValue}>{adherence?.doses_taken ?? 0}</div>
            <div className={styles.adherenceLabel}>Taken Today</div>
          </div>
          <div className={styles.adherenceCard}>
            <div className={styles.adherenceIcon}>❌</div>
            <div className={styles.adherenceValue}>{adherence?.doses_missed ?? 0}</div>
            <div className={styles.adherenceLabel}>Missed Today</div>
          </div>
          <div className={`${styles.adherenceCard} ${styles.percentage}`}>
            <div className={styles.adherenceIcon}>📈</div>
            <div className={styles.adherenceValue}>
              {hasTodayData ? `${pct}%` : dashRate != null ? `${Math.round(dashRate)}%` : '—'}
            </div>
            <div className={styles.adherenceLabel}>
              {hasTodayData ? 'Today\'s Rate' : dashRate != null ? '7-day Rate' : 'No data yet'}
            </div>
          </div>
        </div>

        {/* Visual progress bar */}
        {(hasTodayData || dashRate != null) && (
          <div style={{ margin: '1rem 0' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px', fontSize: '0.85rem', color: '#6b7280' }}>
              <span>Adherence rate</span>
              <span style={{ fontWeight: 700, color: '#1f2937' }}>
                {hasTodayData ? pct : Math.round(dashRate)}%
              </span>
            </div>
            <div style={{ height: '12px', background: '#e5e7eb', borderRadius: '6px', overflow: 'hidden' }}>
              <div style={{
                height: '100%',
                width: `${hasTodayData ? pct : Math.round(dashRate)}%`,
                background: (hasTodayData ? pct : Math.round(dashRate)) >= 80 ? '#10b981'
                  : (hasTodayData ? pct : Math.round(dashRate)) >= 50 ? '#f59e0b' : '#ef4444',
                borderRadius: '6px',
                transition: 'width 0.5s ease'
              }} />
            </div>
          </div>
        )}

        {/* Interpretation */}
        {(hasTodayData || dashRate != null) ? (() => {
          const rate = hasTodayData ? pct : Math.round(dashRate);
          return (
            <div className={styles.adherenceInterpretation}>
              <h4>📖 What This Means</h4>
              {rate >= 80 ? (
                <div className={styles.interpretationGood}>
                  <p>✅ <strong>Excellent adherence!</strong> You're taking your medicines consistently. Keep it up!</p>
                </div>
              ) : rate >= 50 ? (
                <div className={styles.interpretationModerate}>
                  <p>⚠️ <strong>Moderate adherence.</strong> Try to be more consistent in taking your medicines as prescribed.</p>
                </div>
              ) : (
                <div className={styles.interpretationPoor}>
                  <p>❌ <strong>Low adherence.</strong> Please discuss with your doctor about improving your medicine routine.</p>
                </div>
              )}
            </div>
          );
        })() : (
          <div className={styles.emptyState} style={{ padding: '1rem' }}>
            <p>No adherence data yet.</p>
            <p className={styles.subtext}>
              Add medicines with reminders and mark doses as taken to start tracking adherence.
            </p>
          </div>
        )}

        <div className={styles.adherenceNote}>
          <strong>Note:</strong> Today's stats come from your recorded reminder actions. The 7-day rate is calculated from your full reminder history.
        </div>
      </div>
    </div>
    );
  };

  // Render Add Medicine Form (Modal)
  const renderAddForm = () => {
    if (!showAddForm) return null;

    return (
      <div className={styles.modal}>
        <div className={styles.modalContent}>
          <div className={styles.modalHeader}>
            <h3>+ Add New Medicine</h3>
            <button
              className={styles.closeBtn}
              onClick={() => {
                setShowAddForm(false);
                resetForm();
              }}
            >
              ×
            </button>
          </div>

          <form onSubmit={handleSubmit} className={styles.medicineForm}>
            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label>Medicine Name *</label>
                <input
                  type="text"
                  name="name"
                  value={formData.name}
                  onChange={handleInputChange}
                  placeholder="e.g., Paracetamol"
                  required
                />
              </div>

              <div className={styles.formGroup}>
                <label>Active Ingredient</label>
                <input
                  type="text"
                  name="active_ingredient"
                  value={formData.active_ingredient}
                  onChange={handleInputChange}
                  placeholder="e.g., Acetaminophen"
                />
              </div>
            </div>

            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label>Dosage *</label>
                <input
                  type="text"
                  name="dosage"
                  value={formData.dosage}
                  onChange={handleInputChange}
                  placeholder="e.g., 500mg, 1 tablet"
                  required
                />
              </div>

              <div className={styles.formGroup}>
                <label>Frequency *</label>
                <select
                  name="frequency"
                  value={formData.frequency}
                  onChange={handleInputChange}
                  required
                >
                  <option value="">Select frequency</option>
                  <option value="Once daily">Once daily</option>
                  <option value="Twice daily">Twice daily</option>
                  <option value="Three times daily">Three times daily</option>
                  <option value="Four times daily">Four times daily</option>
                  <option value="Every 4 hours">Every 4 hours</option>
                  <option value="Every 6 hours">Every 6 hours</option>
                  <option value="Every 8 hours">Every 8 hours</option>
                  <option value="Every 12 hours">Every 12 hours</option>
                  <option value="As needed">As needed</option>
                  <option value="Weekly">Weekly</option>
                </select>
              </div>
            </div>

            <div className={styles.formGroup}>
              <label>Timing *</label>
              {formData.timing.map((time, index) => {
                // Parse time for display
                let displayHour = '12', displayMinute = '00', displayPeriod = 'AM';
                if (time) {
                  const [hours, minutes] = time.split(':');
                  const hour24 = parseInt(hours);
                  displayHour = (hour24 % 12 || 12).toString();
                  displayMinute = minutes || '00';
                  displayPeriod = hour24 >= 12 ? 'PM' : 'AM';
                }
                
                return (
                  <div key={index} className={styles.timingRow}>
                    <div className={styles.timePickerGroup}>
                      <select
                        className={styles.timeSelect}
                        value={displayHour}
                        onChange={(e) => handleTimePickerChange(index, 'hour', e.target.value)}
                        required
                      >
                        {[...Array(12)].map((_, i) => {
                          const hour = i + 1;
                          return <option key={hour} value={hour}>{hour}</option>;
                        })}
                      </select>
                      <span className={styles.timeSeparator}>:</span>
                      <select
                        className={styles.timeSelect}
                        value={displayMinute}
                        onChange={(e) => handleTimePickerChange(index, 'minute', e.target.value)}
                        required
                      >
                        {[...Array(60)].map((_, i) => {
                          const minute = i.toString().padStart(2, '0');
                          return <option key={minute} value={minute}>{minute}</option>;
                        })}
                      </select>
                      <select
                        className={styles.periodSelect}
                        value={displayPeriod}
                        onChange={(e) => handleTimePickerChange(index, 'period', e.target.value)}
                        required
                      >
                        <option value="AM">AM</option>
                        <option value="PM">PM</option>
                      </select>
                    </div>
                    {formData.timing.length > 1 && (
                      <button
                        type="button"
                        className={styles.removeBtn}
                        onClick={() => removeTimingSlot(index)}
                      >
                        Remove
                      </button>
                    )}
                  </div>
                );
              })}
              <button
                type="button"
                className={styles.addTimingBtn}
                onClick={addTimingSlot}
              >
                + Add Time
              </button>
            </div>

            <div className={styles.formGroup}>
              <label>Food Relation</label>
              <select
                name="food_relation"
                value={formData.food_relation}
                onChange={handleInputChange}
              >
                <option value="no_preference">No preference</option>
                <option value="before">Before food</option>
                <option value="after">After food</option>
                <option value="with">With food</option>
              </select>
            </div>

            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label>Start Date *</label>
                <input
                  type="date"
                  name="start_date"
                  value={formData.start_date}
                  onChange={handleInputChange}
                  required
                />
              </div>

              <div className={styles.formGroup}>
                <label>End Date</label>
                <input
                  type="date"
                  name="end_date"
                  value={formData.end_date}
                  onChange={handleInputChange}
                  disabled={formData.is_continuous}
                />
              </div>
            </div>

            <div className={styles.formGroup}>
              <label className={styles.checkboxLabel}>
                <input
                  type="checkbox"
                  name="is_continuous"
                  checked={formData.is_continuous}
                  onChange={handleInputChange}
                />
                <span>Continuous medication (no end date)</span>
              </label>
            </div>

            <div className={styles.formGroup}>
              <label>Prescribing Doctor</label>
              <input
                type="text"
                name="prescribing_doctor"
                value={formData.prescribing_doctor}
                onChange={handleInputChange}
                placeholder="Dr. Name"
              />
            </div>

            <div className={styles.formGroup}>
              <label>Purpose</label>
              <input
                type="text"
                name="purpose"
                value={formData.purpose}
                onChange={handleInputChange}
                placeholder="e.g., Blood pressure, Pain relief"
              />
            </div>

            <div className={styles.formGroup}>
              <label>Instructions</label>
              <textarea
                name="notes"
                value={formData.notes}
                onChange={handleInputChange}
                rows="3"
                placeholder="Any special instructions..."
              />
            </div>

            <div className={styles.formGroup}>
              <label className={styles.checkboxLabel}>
                <input
                  type="checkbox"
                  name="reminders_enabled"
                  checked={formData.reminders_enabled}
                  onChange={handleInputChange}
                />
                <span>Enable reminders</span>
              </label>
            </div>

            <div className={styles.formActions}>
              <button type="submit" className={styles.primaryBtn}>
                Check Interactions & Add
              </button>
              <button
                type="button"
                className={styles.secondaryBtn}
                onClick={() => {
                  setShowAddForm(false);
                  resetForm();
                }}
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      </div>
    );
  };

  // Render Interaction Check Modal
  const renderInteractionCheck = () => {
    if (!showInteractionCheck || !interactionResult) return null;

    return (
      <div className={styles.modal}>
        <div className={styles.modalContent}>
          <h3>Interaction Check Results</h3>

          {interactionResult.has_interactions ? (
            <div className={styles.interactionResults}>
              <div className={styles.warningBanner}>
                <span className={styles.warningIcon}>⚠️</span>
                <strong>Potential Interactions Found</strong>
              </div>

              {interactionResult.interactions.map((interaction, index) => (
                <div key={index} className={`${styles.interactionCard} ${styles[interaction.severity]}`}>
                  <div className={styles.interactionHeader}>
                    <span className={styles.severityBadge}>
                      {interaction.severity.toUpperCase()}
                    </span>
                    <span className={styles.interactionMedicines}>
                      {interaction.medicine_a} ⚡ {interaction.medicine_b}
                    </span>
                  </div>

                  <div className={styles.interactionBody}>
                    <p><strong>Description:</strong> {interaction.description}</p>
                    <p><strong>Possible Effects:</strong></p>
                    <ul>
                      {interaction.possible_effects.map((effect, idx) => (
                        <li key={idx}>{effect}</li>
                      ))}
                    </ul>
                    <p><strong>Recommendation:</strong> {interaction.recommendation}</p>
                  </div>
                </div>
              ))}

              <div className={styles.disclaimer}>
                {interactionResult.disclaimer}
              </div>

              <div className={styles.modalActions}>
                <button
                  className={styles.primaryBtn}
                  onClick={confirmAddMedicine}
                >
                  I Understand - Add Medicine
                </button>
                <button
                  className={styles.secondaryBtn}
                  onClick={() => {
                    setShowInteractionCheck(false);
                    setInteractionResult(null);
                  }}
                >
                  Cancel
                </button>
              </div>
            </div>
          ) : (
            <div className={styles.noInteractions}>
              <div className={styles.successBanner}>
                <span className={styles.successIcon}>✅</span>
                <strong>No Known Interactions</strong>
              </div>
              <p>No interactions were found between this medicine and your current medications.</p>
              <div className={styles.disclaimer}>
                {interactionResult.disclaimer}
              </div>
              <div className={styles.modalActions}>
                <button
                  className={styles.primaryBtn}
                  onClick={confirmAddMedicine}
                >
                  Add Medicine
                </button>
                <button
                  className={styles.secondaryBtn}
                  onClick={() => {
                    setShowInteractionCheck(false);
                    setInteractionResult(null);
                  }}
                >
                  Cancel
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    );
  };

  // Render Medicine Details Modal
  const renderMedicineDetails = () => {
    if (!selectedMedicine) return null;

    return (
      <div className={styles.modal}>
        <div className={styles.modalContent}>
          <div className={styles.modalHeader}>
            <h3>{selectedMedicine.name}</h3>
            <button
              className={styles.closeBtn}
              onClick={() => setSelectedMedicine(null)}
            >
              ×
            </button>
          </div>

          <div className={styles.detailsContent}>
            <div className={styles.detailSection}>
              <h4>Basic Information</h4>
              <div className={styles.detailGrid}>
                {selectedMedicine.active_ingredient && (
                  <div className={styles.detailItem}>
                    <span className={styles.label}>Active Ingredient:</span>
                    <span>{selectedMedicine.active_ingredient}</span>
                  </div>
                )}
                <div className={styles.detailItem}>
                  <span className={styles.label}>Dosage:</span>
                  <span>{selectedMedicine.dosage}</span>
                </div>
                <div className={styles.detailItem}>
                  <span className={styles.label}>Frequency:</span>
                  <span>{selectedMedicine.frequency}</span>
                </div>
                {selectedMedicine.timing && selectedMedicine.timing.length > 0 && (
                  <div className={styles.detailItem}>
                    <span className={styles.label}>Timing:</span>
                    <span>{selectedMedicine.timing.map(formatTime).join(', ')}</span>
                  </div>
                )}
                <div className={styles.detailItem}>
                  <span className={styles.label}>Status:</span>
                  <span className={`${styles.statusBadge} ${styles[selectedMedicine.status]}`}>
                    {selectedMedicine.status}
                  </span>
                </div>
              </div>
            </div>

            <div className={styles.detailSection}>
              <h4>Schedule</h4>
              <div className={styles.detailGrid}>
                <div className={styles.detailItem}>
                  <span className={styles.label}>Start Date:</span>
                  <span>{formatDate(selectedMedicine.start_date)}</span>
                </div>
                {selectedMedicine.end_date && (
                  <div className={styles.detailItem}>
                    <span className={styles.label}>End Date:</span>
                    <span>{formatDate(selectedMedicine.end_date)}</span>
                  </div>
                )}
                <div className={styles.detailItem}>
                  <span className={styles.label}>Food Relation:</span>
                  <span className={styles.capitalize}>
                    {selectedMedicine.food_relation?.replace('_', ' ')}
                  </span>
                </div>
              </div>
            </div>

            {(selectedMedicine.prescribing_doctor || selectedMedicine.purpose) && (
              <div className={styles.detailSection}>
                <h4>Medical Information</h4>
                <div className={styles.detailGrid}>
                  {selectedMedicine.prescribing_doctor && (
                    <div className={styles.detailItem}>
                      <span className={styles.label}>Prescribing Doctor:</span>
                      <span>{selectedMedicine.prescribing_doctor}</span>
                    </div>
                  )}
                  {selectedMedicine.purpose && (
                    <div className={styles.detailItem}>
                      <span className={styles.label}>Purpose:</span>
                      <span>{selectedMedicine.purpose}</span>
                    </div>
                  )}
                </div>
              </div>
            )}

            {selectedMedicine.notes && (
              <div className={styles.detailSection}>
                <h4>Instructions</h4>
                <p>{selectedMedicine.notes}</p>
              </div>
            )}
          </div>
        </div>
      </div>
    );
  };

  if (loading) {
    return (
      <div className={styles.medicinesPage}>
        <div className={styles.loading}>Loading medicines...</div>
      </div>
    );
  }

  return (
    <div className={styles.medicinesPage}>
      <div className={styles.pageHeader}>
        <div>
          <h1>💊 My Medicines</h1>
          <p className={styles.pageSubtitle}>Manage your medicines, reminders, and adherence</p>
        </div>
        <button
          className={styles.addBtn}
          onClick={() => setShowAddForm(true)}
        >
          + Add Medicine
        </button>
      </div>

      {error && (
        <div className={styles.errorBanner}>
          <span>⚠️</span>
          <span>{error}</span>
          <button onClick={() => setError(null)}>×</button>
        </div>
      )}

      {success && (
        <div className={styles.successBanner}>
          <span>✓</span>
          <span>{success}</span>
          <button onClick={() => setSuccess(null)}>×</button>
        </div>
      )}

      <div className={styles.tabs}>
        <button
          className={`${styles.tab} ${activeTab === 'medicines' ? styles.active : ''}`}
          onClick={() => handleTabChange('medicines')}
        >
          💊 Medicines
        </button>
        <button
          className={`${styles.tab} ${activeTab === 'reminders' ? styles.active : ''}`}
          onClick={() => handleTabChange('reminders')}
        >
          ⏰ Reminders
        </button>
        <button
          className={`${styles.tab} ${activeTab === 'interactions' ? styles.active : ''}`}
          onClick={() => handleTabChange('interactions')}
        >
          ⚠️ Interactions
        </button>
        <button
          className={`${styles.tab} ${activeTab === 'adherence' ? styles.active : ''}`}
          onClick={() => handleTabChange('adherence')}
        >
          📊 Adherence
        </button>
      </div>

      <div className={styles.tabContent}>
        {activeTab === 'medicines' && renderMedicinesTab()}
        {activeTab === 'reminders' && renderRemindersTab()}
        {activeTab === 'interactions' && renderInteractionsTab()}
        {activeTab === 'adherence' && renderAdherenceTab()}
      </div>

      {renderAddForm()}
      {renderInteractionCheck()}
      {renderMedicineDetails()}
    </div>
  );
};

export default Medicines;
