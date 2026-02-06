import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API_BASE = `${BACKEND_URL}/api`;

const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Health check
export const checkHealth = () => api.get('/health');

// Configuration
export const getConfig = () => api.get('/config');
export const updateConfig = (data) => api.put('/config', data);

// State
export const getState = () => api.get('/state');
export const resetState = () => api.post('/state/reset');

// File upload
export const uploadExcel = (file) => {
  const formData = new FormData();
  formData.append('file', file);
  return api.post('/upload-excel', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
};

// Documents
export const getDocuments = () => api.get('/documents');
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

// Iterations
export const getIterations = () => api.get('/iterations');
export const startIteration = () => api.post('/iterations/start');
export const getIterationPetitions = (iterationId) => api.get(`/iterations/${iterationId}/petitions`);

// Feedback
export const submitFeedback = (data) => api.post('/feedback', data);

// Process
export const processAll = () => api.post('/process-all');

// Export
export const getExportUrl = (iterationNumber) => `${API_BASE}/export/${iterationNumber}`;
export const getExportAllUrl = () => `${API_BASE}/export-all`;

// Statistics
export const getStats = () => api.get('/stats');

// Petitions
export const getPetitions = (params) => api.get('/petitions', { params });

// Quality Metrics
export const getQualityMetrics = () => api.get('/metrics/quality');

// AI Evaluation
export const evaluateResponse = (petitionId) => api.post(`/evaluate-response?petition_id=${petitionId}`);
export const evaluateBatch = (iterationId) => api.post(`/evaluate-batch?iteration_id=${iterationId}`);

// Reports
export const generateFailureReport = () => api.get('/generate-failure-report');
export const getTechnicalLogUrl = () => `${API_BASE}/generate-technical-log`;

export default api;
