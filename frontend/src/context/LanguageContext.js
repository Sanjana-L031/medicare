import React, { createContext, useState, useContext, useEffect } from 'react';
import { translate, languages } from '../i18n';
import { useAuth } from './AuthContext';

const LanguageContext = createContext(null);

export const LanguageProvider = ({ children }) => {
  const { user } = useAuth();
  const [currentLanguage, setCurrentLanguage] = useState('en');
  const [isInitialized, setIsInitialized] = useState(false);

  // Initialize language from user preference
  useEffect(() => {
    if (user?.preferred_language) {
      setCurrentLanguage(user.preferred_language);
      setIsInitialized(true);
    } else if (!user && !isInitialized) {
      // Default to English for non-authenticated users
      setCurrentLanguage('en');
      setIsInitialized(true);
    }
  }, [user]);

  // Translation function
  const t = (key) => {
    return translate(currentLanguage, key);
  };

  // Change language (mainly for login/register before auth)
  const changeLanguage = (langCode) => {
    if (languages.find(l => l.code === langCode)) {
      setCurrentLanguage(langCode);
    }
  };

  // Get language metadata
  const getCurrentLanguage = () => {
    return languages.find(l => l.code === currentLanguage) || languages[0];
  };

  const value = {
    currentLanguage,
    changeLanguage,
    t,
    languages,
    getCurrentLanguage,
    isInitialized
  };

  return (
    <LanguageContext.Provider value={value}>
      {children}
    </LanguageContext.Provider>
  );
};

export const useLanguage = () => {
  const context = useContext(LanguageContext);
  if (!context) {
    throw new Error('useLanguage must be used within a LanguageProvider');
  }
  return context;
};
