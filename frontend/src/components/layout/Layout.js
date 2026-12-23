import React, { useState } from 'react';
import { Outlet } from 'react-router-dom';
import Navbar from './Navbar';
import Sidebar from './Sidebar';
import ReminderCenter from '../reminders/ReminderCenter';
import styles from './Layout.module.css';

const Layout = () => {
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const toggleSidebar = () => {
    setSidebarOpen(!sidebarOpen);
  };

  return (
    <div className={styles.layout}>
      <ReminderCenter />
      <Navbar toggleSidebar={toggleSidebar} />
      <div className={styles.container}>
        <Sidebar isOpen={sidebarOpen} />
        <main className={`${styles.content} ${!sidebarOpen ? styles.expanded : ''}`}>
          <Outlet />
        </main>
      </div>
    </div>
  );
};

export default Layout;
