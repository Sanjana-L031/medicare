import React, { useState, useEffect, useRef } from 'react';
import { chatAPI } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { useLanguage } from '../../context/LanguageContext';
import voiceService from '../../services/voiceService';
import VoiceButton from '../../components/VoiceButton';
import styles from './Chat.module.css';

const Chat = () => {
  const { user } = useAuth();
  const { t, currentLanguage } = useLanguage();
  const [conversations, setConversations] = useState([]);
  const [currentConversation, setCurrentConversation] = useState(null);
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [showSidebar, setShowSidebar] = useState(true);
  const [showVoicePrivacy, setShowVoicePrivacy] = useState(false);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    loadConversations();
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const loadConversations = async () => {
    try {
      const response = await chatAPI.getConversations();
      setConversations(response.data);
    } catch (error) {
      console.error('Error loading conversations:', error);
    }
  };

  const loadConversation = async (conversationId) => {
    try {
      setLoading(true);
      const response = await chatAPI.getConversation(conversationId);
      setCurrentConversation(response.data.conversation);
      setMessages(response.data.messages);
      setError('');
    } catch (error) {
      setError('Failed to load conversation');
    } finally {
      setLoading(false);
    }
  };

  const createNewConversation = async () => {
    setCurrentConversation(null);
    setMessages([]);
    setError('');
    voiceService.stopSpeaking(); // Stop any ongoing speech
  };

  const handleVoiceTranscript = (transcript) => {
    console.log('Voice transcript received:', transcript, 'Language:', currentLanguage);
    setInputMessage(transcript);
  };

  const speakMessage = (text) => {
    voiceService.speak(
      text,
      currentLanguage,
      () => console.log('Started speaking'),
      () => console.log('Finished speaking'),
      (error) => console.error('Speech error:', error)
    );
  };

  const stopSpeaking = () => {
    voiceService.stopSpeaking();
  };

  const sendMessage = async (e) => {
    e.preventDefault();
    
    if (!inputMessage.trim()) return;

    const userMessage = inputMessage.trim();
    setInputMessage('');
    setError('');

    // Add user message to UI immediately
    const tempUserMsg = {
      id: 'temp-' + Date.now(),
      role: 'user',
      content: userMessage,
      timestamp: new Date().toISOString()
    };
    setMessages(prev => [...prev, tempUserMsg]);

    try {
      setLoading(true);
      
      console.log('Sending message:', userMessage);
      console.log('Language:', currentLanguage);
      console.log('Conversation ID:', currentConversation?.id);

      const response = await chatAPI.sendMessage({
        message: userMessage,
        conversation_id: currentConversation?.id,
        language: currentLanguage
      });
      
      console.log('Received response:', response.data);

      // Update current conversation ID if it's a new conversation
      if (!currentConversation) {
        setCurrentConversation({
          id: response.data.conversation_id,
          title: userMessage.substring(0, 50),
          language: currentLanguage
        });
        await loadConversations();
      }

      // Add assistant response
      const assistantMsg = {
        id: response.data.message_id,
        role: 'assistant',
        content: response.data.response,
        timestamp: response.data.timestamp,
        safety_warning: response.data.safety_warning,
        is_emergency: response.data.is_emergency,
        sources: response.data.sources
      };

      setMessages(prev => [...prev.filter(m => m.id !== tempUserMsg.id), tempUserMsg, assistantMsg]);

    } catch (error) {
      console.error('Chat error:', error);
      console.error('Error response:', error.response);
      setError(error.response?.data?.detail || 'Failed to send message. Please check if Ollama is running.');
      // Remove temp message on error
      setMessages(prev => prev.filter(m => m.id !== tempUserMsg.id));
    } finally {
      setLoading(false);
    }
  };

  const deleteConversation = async (conversationId) => {
    if (!window.confirm('Delete this conversation?')) return;

    try {
      await chatAPI.deleteConversation(conversationId);
      await loadConversations();
      
      if (currentConversation?.id === conversationId) {
        createNewConversation();
      }
    } catch (error) {
      setError('Failed to delete conversation');
    }
  };

  return (
    <div className={styles.chatContainer}>
      {/* Sidebar */}
      <div className={`${styles.sidebar} ${showSidebar ? styles.sidebarOpen : styles.sidebarClosed}`}>
        <div className={styles.sidebarHeader}>
          <h2>{t('chat.conversations')}</h2>
          <button onClick={() => setShowSidebar(!showSidebar)} className={styles.toggleBtn}>
            {showSidebar ? '◀' : '▶'}
          </button>
        </div>

        <button onClick={createNewConversation} className={styles.newChatBtn}>
          ➕ {t('chat.newConversation')}
        </button>

        <div className={styles.conversationsList}>
          {conversations.map(conv => (
            <div
              key={conv.id}
              className={`${styles.conversationItem} ${currentConversation?.id === conv.id ? styles.active : ''}`}
              onClick={() => loadConversation(conv.id)}
            >
              <div className={styles.conversationTitle}>{conv.title}</div>
              <div className={styles.conversationMeta}>
                {conv.message_count} messages · {new Date(conv.updated_at).toLocaleDateString()}
              </div>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  deleteConversation(conv.id);
                }}
                className={styles.deleteBtn}
              >
                🗑️
              </button>
            </div>
          ))}

          {conversations.length === 0 && (
            <div className={styles.emptyState}>
              <p>{t('chat.noConversations')}</p>
              <p>{t('chat.startNewChat')}</p>
            </div>
          )}
        </div>
      </div>

      {/* Main Chat Area */}
      <div className={styles.chatMain}>
        {/* Header */}
        <div className={styles.chatHeader}>
          <div className={styles.headerLeft}>
            <h1>🤖 {t('chat.title')}</h1>
            <p className={styles.subtitle}>{t('chat.subtitle')}</p>
          </div>
          <div className={styles.headerRight}>
            <button
              onClick={() => setShowVoicePrivacy(!showVoicePrivacy)}
              className={styles.privacyBtn}
              title={t('chat.voicePrivacy')}
            >
              🔒 {t('chat.voicePrivacy')}
            </button>
          </div>
        </div>

        {error && (
          <div className={styles.error}>
            {error}
            {error.includes('Ollama') && (
              <div className={styles.errorHelp}>
                <p>To fix this:</p>
                <ol>
                  <li>Install Ollama: <a href="https://ollama.ai" target="_blank" rel="noopener noreferrer">ollama.ai</a></li>
                  <li>Run: <code>ollama pull llama2</code></li>
                  <li>Ensure Ollama is running</li>
                </ol>
              </div>
            )}
          </div>
        )}

        {/* Voice Privacy Notice */}
        {showVoicePrivacy && (
          <div className={styles.voicePrivacyNotice}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
              <div style={{ flex: 1 }}>
                <strong>🔒 Voice Processing Privacy Information</strong>
                <ul>
                  <li><strong>Speech-to-Text:</strong> Uses browser Web Speech API. May use cloud services depending on your browser (Chrome/Edge may use Google's servers, Firefox is more local).</li>
                  <li><strong>Text-to-Speech:</strong> Fully processed locally in your browser.</li>
                  <li><strong>Healthcare AI:</strong> Runs 100% locally on your machine via Ollama.</li>
                  <li><strong>Recommendation:</strong> For maximum privacy, use Firefox or ensure you're comfortable with your browser's speech processing.</li>
                </ul>
              </div>
              <button 
                onClick={() => setShowVoicePrivacy(false)}
                style={{ 
                  background: 'none', 
                  border: 'none', 
                  fontSize: '20px', 
                  cursor: 'pointer',
                  padding: '0 8px',
                  color: '#1565c0'
                }}
                title="Close"
              >
                ✕
              </button>
            </div>
          </div>
        )}

        {/* Messages */}
        <div className={styles.messagesContainer}>
          {messages.length === 0 && !loading && (
            <div className={styles.welcomeMessage}>
              <h2>👋 {t('chat.welcome') || 'Welcome'}, {user?.name}!</h2>
              <p>{t('chat.welcomeMessage') || "I'm your AI healthcare assistant. I can help you with:"}</p>
              <div className={styles.capabilities}>
                <div className={styles.capabilityCard}>💊 {t('chat.capabilityGeneral') || 'General health information'}</div>
                <div className={styles.capabilityCard}>🏥 {t('chat.capabilityMedical') || 'Understanding medical terms'}</div>
                <div className={styles.capabilityCard}>🍎 {t('chat.capabilityWellness') || 'Wellness tips'}</div>
                <div className={styles.capabilityCard}>💪 {t('chat.capabilityLifestyle') || 'Healthy lifestyle advice'}</div>
              </div>
              <div className={styles.disclaimer}>
                <strong>⚠️ {t('common.important') || 'Important'}:</strong> {t('chat.disclaimer')}
              </div>
            </div>
          )}

          {messages.map((msg) => (
            <div
              key={msg.id}
              className={`${styles.message} ${msg.role === 'user' ? styles.userMessage : styles.assistantMessage}`}
            >
              <div className={styles.messageHeader}>
                <span className={styles.messageRole}>
                  {msg.role === 'user' ? `👤 ${t('chat.you') || 'You'}` : `🤖 ${t('chat.assistant') || 'Assistant'}`}
                </span>
                <span className={styles.messageTime}>
                  {new Date(msg.timestamp).toLocaleTimeString()}
                </span>
              </div>
              <div className={styles.messageContent}>
                {msg.content}
              </div>
              {msg.role === 'assistant' && (
                <div className={styles.messageActions}>
                  <button 
                    onClick={() => speakMessage(msg.content)}
                    className={styles.speakBtn}
                    title="Listen to response"
                  >
                    🔊 Listen
                  </button>
                  <button 
                    onClick={stopSpeaking}
                    className={styles.stopBtn}
                    title="Stop audio"
                  >
                    ⏹️ Stop
                  </button>
                </div>
              )}
              {msg.is_emergency && (
                <div className={styles.emergencyWarning}>
                  🚨 <strong>EMERGENCY DETECTED</strong> - Please seek immediate medical attention!
                </div>
              )}
              {msg.safety_warning && !msg.is_emergency && (
                <div className={styles.safetyWarning}>
                  ℹ️ {msg.safety_warning}
                </div>
              )}
              {msg.sources && msg.sources.length > 0 && (
                <div className={styles.sources}>
                  <strong>📚 Sources:</strong>
                  <ul>
                    {msg.sources.map((source, idx) => (
                      <li key={idx}>
                        {source.url ? (
                          <a href={source.url} target="_blank" rel="noopener noreferrer">
                            {source.title} ({source.source})
                          </a>
                        ) : (
                          <span>{source.title} ({source.source})</span>
                        )}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ))}

          {loading && (
            <div className={`${styles.message} ${styles.assistantMessage}`}>
              <div className={styles.messageHeader}>
                <span className={styles.messageRole}>🤖 Assistant</span>
              </div>
              <div className={styles.messageContent}>
                <div className={styles.typingIndicator}>
                  <span></span>
                  <span></span>
                  <span></span>
                </div>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input */}
        <form onSubmit={sendMessage} className={styles.inputForm}>
          <VoiceButton 
            language={currentLanguage} 
            onTranscript={handleVoiceTranscript}
            disabled={loading}
          />
          <input
            type="text"
            value={inputMessage}
            onChange={(e) => setInputMessage(e.target.value)}
            placeholder={t('chat.typeMessage')}
            className={styles.messageInput}
            disabled={loading}
            maxLength={2000}
          />
          <button
            type="submit"
            className={styles.sendBtn}
            disabled={loading || !inputMessage.trim()}
          >
            {loading ? '⏳' : '📤'} Send
          </button>
        </form>
      </div>
    </div>
  );
};

export default Chat;
