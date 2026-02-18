import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || '';
const API_BASE = `${BACKEND_URL}/api`;

const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add token to requests
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('sabia_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Handle 401 responses (except for login endpoint)
api.interceptors.response.use(
  (response) => response,
  (error) => {
    // Don't redirect on login failure - let the component handle it
    const requestUrl = error.config?.url || '';
    const isLoginEndpoint = requestUrl.includes('/auth/login') || requestUrl.includes('auth/login');
    const isAlreadyOnLogin = window.location.pathname === '/login';

    if (error.response?.status === 401 && !isLoginEndpoint && !isAlreadyOnLogin) {
      localStorage.removeItem('sabia_token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// ============== AUTHENTICATION ==============
export const loginUser = (credentials) => api.post('/auth/login', credentials);
export const getCurrentUser = () => api.get('/auth/me');
export const logoutUser = () => {
  localStorage.removeItem('sabia_token');
};

// ============== USER MANAGEMENT (Admin only) ==============
export const getUsers = () => api.get('/users');
export const createUser = (userData) => api.post('/auth/register', userData);
export const toggleUserActive = (userId) => api.put(`/users/${userId}/toggle-active`);
export const deleteUser = (userId) => api.delete(`/users/${userId}`);
export const autoAssignPetitions = (iterationNumber) =>
  api.post(`/users/auto-assign-iteration/${iterationNumber}`);

// ============== VALIDATOR ==============
export const getMyPetitions = () => api.get('/validator/my-petitions');
export const submitValidatorFeedback = (data) => api.post('/validator/submit-feedback', data);

// ============== HEALTH & CONFIG ==============
export const checkHealth = () => api.get('/health');
export const getConfig = () => api.get('/config');
export const updateConfig = (data) => api.put('/config', data);

// ============== STATE ==============
export const getState = () => api.get('/state');
export const resetState = () => api.post('/state/reset');

// ============== FILE UPLOAD ==============
export const uploadExcel = (file) => {
  const formData = new FormData();
  formData.append('file', file);
  return api.post('/upload-excel', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
};

// ============== DOCUMENTS ==============
export const getDocuments = () => api.get('/documents');
export const getDocumentsStatus = () => api.get('/documents/status');
export const clearAllDocuments = () => api.delete('/documents/clear-all');
export const uploadDocument = (file, docType) => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('doc_type', docType);
  return api.post('/documents', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
};
export const uploadMultipleDocuments = (files, docType) => {
  const formData = new FormData();
  files.forEach((file) => {
    formData.append('files', file);
  });
  formData.append('doc_type', docType);
  return api.post('/documents/batch', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
};
export const deleteDocument = (docId) => api.delete(`/documents/${docId}`);

// ============== ITERATIONS ==============
export const getIterations = () => api.get('/iterations');
export const startIteration = () => api.post('/iterations/start');
export const getIterationPetitions = (iterationId) => api.get(`/iterations/${iterationId}/petitions`);

// ============== FEEDBACK ==============
export const submitFeedback = (data) => api.post('/feedback', data);

// ============== PROCESS ==============
export const processAll = () => api.post('/process-all');

// ============== EXPORT ==============
export const getExportUrl = (iterationNumber) => `${API_BASE}/export/${iterationNumber}`;
export const getExportAllUrl = () => `${API_BASE}/export-all`;
export const getExportFinalUrl = () => `${API_BASE}/export-final`;

// ============== STATISTICS ==============
export const getStats = () => api.get('/stats');

// ============== PETITIONS ==============
export const getPetitions = (params) => api.get('/petitions', { params });

// ============== QUALITY METRICS ==============
export const getQualityMetrics = () => api.get('/metrics/quality');

// ============== VALIDATOR METRICS ==============
export const getAllValidatorsMetrics = () => api.get('/metrics/validators');
export const getMyPerformanceMetrics = () => api.get('/metrics/my-performance');

// ============== HUMAN VS AI COMPARISON ==============
export const getHumanVsAiComparison = () => api.get('/comparison/human-vs-ai');

// ============== NOTIFICATIONS ==============
export const getNotifications = () => api.get('/notifications');
export const markNotificationRead = (notificationId) => api.put(`/notifications/${notificationId}/read`);
export const markAllNotificationsRead = () => api.put('/notifications/read-all');

// ============== EXPORT METRICS ==============
export const getExportMetricsExcelUrl = () => `${API_BASE}/export/metrics/excel`;

// ============== AI EVALUATION ==============
export const evaluateResponse = (petitionId) => api.post(`/evaluate-response?petition_id=${petitionId}`);
export const evaluateBatch = (iterationId) => api.post(`/evaluate-batch?iteration_id=${iterationId}`);

// ============== REPORTS ==============
export const generateFailureReport = () => api.get('/generate-failure-report');
export const getTechnicalLogUrl = () => `${API_BASE}/generate-technical-log`;
export const getNoDataReport = (iterationNumber) => api.get(`/reports/no-data/${iterationNumber}`);
export const getNoDataReportDownloadUrl = (iterationNumber) => `${API_BASE}/reports/no-data/${iterationNumber}/download`;
export const getNoDataSummary = () => api.get('/reports/no-data-summary');
export const getNoDataSummaryDownloadUrl = () => `${API_BASE}/reports/no-data-summary/download`;

export default api;
