import axios from 'axios';

const api = axios.create({
  baseURL: 'http://localhost:8000',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add token to requests
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Handle errors globally
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Auth endpoints
export const authAPI = {
  login: (credentials) => api.post('/auth/login', credentials),
  register: (userData) => api.post('/auth/register', userData),
  getMe: () => api.get('/auth/me'),
};

// Teacher endpoints
export const teacherAPI = {
  createExam: (formData) => api.post('/teacher/exam', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  }),
  getExams: () => api.get('/teacher/exams'),
  getStudents: (className) => api.get(`/teacher/students?class_name=${className}`),
  getExamStatus: (examId) => api.get(`/teacher/exam/${examId}/status`),
  getExamContexts: (examId) => api.get(`/teacher/exam/${examId}/contexts`),
  uploadAnswerSheet: (examId, studentId, file) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post(`/teacher/upload/${examId}/${studentId}`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  },
};

// Student endpoints
export const studentAPI = {
  getExams: () => api.get('/student/exams'),
  getExamResults: (examId) => api.get(`/student/exam/${examId}`),
  getDashboardStats: () => api.get('/student/dashboard-stats'),
  chat: (chatRequest) => api.post('/student/chat', chatRequest),
};

export default api;
