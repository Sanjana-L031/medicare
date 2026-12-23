/**
 * Voice Service - Speech-to-Text and Text-to-Speech
 * Uses browser's Web Speech API for privacy-first local processing
 */

class VoiceService {
  constructor() {
    // Speech Recognition (Speech-to-Text)
    this.recognition = null;
    this.isRecognitionSupported = false;
    
    // Speech Synthesis (Text-to-Speech)
    this.synthesis = window.speechSynthesis;
    this.isSynthesisSupported = !!this.synthesis;
    
    // State
    this.isListening = false;
    this.currentUtterance = null;
    
    // Language mappings for Web Speech API
    this.languageCodes = {
      'en': 'en-US',
      'hi': 'hi-IN',
      'kn': 'kn-IN',
      'te': 'te-IN',
      'ta': 'ta-IN',
      'ml': 'ml-IN',
      'mr': 'mr-IN',
      'bn': 'bn-IN',
      'gu': 'gu-IN',
      'pa': 'pa-IN',
      'or': 'or-IN',
      'ur': 'ur-PK'
    };
    
    this.initializeSpeechRecognition();
  }
  
  /**
   * Initialize Speech Recognition
   */
  initializeSpeechRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    
    if (SpeechRecognition) {
      this.recognition = new SpeechRecognition();
      this.recognition.continuous = false;
      this.recognition.interimResults = true;
      this.recognition.maxAlternatives = 1;
      this.isRecognitionSupported = true;
    } else {
      console.warn('Speech Recognition not supported in this browser');
      this.isRecognitionSupported = false;
    }
  }
  
  /**
   * Check if speech recognition is supported
   */
  isSpeechRecognitionSupported() {
    return this.isRecognitionSupported;
  }
  
  /**
   * Check if text-to-speech is supported
   */
  isTextToSpeechSupported() {
    return this.isSynthesisSupported;
  }
  
  /**
   * Start listening for speech input
   * @param {string} language - Language code (e.g., 'en', 'hi')
   * @param {function} onResult - Callback for interim and final results
   * @param {function} onError - Callback for errors
   * @param {function} onEnd - Callback when recognition ends
   */
  startListening(language = 'en', onResult, onError, onEnd) {
    if (!this.isRecognitionSupported) {
      onError({ error: 'not-supported', message: 'Speech recognition not supported in this browser' });
      return;
    }
    
    if (this.isListening) {
      console.warn('Already listening');
      return;
    }
    
    // Set language
    const langCode = this.languageCodes[language] || 'en-US';
    this.recognition.lang = langCode;
    
    // Set up event handlers
    this.recognition.onstart = () => {
      this.isListening = true;
      console.log('Speech recognition started');
    };
    
    this.recognition.onresult = (event) => {
      let interimTranscript = '';
      let finalTranscript = '';
      
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const transcript = event.results[i][0].transcript;
        
        if (event.results[i].isFinal) {
          finalTranscript += transcript;
        } else {
          interimTranscript += transcript;
        }
      }
      
      onResult({
        interim: interimTranscript,
        final: finalTranscript,
        isFinal: finalTranscript.length > 0
      });
    };
    
    this.recognition.onerror = (event) => {
      console.error('Speech recognition error:', event.error);
      this.isListening = false;
      
      const errorMessages = {
        'no-speech': 'No speech detected. Please try again.',
        'audio-capture': 'Microphone not available.',
        'not-allowed': 'Microphone permission denied.',
        'network': 'Network error occurred.',
        'aborted': 'Speech recognition aborted.'
      };
      
      onError({
        error: event.error,
        message: errorMessages[event.error] || 'Speech recognition error occurred'
      });
    };
    
    this.recognition.onend = () => {
      this.isListening = false;
      console.log('Speech recognition ended');
      if (onEnd) onEnd();
    };
    
    // Start recognition
    try {
      this.recognition.start();
    } catch (error) {
      console.error('Failed to start recognition:', error);
      onError({ error: 'start-failed', message: 'Failed to start speech recognition' });
    }
  }
  
  /**
   * Stop listening
   */
  stopListening() {
    if (this.recognition && this.isListening) {
      this.recognition.stop();
      this.isListening = false;
    }
  }
  
  /**
   * Get available voices for TTS
   */
  getAvailableVoices() {
    return this.synthesis.getVoices();
  }
  
  /**
   * Find best voice for given language
   * @param {string} language - Language code
   */
  findVoiceForLanguage(language) {
    const voices = this.getAvailableVoices();
    const langCode = this.languageCodes[language] || 'en-US';
    
    // Try to find exact match
    let voice = voices.find(v => v.lang === langCode);
    
    // Try to find language match (e.g., 'hi' matches 'hi-IN')
    if (!voice) {
      const langPrefix = langCode.split('-')[0];
      voice = voices.find(v => v.lang.startsWith(langPrefix));
    }
    
    // Fallback to English
    if (!voice) {
      voice = voices.find(v => v.lang.startsWith('en'));
    }
    
    // Ultimate fallback
    if (!voice && voices.length > 0) {
      voice = voices[0];
    }
    
    return voice;
  }
  
  /**
   * Speak text using TTS
   * @param {string} text - Text to speak
   * @param {string} language - Language code
   * @param {function} onStart - Callback when speech starts
   * @param {function} onEnd - Callback when speech ends
   * @param {function} onError - Callback for errors
   */
  speak(text, language = 'en', onStart, onEnd, onError) {
    if (!this.isSynthesisSupported) {
      if (onError) onError({ error: 'not-supported', message: 'Text-to-speech not supported' });
      return;
    }
    
    // Stop any ongoing speech
    this.stopSpeaking();
    
    // Create utterance
    this.currentUtterance = new SpeechSynthesisUtterance(text);
    
    // Find appropriate voice
    const voice = this.findVoiceForLanguage(language);
    if (voice) {
      this.currentUtterance.voice = voice;
      this.currentUtterance.lang = voice.lang;
    } else {
      this.currentUtterance.lang = this.languageCodes[language] || 'en-US';
    }
    
    // Set properties
    this.currentUtterance.rate = 0.9; // Slightly slower for clarity
    this.currentUtterance.pitch = 1.0;
    this.currentUtterance.volume = 1.0;
    
    // Set event handlers
    this.currentUtterance.onstart = () => {
      console.log('Speech synthesis started');
      if (onStart) onStart();
    };
    
    this.currentUtterance.onend = () => {
      console.log('Speech synthesis ended');
      this.currentUtterance = null;
      if (onEnd) onEnd();
    };
    
    this.currentUtterance.onerror = (event) => {
      console.error('Speech synthesis error:', event);
      this.currentUtterance = null;
      if (onError) onError({ error: event.error, message: 'Text-to-speech error occurred' });
    };
    
    // Speak
    try {
      this.synthesis.speak(this.currentUtterance);
    } catch (error) {
      console.error('Failed to speak:', error);
      if (onError) onError({ error: 'speak-failed', message: 'Failed to start text-to-speech' });
    }
  }
  
  /**
   * Stop speaking
   */
  stopSpeaking() {
    if (this.synthesis && this.synthesis.speaking) {
      this.synthesis.cancel();
      this.currentUtterance = null;
    }
  }
  
  /**
   * Check if currently speaking
   */
  isSpeaking() {
    return this.synthesis && this.synthesis.speaking;
  }
  
  /**
   * Get privacy information
   */
  getPrivacyInfo() {
    return {
      speechToText: {
        method: 'Web Speech API',
        privacy: 'Browser-based processing. May use cloud services depending on browser.',
        local: 'Partial - depends on browser implementation'
      },
      textToSpeech: {
        method: 'Web Speech Synthesis API',
        privacy: 'Fully local browser processing',
        local: 'Yes'
      },
      recommendation: 'For maximum privacy, use Chrome/Edge with local voice models or Firefox.'
    };
  }
}

// Create singleton instance
const voiceService = new VoiceService();

export default voiceService;
