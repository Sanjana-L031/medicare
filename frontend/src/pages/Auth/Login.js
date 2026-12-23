import React, { useState, useEffect } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../context/LanguageContext';
import styles from './Auth.module.css';

const Login = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { login, isAuthenticated } = useAuth();
  const { t, changeLanguage, languages, currentLanguage } = useLanguage();
  const [formData, setFormData] = useState({
    email: '',
    password: '',
    selectedLanguage: currentLanguage || 'en'
  });
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    // Show success message if coming from registration
    if (location.state?.message) {
      setSuccess(location.state.message);
    }

    // Redirect if already authenticated
    if (isAuthenticated) {
      navigate('/dashboard');
    }
  }, [location, isAuthenticated, navigate]);

  const handleChange = (e) => {
    const { name, value } = e.target;
    
    if (name === 'selectedLanguage') {
      changeLanguage(value);
      setFormData({ ...formData, selectedLanguage: value });
    } else {
      setFormData({ ...formData, [name]: value });
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    // Validate language selection
    if (!formData.selectedLanguage) {
      setError(t('login.languageRequired'));
      return;
    }

    setLoading(true);

    // Include language in login payload
    const loginData = {
      email: formData.email,
      password: formData.password,
      preferred_language: formData.selectedLanguage
    };

    const result = await login(loginData);

    if (result.success) {
      navigate('/dashboard');
    } else {
      setError(result.error);
    }

    setLoading(false);
  };

  return (
    <div className={styles.authContainer}>
      <div className={styles.authCard}>
        <h1 className={styles.title}>{t('login.title')}</h1>
        <h2 className={styles.subtitle}>{t('login.subtitle')}</h2>

        <form onSubmit={handleSubmit} className={styles.form}>
          {success && <div className={styles.success}>{success}</div>}
          {error && <div className={styles.error}>{error}</div>}

          <div className={styles.formGroup}>
            <label htmlFor="selectedLanguage">{t('login.selectLanguage')}</label>
            <select
              id="selectedLanguage"
              name="selectedLanguage"
              value={formData.selectedLanguage}
              onChange={handleChange}
              required
              className={styles.select}
            >
              {languages.map((lang) => (
                <option key={lang.code} value={lang.code}>
                  {lang.nativeName}
                </option>
              ))}
            </select>
          </div>

          <div className={styles.formGroup}>
            <label htmlFor="email">{t('login.email')}</label>
            <input
              type="email"
              id="email"
              name="email"
              value={formData.email}
              onChange={handleChange}
              required
              placeholder={t('login.emailPlaceholder')}
              autoComplete="email"
            />
          </div>

          <div className={styles.formGroup}>
            <label htmlFor="password">{t('login.password')}</label>
            <input
              type="password"
              id="password"
              name="password"
              value={formData.password}
              onChange={handleChange}
              required
              placeholder={t('login.passwordPlaceholder')}
              autoComplete="current-password"
            />
          </div>

          <button
            type="submit"
            className={styles.submitBtn}
            disabled={loading}
          >
            {loading ? t('login.loggingIn') : t('login.loginButton')}
          </button>
        </form>

        <p className={styles.link}>
          {t('login.noAccount')} <Link to="/register">{t('login.registerLink')}</Link>
        </p>
      </div>
    </div>
  );
};

export default Login;
