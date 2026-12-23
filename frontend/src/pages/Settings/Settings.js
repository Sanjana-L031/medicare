import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../context/LanguageContext';
import { userAPI } from '../../services/api';
import styles from './Settings.module.css';

const Settings = () => {
  const { user, refreshUser } = useAuth();
  const { t } = useLanguage();
  const [preferences, setPreferences] = useState({
    preferred_language: 'en'
  });
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    loadPreferences();
  }, []);

  const loadPreferences = async () => {
    try {
      setLoading(true);
      const response = await userAPI.getPreferences();
      setPreferences({
        preferred_language: response.data.preferred_language || 'en'
      });
    } catch (err) {
      console.error('Error loading preferences:', err);
      setError('Failed to load preferences');
    } finally {
      setLoading(false);
    }
  };

  const handleLanguageChange = async (e) => {
    const newLanguage = e.target.value;
    
    try {
      setSaving(true);
      setError('');
      setSuccess('');

      await userAPI.updatePreferences({
        preferred_language: newLanguage
      });

      setPreferences(prev => ({
        ...prev,
        preferred_language: newLanguage
      }));

      // Refresh user data to update context
      await refreshUser();

      setSuccess('Language preference updated successfully!');
      setTimeout(() => setSuccess(''), 3000);
    } catch (err) {
      console.error('Error updating language:', err);
      setError(err.response?.data?.detail || 'Failed to update language preference');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className={styles.settings}>
        <div className={styles.loading}>
          <div className={styles.spinner}></div>
          <p>{t('common.loading')}</p>
        </div>
      </div>
    );
  }

  return (
    <div className={styles.settings}>
      <h1>{t('settings.title')}</h1>
      
      {error && (
        <div className={styles.alert} style={{ backgroundColor: '#fee', color: '#c33', borderLeft: '4px solid #dc3545' }}>
          ❌ {error}
        </div>
      )}

      {success && (
        <div className={styles.alert} style={{ backgroundColor: '#efe', color: '#3a3', borderLeft: '4px solid #28a745' }}>
          ✅ {success}
        </div>
      )}

      <div className={styles.content}>
        {/* User Information */}
        <div className={styles.section}>
          <h2>👤 {t('settings.accountSettings')}</h2>
          <div className={styles.infoGrid}>
            <div className={styles.infoItem}>
              <label>{t('common.name')}</label>
              <p>{user?.name || 'N/A'}</p>
            </div>
            <div className={styles.infoItem}>
              <label>{t('common.email')}</label>
              <p>{user?.email || 'N/A'}</p>
            </div>
            {user?.phone && (
              <div className={styles.infoItem}>
                <label>{t('common.phone')}</label>
                <p>{user.phone}</p>
              </div>
            )}
          </div>
        </div>

        {/* Language Preferences */}
        <div className={styles.section}>
          <h2>🌐 {t('settings.language')}</h2>
          <div className={styles.settingItem}>
            <label htmlFor="language">{t('settings.currentLanguage')}</label>
            <select 
              id="language"
              className={styles.select} 
              value={preferences.preferred_language}
              onChange={handleLanguageChange}
              disabled={saving}
            >
              <option value="en">English</option>
              <option value="hi">हिन्दी (Hindi)</option>
              <option value="kn">ಕನ್ನಡ (Kannada)</option>
              <option value="te">తెలుగు (Telugu)</option>
              <option value="ta">தமிழ் (Tamil)</option>
              <option value="ml">മലയാളം (Malayalam)</option>
              <option value="mr">मराठी (Marathi)</option>
              <option value="bn">বাংলা (Bengali)</option>
              <option value="gu">ગુજરાતી (Gujarati)</option>
              <option value="pa">ਪੰਜਾਬੀ (Punjabi)</option>
              <option value="or">ଓଡ଼ିଆ (Odia)</option>
              <option value="ur">اردو (Urdu)</option>
            </select>
            <p className={styles.helpText}>
              {t('settings.changeLanguageNote')}
            </p>
          </div>
        </div>

        {/* Notifications */}
        <div className={styles.section}>
          <h2>🔔 {t('settings.tabs.notifications')}</h2>
          <div className={styles.settingItem}>
            <p className={styles.note}>
              {t('settings.notificationSettingsInfo')}
            </p>
            <ul className={styles.infoList}>
              <li>📱 <strong>{t('settings.medicineReminders')}:</strong> {t('settings.configureInMedicines')}</li>
              <li>🔔 <strong>{t('settings.pushNotifications')}:</strong> {t('settings.enableInBrowser')}</li>
              <li>📧 <strong>{t('settings.emailNotifications')}:</strong> {t('settings.comingSoon')}</li>
            </ul>
          </div>
        </div>

        {/* Privacy & Security */}
        <div className={styles.section}>
          <h2>🔒 {t('settings.privacySecurity')}</h2>
          <div className={styles.settingItem}>
            <p className={styles.note}>
              {t('settings.yourHealthDataStored')}
            </p>
            <ul className={styles.infoList}>
              <li>🔐 <strong>{t('settings.passwordLabel')}:</strong> {t('settings.securelyEncrypted')}</li>
              <li>🤖 <strong>{t('settings.aiProcessing')}:</strong> {t('settings.usesLocalOllama')}</li>
              <li>🗄️ <strong>{t('settings.dataStorage')}:</strong> {t('settings.mongoDbWithAccess')}</li>
              <li>🌐 <strong>{t('settings.translation')}:</strong> {t('settings.googleTranslateApi')}</li>
            </ul>
          </div>
        </div>

        {/* AI Assistant Settings */}
        <div className={styles.section}>
          <h2>🤖 {t('settings.aiAssistant')}</h2>
          <div className={styles.settingItem}>
            <ul className={styles.infoList}>
              <li>🏠 <strong>{t('settings.localProcessing')}:</strong> {t('settings.allAiRunsOnMachine')}</li>
              <li>🔒 <strong>{t('settings.privacy')}:</strong> {t('settings.healthQuestionsStayLocal')}</li>
              <li>🌍 <strong>{t('settings.multilingual')}:</strong> {t('settings.supports12Languages')}</li>
              <li>🎤 <strong>{t('settings.voiceInput')}:</strong> {t('settings.availableInChat')}</li>
            </ul>
            <p className={styles.helpText}>
              {t('settings.languagePreferenceInfo')}
            </p>
          </div>
        </div>

        {/* About */}
        <div className={styles.section}>
          <h2>ℹ️ {t('settings.about')}</h2>
          <div className={styles.settingItem}>
            <p className={styles.note}>
              <strong>{t('settings.appName')}</strong> - {t('settings.version')}
            </p>
            <p className={styles.helpText}>
              {t('settings.appDescription')}
            </p>
            <div className={styles.techStack}>
              <strong>{t('settings.technologyStack')}:</strong>
              <ul className={styles.infoList}>
                <li>🎨 {t('settings.frontend')}: React.js</li>
                <li>⚙️ {t('settings.backend')}: FastAPI (Python)</li>
                <li>🗄️ {t('settings.database')}: MongoDB</li>
                <li>🤖 {t('settings.ai')}: Ollama (Local LLM - Phi model)</li>
                <li>👁️ {t('settings.ocr')}: Tesseract</li>
                <li>🌐 {t('settings.translation')}: Google Translate API</li>
              </ul>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Settings;
