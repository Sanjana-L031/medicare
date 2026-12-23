import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../context/LanguageContext';
import { healthProfileAPI } from '../../services/api';
import styles from './Profile.module.css';

const Profile = () => {
  const { user } = useAuth();
  const { t } = useLanguage();
  const [activeTab, setActiveTab] = useState('view');
  const [healthProfile, setHealthProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [formData, setFormData] = useState({
    // Basic Health Information (stable)
    age: '',
    height: '',
    weight: '',
    blood_group: '',
    
    // Lifestyle (relatively stable)
    smoking_status: '',
    alcohol_consumption: '',
    physical_activity: '',
    sleep_hours: '',
    dietary_preferences: '',
    
    // Emergency Contact
    emergency_contact: {
      name: '',
      relationship: '',
      phone: '',
      email: '',
    },
  });

  useEffect(() => {
    fetchHealthProfile();
  }, []);

  const fetchHealthProfile = async () => {
    try {
      const response = await healthProfileAPI.get();
      setHealthProfile(response.data);
      populateFormData(response.data);
      setLoading(false);
    } catch (error) {
      if (error.response?.status === 404) {
        setHealthProfile(null);
        setActiveTab('edit');
      } else {
        setError('Failed to load health profile');
      }
      setLoading(false);
    }
  };

  const populateFormData = (profile) => {
    setFormData({
      age: profile.age || '',
      height: profile.height || '',
      weight: profile.weight || '',
      blood_group: profile.blood_group || '',
      smoking_status: profile.smoking_status || '',
      alcohol_consumption: profile.alcohol_consumption || '',
      physical_activity: profile.physical_activity || '',
      sleep_hours: profile.sleep_hours || '',
      dietary_preferences: profile.dietary_preferences || '',
      emergency_contact: profile.emergency_contact || {
        name: '',
        relationship: '',
        phone: '',
        email: '',
      },
    });
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    if (name.startsWith('emergency_')) {
      const field = name.replace('emergency_', '');
      setFormData({
        ...formData,
        emergency_contact: {
          ...formData.emergency_contact,
          [field]: value,
        },
      });
    } else {
      setFormData({ ...formData, [name]: value });
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setLoading(true);

    try {
      // Clean up empty values
      const submitData = { ...formData };
      if (submitData.age) submitData.age = parseInt(submitData.age);
      if (submitData.height) submitData.height = parseFloat(submitData.height);
      if (submitData.weight) submitData.weight = parseFloat(submitData.weight);
      if (submitData.sleep_hours) submitData.sleep_hours = parseFloat(submitData.sleep_hours);
      
      // Remove empty emergency contact
      if (!submitData.emergency_contact.name && !submitData.emergency_contact.phone) {
        delete submitData.emergency_contact;
      }

      // Preserve existing medical history data
      if (healthProfile) {
        submitData.existing_conditions = healthProfile.existing_conditions || [];
        submitData.allergies = healthProfile.allergies || [];
        submitData.previous_surgeries = healthProfile.previous_surgeries || [];
        submitData.chronic_conditions = healthProfile.chronic_conditions || [];
        submitData.family_medical_history = healthProfile.family_medical_history || [];
        submitData.current_medicines = healthProfile.current_medicines || [];
        submitData.medical_notes = healthProfile.medical_notes || '';
      }

      if (healthProfile) {
        await healthProfileAPI.update(submitData);
        setSuccess('Profile updated successfully!');
      } else {
        await healthProfileAPI.create(submitData);
        setSuccess('Profile created successfully!');
      }
      
      await fetchHealthProfile();
      setActiveTab('view');
    } catch (error) {
      const errorMsg = error.response?.data?.detail || 'Failed to save profile';
      setError(Array.isArray(errorMsg) ? errorMsg.map(e => e.msg).join(', ') : errorMsg);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async () => {
    if (!window.confirm('Are you sure you want to delete your health profile? This will remove all your health data.')) {
      return;
    }

    try {
      await healthProfileAPI.delete();
      setSuccess('Health profile deleted successfully');
      setHealthProfile(null);
      setActiveTab('edit');
    } catch (error) {
      setError('Failed to delete health profile');
    }
  };

  if (loading && activeTab === 'view') {
    return <div className={styles.profile}><p>Loading profile...</p></div>;
  }

  return (
    <div className={styles.profile}>
      <div className={styles.header}>
        <h1>👤 {t('profile.title')}</h1>
        <p className={styles.subtitle}>{t('profile.subtitle')}</p>
        <div className={styles.tabs}>
          <button
            className={`${styles.tab} ${activeTab === 'view' ? styles.active : ''}`}
            onClick={() => setActiveTab('view')}
            disabled={!healthProfile}
          >
            {t('profile.viewProfile')}
          </button>
          <button
            className={`${styles.tab} ${activeTab === 'edit' ? styles.active : ''}`}
            onClick={() => setActiveTab('edit')}
          >
            {healthProfile ? t('profile.editProfile') : t('profile.createProfile') || 'Create Profile'}
          </button>
        </div>
      </div>

      {error && <div className={styles.error}>{error}</div>}
      {success && <div className={styles.success}>{success}</div>}

      {activeTab === 'view' && healthProfile && (
        <div className={styles.viewContent}>
          {/* Personal Information */}
          <div className={styles.section}>
            <h2>📋 {t('profile.personalInfo')}</h2>
            <div className={styles.infoGrid}>
              <div className={styles.infoItem}>
                <span className={styles.infoLabel}>{t('profile.name')}:</span>
                <span className={styles.infoValue}>{user?.name || 'N/A'}</span>
              </div>
              <div className={styles.infoItem}>
                <span className={styles.infoLabel}>{t('profile.email')}:</span>
                <span className={styles.infoValue}>{user?.email || 'N/A'}</span>
              </div>
              {user?.date_of_birth && (
                <div className={styles.infoItem}>
                  <span className={styles.infoLabel}>{t('profile.dateOfBirth')}:</span>
                  <span className={styles.infoValue}>{new Date(user.date_of_birth).toLocaleDateString()}</span>
                </div>
              )}
              {user?.gender && (
                <div className={styles.infoItem}>
                  <span className={styles.infoLabel}>{t('profile.gender')}:</span>
                  <span className={styles.infoValue}>{user.gender}</span>
                </div>
              )}
            </div>
          </div>

          {/* Basic Health Information */}
          <div className={styles.section}>
            <h2>🏥 {t('profile.healthInfo')}</h2>
            <div className={styles.healthCards}>
              {healthProfile.age && (
                <div className={styles.healthCard}>
                  <div className={styles.cardIcon}>🎂</div>
                  <div className={styles.cardContent}>
                    <div className={styles.cardLabel}>Age</div>
                    <div className={styles.cardValue}>{healthProfile.age} years</div>
                  </div>
                </div>
              )}
              {healthProfile.height && (
                <div className={styles.healthCard}>
                  <div className={styles.cardIcon}>📏</div>
                  <div className={styles.cardContent}>
                    <div className={styles.cardLabel}>Height</div>
                    <div className={styles.cardValue}>{healthProfile.height} cm</div>
                  </div>
                </div>
              )}
              {healthProfile.weight && (
                <div className={styles.healthCard}>
                  <div className={styles.cardIcon}>⚖️</div>
                  <div className={styles.cardContent}>
                    <div className={styles.cardLabel}>Weight</div>
                    <div className={styles.cardValue}>{healthProfile.weight} kg</div>
                  </div>
                </div>
              )}
              {healthProfile.bmi && (
                <div className={styles.healthCard}>
                  <div className={styles.cardIcon}>📈</div>
                  <div className={styles.cardContent}>
                    <div className={styles.cardLabel}>BMI</div>
                    <div className={styles.cardValue}>{healthProfile.bmi}</div>
                  </div>
                </div>
              )}
              {healthProfile.blood_group && (
                <div className={styles.healthCard}>
                  <div className={styles.cardIcon}>🩸</div>
                  <div className={styles.cardContent}>
                    <div className={styles.cardLabel}>Blood Group</div>
                    <div className={styles.cardValue}>{healthProfile.blood_group}</div>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Lifestyle */}
          <div className={styles.section}>
            <h2>🌱 {t('profile.lifestyleInfo')}</h2>
            <div className={styles.infoGrid}>
              {healthProfile.smoking_status && (
                <div className={styles.infoItem}>
                  <span className={styles.infoLabel}>Smoking:</span>
                  <span className={styles.infoValue}>{healthProfile.smoking_status}</span>
                </div>
              )}
              {healthProfile.alcohol_consumption && (
                <div className={styles.infoItem}>
                  <span className={styles.infoLabel}>Alcohol:</span>
                  <span className={styles.infoValue}>{healthProfile.alcohol_consumption}</span>
                </div>
              )}
              {healthProfile.physical_activity && (
                <div className={styles.infoItem}>
                  <span className={styles.infoLabel}>Physical Activity:</span>
                  <span className={styles.infoValue}>{healthProfile.physical_activity}</span>
                </div>
              )}
              {healthProfile.sleep_hours && (
                <div className={styles.infoItem}>
                  <span className={styles.infoLabel}>Sleep Hours:</span>
                  <span className={styles.infoValue}>{healthProfile.sleep_hours} hours/day</span>
                </div>
              )}
              {healthProfile.dietary_preferences && (
                <div className={styles.infoItem}>
                  <span className={styles.infoLabel}>Diet:</span>
                  <span className={styles.infoValue}>{healthProfile.dietary_preferences}</span>
                </div>
              )}
            </div>
          </div>

          {/* Preferences */}
          <div className={styles.section}>
            <h2>⚙️ Preferences</h2>
            <div className={styles.infoGrid}>
              {user?.preferred_language && (
                <div className={styles.infoItem}>
                  <span className={styles.infoLabel}>Preferred Language:</span>
                  <span className={styles.infoValue}>{user.preferred_language.toUpperCase()}</span>
                </div>
              )}
            </div>
          </div>

          {/* Emergency Contact */}
          {healthProfile.emergency_contact && healthProfile.emergency_contact.name && (
            <div className={styles.section}>
              <h2>🚨 Emergency Contact</h2>
              <div className={styles.emergencyCard}>
                <div className={styles.emergencyHeader}>
                  <div className={styles.emergencyIcon}>📞</div>
                  <div>
                    <div className={styles.emergencyName}>{healthProfile.emergency_contact.name}</div>
                    <div className={styles.emergencyRelation}>{healthProfile.emergency_contact.relationship}</div>
                  </div>
                </div>
                <div className={styles.emergencyDetails}>
                  <div className={styles.emergencyItem}>
                    <span className={styles.emergencyLabel}>Phone:</span>
                    <span className={styles.emergencyValue}>{healthProfile.emergency_contact.phone}</span>
                  </div>
                  {healthProfile.emergency_contact.email && (
                    <div className={styles.emergencyItem}>
                      <span className={styles.emergencyLabel}>Email:</span>
                      <span className={styles.emergencyValue}>{healthProfile.emergency_contact.email}</span>
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}

          <div className={styles.medicalHistoryNote}>
            <p>📋 For medical history, conditions, allergies, and surgeries, please visit <strong>Health Records</strong> section.</p>
          </div>

          <div className={styles.actions}>
            <button onClick={() => setActiveTab('edit')} className={styles.editBtn}>
              {t('profile.editProfile')}
            </button>
            <button onClick={handleDelete} className={styles.deleteBtn}>
              Delete Profile
            </button>
          </div>
        </div>
      )}

      {activeTab === 'edit' && (
        <form onSubmit={handleSubmit} className={styles.editForm}>
          {/* Basic Health Information */}
          <div className={styles.section}>
            <h2>🏥 {t('profile.healthInfo')}</h2>
            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label htmlFor="age">Age (years)</label>
                <input
                  type="number"
                  id="age"
                  name="age"
                  value={formData.age}
                  onChange={handleChange}
                  placeholder="25"
                  min="0"
                  max="150"
                />
              </div>
              <div className={styles.formGroup}>
                <label htmlFor="height">Height (cm)</label>
                <input
                  type="number"
                  id="height"
                  name="height"
                  value={formData.height}
                  onChange={handleChange}
                  placeholder="170"
                  step="0.1"
                  min="0"
                  max="300"
                />
              </div>
              <div className={styles.formGroup}>
                <label htmlFor="weight">Weight (kg)</label>
                <input
                  type="number"
                  id="weight"
                  name="weight"
                  value={formData.weight}
                  onChange={handleChange}
                  placeholder="70"
                  step="0.1"
                  min="0"
                  max="500"
                />
              </div>
              <div className={styles.formGroup}>
                <label htmlFor="blood_group">Blood Group</label>
                <select
                  id="blood_group"
                  name="blood_group"
                  value={formData.blood_group}
                  onChange={handleChange}
                >
                  <option value="">Select</option>
                  <option value="A+">A+</option>
                  <option value="A-">A-</option>
                  <option value="B+">B+</option>
                  <option value="B-">B-</option>
                  <option value="AB+">AB+</option>
                  <option value="AB-">AB-</option>
                  <option value="O+">O+</option>
                  <option value="O-">O-</option>
                </select>
              </div>
            </div>
          </div>

          {/* Lifestyle */}
          <div className={styles.section}>
            <h2>🌱 {t('profile.lifestyleInfo')}</h2>
            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label htmlFor="smoking_status">Smoking Status</label>
                <select
                  id="smoking_status"
                  name="smoking_status"
                  value={formData.smoking_status}
                  onChange={handleChange}
                >
                  <option value="">Select</option>
                  <option value="never">Never</option>
                  <option value="former">Former</option>
                  <option value="current">Current</option>
                </select>
              </div>
              <div className={styles.formGroup}>
                <label htmlFor="alcohol_consumption">Alcohol Consumption</label>
                <select
                  id="alcohol_consumption"
                  name="alcohol_consumption"
                  value={formData.alcohol_consumption}
                  onChange={handleChange}
                >
                  <option value="">Select</option>
                  <option value="none">None</option>
                  <option value="occasional">Occasional</option>
                  <option value="regular">Regular</option>
                </select>
              </div>
              <div className={styles.formGroup}>
                <label htmlFor="physical_activity">Physical Activity</label>
                <select
                  id="physical_activity"
                  name="physical_activity"
                  value={formData.physical_activity}
                  onChange={handleChange}
                >
                  <option value="">Select</option>
                  <option value="sedentary">Sedentary</option>
                  <option value="moderate">Moderate</option>
                  <option value="active">Active</option>
                  <option value="very active">Very Active</option>
                </select>
              </div>
            </div>
            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label htmlFor="sleep_hours">Sleep Hours (per day)</label>
                <input
                  type="number"
                  id="sleep_hours"
                  name="sleep_hours"
                  value={formData.sleep_hours}
                  onChange={handleChange}
                  placeholder="7"
                  step="0.5"
                  min="0"
                  max="24"
                />
              </div>
              <div className={styles.formGroup}>
                <label htmlFor="dietary_preferences">Dietary Preferences</label>
                <input
                  type="text"
                  id="dietary_preferences"
                  name="dietary_preferences"
                  value={formData.dietary_preferences}
                  onChange={handleChange}
                  placeholder="Vegetarian, Vegan, etc."
                />
              </div>
            </div>
          </div>

          {/* Emergency Contact */}
          <div className={styles.section}>
            <h2>🚨 Emergency Contact</h2>
            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label htmlFor="emergency_name">Name</label>
                <input
                  type="text"
                  id="emergency_name"
                  name="emergency_name"
                  value={formData.emergency_contact.name}
                  onChange={handleChange}
                  placeholder="Contact name"
                />
              </div>
              <div className={styles.formGroup}>
                <label htmlFor="emergency_relationship">Relationship</label>
                <input
                  type="text"
                  id="emergency_relationship"
                  name="emergency_relationship"
                  value={formData.emergency_contact.relationship}
                  onChange={handleChange}
                  placeholder="Spouse, Parent, etc."
                />
              </div>
            </div>
            <div className={styles.formRow}>
              <div className={styles.formGroup}>
                <label htmlFor="emergency_phone">Phone</label>
                <input
                  type="tel"
                  id="emergency_phone"
                  name="emergency_phone"
                  value={formData.emergency_contact.phone}
                  onChange={handleChange}
                  placeholder="+91 9876543210"
                  required={formData.emergency_contact.name ? true : false}
                />
              </div>
              <div className={styles.formGroup}>
                <label htmlFor="emergency_email">Email (optional)</label>
                <input
                  type="email"
                  id="emergency_email"
                  name="emergency_email"
                  value={formData.emergency_contact.email}
                  onChange={handleChange}
                  placeholder="email@example.com"
                />
              </div>
            </div>
          </div>

          <div className={styles.medicalHistoryNote}>
            <p>📋 To update medical history, conditions, allergies, and surgeries, please visit the <strong>Health Records</strong> section.</p>
          </div>

          <div className={styles.actions}>
            <button type="submit" className={styles.submitBtn} disabled={loading}>
              {loading ? 'Saving...' : healthProfile ? 'Update Profile' : 'Create Profile'}
            </button>
            {healthProfile && (
              <button type="button" onClick={() => setActiveTab('view')} className={styles.cancelBtn}>
                Cancel
              </button>
            )}
          </div>
        </form>
      )}
    </div>
  );
};

export default Profile;
