import React from 'react';
import { NavLink } from 'react-router-dom';
import { useLanguage } from '../../context/LanguageContext';
import styles from './Sidebar.module.css';

const Sidebar = ({ isOpen }) => {
  const { t } = useLanguage();
  
  const menuItems = [
    { path: '/dashboard', icon: '📊', label: t('navigation.dashboard') },
    { path: '/health-records', icon: '📋', label: t('navigation.healthRecords') },
    { path: '/chat', icon: '💬', label: t('navigation.chat') },
    { path: '/medicines', icon: '💊', label: t('navigation.medicines') },
    { path: '/healthcare', icon: '🏥', label: t('navigation.healthcare') },
    { path: '/profile', icon: '👤', label: t('navigation.profile') },
    { path: '/settings', icon: '⚙️', label: t('navigation.settings') },
  ];

  return (
    <aside className={`${styles.sidebar} ${!isOpen ? styles.closed : ''}`}>
      <nav className={styles.nav}>
        {menuItems.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            className={({ isActive }) =>
              `${styles.navItem} ${isActive ? styles.active : ''}`
            }
          >
            <span className={styles.icon}>{item.icon}</span>
            {isOpen && <span className={styles.label}>{item.label}</span>}
          </NavLink>
        ))}
      </nav>
    </aside>
  );
};

export default Sidebar;
