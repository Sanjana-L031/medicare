import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../context/LanguageContext';
import styles from './Navbar.module.css';

const Navbar = ({ toggleSidebar }) => {
  const navigate = useNavigate();
  const { logout } = useAuth();
  const { t } = useLanguage();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <nav className={styles.navbar}>
      <div className={styles.navLeft}>
        <button className={styles.menuBtn} onClick={toggleSidebar}>
          ☰
        </button>
        <h1 className={styles.title}>{t('login.title')}</h1>
      </div>
      <div className={styles.navRight}>
        <button 
          className={styles.emergencyBtn} 
          onClick={() => navigate('/healthcare?tab=emergency')}
          title={t('navigation.emergency')}
        >
          🚨 {t('navigation.emergency')}
        </button>
        <button className={styles.notificationBtn}>🔔</button>
        <button className={styles.profileBtn} onClick={() => navigate('/profile')}>
          👤
        </button>
        <button className={styles.logoutBtn} onClick={handleLogout}>
          {t('common.logout')}
        </button>
      </div>
    </nav>
  );
};

export default Navbar;
