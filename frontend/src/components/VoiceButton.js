import React, { useState, useEffect } from 'react';
import voiceService from '../services/voiceService';
import './VoiceButton.css';

const VoiceButton = ({ language, onTranscript, disabled }) => {
  const [isListening, setIsListening] = useState(false);
  const [interimText, setInterimText] = useState('');
  const [error, setError] = useState('');
  const [isSupported, setIsSupported] = useState(false);

  const languageNames = {
    'en': 'English',
    'hi': 'Hindi',
    'kn': 'Kannada',
    'te': 'Telugu',
    'ta': 'Tamil',
    'ml': 'Malayalam',
    'mr': 'Marathi',
    'bn': 'Bengali',
    'gu': 'Gujarati',
    'pa': 'Punjabi',
    'or': 'Odia',
    'ur': 'Urdu'
  };

  useEffect(() => {
    setIsSupported(voiceService.isSpeechRecognitionSupported());
  }, []);

  const startListening = () => {
    setError('');
    setInterimText('');
    
    console.log('Starting voice recognition with language:', language);
    
    voiceService.startListening(
      language,
      // onResult
      (result) => {
        if (result.interim) {
          setInterimText(result.interim);
        }
        if (result.isFinal && result.final) {
          setInterimText('');
          if (onTranscript) {
            onTranscript(result.final);
          }
        }
      },
      // onError
      (err) => {
        setError(err.message);
        setIsListening(false);
        setInterimText('');
      },
      // onEnd
      () => {
        setIsListening(false);
        setInterimText('');
      }
    );
    
    setIsListening(true);
  };

  const stopListening = () => {
    voiceService.stopListening();
    setIsListening(false);
    setInterimText('');
  };

  const handleClick = () => {
    if (isListening) {
      stopListening();
    } else {
      startListening();
    }
  };

  if (!isSupported) {
    return (
      <button 
        className="voice-btn voice-btn-unsupported" 
        disabled 
        title="Speech recognition not supported in this browser"
      >
        🎤 ❌
      </button>
    );
  }

  return (
    <div className="voice-container">
      <button
        className={`voice-btn ${isListening ? 'voice-btn-listening' : ''} ${disabled ? 'voice-btn-disabled' : ''}`}
        onClick={handleClick}
        disabled={disabled}
        title={isListening ? `Recording in ${languageNames[language] || language}` : `Voice input (${languageNames[language] || language})`}
      >
        {isListening ? '🔴 Recording...' : `🎤 Voice (${languageNames[language] || 'EN'})`}
      </button>
      
      {interimText && (
        <div className="interim-text">
          <span className="interim-label">Listening ({languageNames[language]}):</span> {interimText}
        </div>
      )}
      
      {error && (
        <div className="voice-error">
          ⚠️ {error}
        </div>
      )}
    </div>
  );
};

export default VoiceButton;
