import axios from 'axios';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';
const API_TIMEOUT = parseInt(process.env.REACT_APP_API_TIMEOUT) || 180000; // 3 minutes for llama2

// Create axios instance
const api = axios.create({
  baseURL: API_URL,
  timeout: API_TIMEOUT,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle errors
api.interceptors.response.use(
  (response) => {
    return response;
  },
  async (error) => {
    const originalRequest = error.config;

    // Handle 401 errors (unauthorized)
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      try {
        const refreshToken = localStorage.getItem('refresh_token');
        const response = await axios.post(`${API_URL}/api/v1/auth/refresh`, {
          refresh_token: refreshToken,
        });

        const { access_token, refresh_token } = response.data;
        localStorage.setItem('access_token', access_token);
        if (refresh_token) {
          localStorage.setItem('refresh_token', refresh_token);
        }

        originalRequest.headers.Authorization = `Bearer ${access_token}`;
        return api(originalRequest);
      } catch (refreshError) {
        // Refresh token failed, logout user
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        window.location.href = '/login';
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);

// API Methods
export const healthCheck = () => api.get('/health');

// Auth APIs
export const authAPI = {
  register: (data) => api.post('/api/v1/auth/register', data),
  login: (data) => api.post('/api/v1/auth/login', data),
  logout: () => api.post('/api/v1/auth/logout'),
  refreshToken: (refreshToken) => api.post('/api/v1/auth/refresh', { refresh_token: refreshToken }),
  getCurrentUser: () => api.get('/api/v1/auth/me'),
};

// User APIs
export const userAPI = {
  getProfile: () => api.get('/api/v1/users/me'),
  getDashboard: () => api.get('/api/v1/users/dashboard'),
  getPreferences: () => api.get('/api/v1/users/preferences'),
  updatePreferences: (data) => api.put('/api/v1/users/preferences', data),
};

// Health Profile APIs
export const healthProfileAPI = {
  get: () => api.get('/api/v1/health-profile/'),
  create: (data) => api.post('/api/v1/health-profile/', data),
  update: (data) => api.put('/api/v1/health-profile/', data),
  delete: () => api.delete('/api/v1/health-profile/'),
  getHistory: () => api.get('/api/v1/health-profile/history'),
};

// Chat APIs
export const chatAPI = {
  sendMessage: (data) => api.post('/api/v1/chat/', data, { timeout: 180000 }),
  getConversations: () => api.get('/api/v1/chat/conversations'),
  getConversation: (conversationId) => api.get(`/api/v1/chat/conversations/${conversationId}`),
  deleteConversation: (conversationId) => api.delete(`/api/v1/chat/conversations/${conversationId}`),
  createConversation: () => api.post('/api/v1/chat/new'),
};

// Medical Reports APIs
export const reportsAPI = {
  upload: (formData) => api.post('/api/v1/medical-reports/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }),
  list: (params) => api.get('/api/v1/medical-reports/', { params }),
  get: (id) => api.get(`/api/v1/medical-reports/${id}`),
  getStatus: (id) => api.get(`/api/v1/medical-reports/${id}/status`),
  download: (id) => api.get(`/api/v1/medical-reports/${id}/download`, {
    responseType: 'blob',
  }),
  update: (id, data) => api.put(`/api/v1/medical-reports/${id}`, data),
  delete: (id) => api.delete(`/api/v1/medical-reports/${id}`),
};

// Medicines APIs
export const medicinesAPI = {
  getAll: () => api.get('/api/v1/medicines/'),
  getDashboard: () => api.get('/api/v1/medicines/dashboard'),
  create: (data) => api.post('/api/v1/medicines/', data),
  update: (id, data) => api.put(`/api/v1/medicines/${id}`, data),
  delete: (id) => api.delete(`/api/v1/medicines/${id}`),
  checkInteractions: (data) => api.post('/api/v1/medicines/check-interactions', data),
  getTodayReminders: () => api.get('/api/v1/medicines/reminders/today'),
  getReminders: () => api.get('/api/v1/medicines/reminders/upcoming'),
  createReminder: (data) => api.post('/api/v1/medicines/reminders', data),
  takeReminder: (id, data) => api.post(`/api/v1/medicines/reminders/${id}/take`, data || {}),
  skipReminder: (id, data) => api.post(`/api/v1/medicines/reminders/${id}/skip`, data || {}),
  updateReminder: (id, data) => {
    const status = data?.status;
    const notes = data?.notes || '';
    if (status === 'snoozed') {
      return api.post(
        `/api/v1/medicines/reminders/${id}/snooze`,
        { status: 'snoozed', notes },
        { params: { minutes: data?.snooze_minutes || 15 } }
      );
    }
    if (status === 'skipped') {
      return api.post(`/api/v1/medicines/reminders/${id}/skip`, { status, notes });
    }
    return api.post(`/api/v1/medicines/reminders/${id}/take`, { status: status || 'taken', notes });
  },
  deleteReminder: (id) => api.delete(`/api/v1/medicines/reminders/${id}`),
  sendTestEmail: () => api.post('/api/v1/medicines/reminders/email-test'),
  getAdherence: (medicineId, days) => api.get(`/api/v1/medicines/adherence/${medicineId}`, { params: { days } }),
};

// Healthcare APIs
export const healthcareAPI = {
  getNearby: (params) => api.get('/api/v1/healthcare/nearby', { params }),
  getEmergency: (params) => api.get('/api/v1/healthcare/emergency', { params }),
  getDirections: (params) => api.get('/api/v1/healthcare/directions', { params }),
};

// Emergency APIs
export const emergencyAPI = {
  sendAlert: (data) => api.post('/api/v1/emergency/alert', data),
  getEmergencyInfo: () => api.get('/api/v1/emergency/info'),
};

// Metrics APIs
export const metricsAPI = {
  getAll: () => api.get('/api/v1/metrics/'),
  getAccuracy: () => api.get('/api/v1/metrics/accuracy'),
  getPerformance: () => api.get('/api/v1/metrics/performance'),
  getOCR: () => api.get('/api/v1/metrics/ocr'),
  getAI: () => api.get('/api/v1/metrics/ai'),
  getTranslation: () => api.get('/api/v1/metrics/translation'),
  getHealth: () => api.get('/api/v1/metrics/health'),
  getActivity: () => api.get('/api/v1/metrics/activity'),
};

export default api;
