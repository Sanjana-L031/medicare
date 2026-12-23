import en from './translations/en';
import hi from './translations/hi';
import kn from './translations/kn';
import bn from './translations/bn';
import te from './translations/te';
import mr from './translations/mr';
import ta from './translations/ta';
import gu from './translations/gu';
import ml from './translations/ml';
import or from './translations/or';
import pa from './translations/pa';
import as_lang from './translations/as'; // 'as' is a reserved keyword in JavaScript

// Import all language translations
const translations = {
  en,
  hi,
  kn,
  bn,
  te,
  mr,
  ta,
  gu,
  ml,
  or,
  pa,
  as: as_lang
};

// Language metadata
export const languages = [
  { code: 'en', name: 'English', nativeName: 'English' },
  { code: 'hi', name: 'Hindi', nativeName: 'हिन्दी' },
  { code: 'bn', name: 'Bengali', nativeName: 'বাংলা' },
  { code: 'te', name: 'Telugu', nativeName: 'తెలుగు' },
  { code: 'mr', name: 'Marathi', nativeName: 'मराठी' },
  { code: 'ta', name: 'Tamil', nativeName: 'தமிழ்' },
  { code: 'gu', name: 'Gujarati', nativeName: 'ગુજરાતી' },
  { code: 'kn', name: 'Kannada', nativeName: 'ಕನ್ನಡ' },
  { code: 'ml', name: 'Malayalam', nativeName: 'മലയാളം' },
  { code: 'or', name: 'Odia', nativeName: 'ଓଡ଼ିଆ' },
  { code: 'pa', name: 'Punjabi', nativeName: 'ਪੰਜਾਬੀ' },
  { code: 'as', name: 'Assamese', nativeName: 'অসমীয়া' }
];

// Get translation for a key
export const translate = (lang, key) => {
  const keys = key.split('.');
  let value = translations[lang] || translations['en'];
  
  for (const k of keys) {
    if (value && typeof value === 'object' && k in value) {
      value = value[k];
    } else {
      // Fallback to English if translation missing
      value = translations['en'];
      for (const fallbackKey of keys) {
        if (value && typeof value === 'object' && fallbackKey in value) {
          value = value[fallbackKey];
        } else {
          return key; // Return key if even English translation is missing
        }
      }
      break;
    }
  }
  
  return typeof value === 'string' ? value : key;
};

export default translations;
