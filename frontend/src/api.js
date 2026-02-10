import axios from 'axios';

// API base URL configuration
// In production (when served by Django), use relative paths
// For development or separate deployment, use VITE_API_URL environment variable
const getBaseURL = () => {
    // Check for environment variable first (for separate frontend deployment)
    if (import.meta.env.VITE_API_URL) {
        return `${import.meta.env.VITE_API_URL}/api`;
    }
    // Default to relative path (works when served from same domain)
    return '/api';
};

const api = axios.create({
    baseURL: getBaseURL(),
    headers: {
        'Content-Type': 'application/json',
    },
});

// Add a request interceptor to add the auth token
api.interceptors.request.use(
    (config) => {
        const token = localStorage.getItem('token');
        if (token) {
            config.headers.Authorization = `Token ${token}`;
        }
        return config;
    },
    (error) => Promise.reject(error)
);

// Add a response interceptor to handle expired/invalid tokens
api.interceptors.response.use(
    (response) => response,
    (error) => {
        if (
            error.response?.status === 401 &&
            !error.config?.url?.includes('/auth/login')
        ) {
            // Token expired or invalid — clear credentials and redirect to login
            localStorage.removeItem('token');
            if (window.location.pathname !== '/login') {
                window.location.href = '/login';
            }
        }
        return Promise.reject(error);
    }
);

export const auth = {
    login: (credentials) => api.post('/auth/login/', credentials),
    logout: () => api.post('/auth/logout/'),
    getUser: () => api.get('/auth/user/'),
};

export const users = {
    list: (params) => api.get('/users/', { params }),
    create: (data) => api.post('/users/', data),
    update: (id, data) => api.patch(`/users/${id}/`, data),
    delete: (id) => api.delete(`/users/${id}/`),
};

export const clients = {
    list: () => api.get('/clients/'),
    forSharing: () => api.get('/clients/for_sharing/'),
    create: (data) => api.post('/clients/', data),
    update: (id, data) => api.patch(`/clients/${id}/`, data),
    delete: (id) => api.delete(`/clients/${id}/`),
    get: (id) => api.get(`/clients/${id}/`),
};

export const schemes = {
    list: () => api.get('/clients/schemes/'),
    create: (data) => api.post('/clients/schemes/', data),
    delete: (id) => api.delete(`/clients/schemes/${id}/`),
};

export const review = {
    // Get available cleanse runs for selection
    getRuns: (params) => api.get('/review/runs/', { params }),

    // Get summary statistics for review
    getSummary: (params) => api.get('/review/summary/', { params }),

    // Get items for review with filtering
    getItems: (params) => api.get('/review/items/', { params }),

    // Get available fields for update/split dialogs
    getFields: (params) => api.get('/review/fields/', { params }),

    // Bulk actions
    bulkAction: (data) => api.post('/review/bulk-action/', data),

    // Single item operations
    getItem: (itemId, type) => api.get(`/review/items/${itemId}/`, { params: { type } }),
    updateItem: (itemId, data) => api.patch(`/review/items/${itemId}/`, data),

    // Approve items
    approve: (data) => api.post('/review/approve/', data),

    // Get rule details
    getRuleDetails: (ruleId) => api.get(`/review/rules/${ruleId}/`),

    // Export review data as zip
    exportData: (params) => api.get('/review/export/', {
        params,
        responseType: 'blob'
    }),

    // Legacy methods for backward compatibility
    commit: (data) => api.post('/review/approve/', {
        item_ids: data.item_ids,
        item_type: data.type
    }),
};

export const analytics = {
    // Get analytics data
    getData: (params) => api.get('/analytics/', { params }),

    // Direct export (for single client)
    exportData: (params) => api.get('/analytics/export/', {
        params,
        responseType: 'blob'
    }),

    // Trigger background export (for large exports)
    triggerExport: (data) => api.post('/analytics/export/', data),

    // Check export task status
    getExportStatus: (taskId) => api.get(`/analytics/export/status/${taskId}/`),

    // Download completed export
    downloadExport: (taskId) => api.get(`/analytics/export/download/${taskId}/`, {
        responseType: 'blob'
    }),
};

export const approvals = {
    // Get approval periods list
    getPeriods: (params) => api.get('/approvals/periods/', { params }),

    // Get single approval period
    getPeriod: (periodId) => api.get(`/approvals/periods/${periodId}/`),

    // Create approval period
    createPeriod: (data) => api.post('/approvals/periods/', data),

    // Delete approval period
    deletePeriod: (periodId) => api.delete(`/approvals/periods/${periodId}/`),

    // Get submissions for a period
    getSubmissions: (periodId) => api.get(`/approvals/periods/${periodId}/submissions/`),

    // Lock a period
    lockPeriod: (data) => api.post('/approvals/lock/', data),

    // Unlock a period
    unlockPeriod: (data) => api.post('/approvals/unlock/', data),

    // Submit a period for client review
    submitPeriod: (data) => api.post('/approvals/submit/', data),

    // Final approval of a period
    approvePeriod: (data) => api.post('/approvals/approve/', data),

    // Get approval dashboard data
    getDashboard: (params) => api.get('/approvals/dashboard/', { params }),

    // Check if a period is locked
    checkLocked: (params) => api.get('/approvals/check-locked/', { params }),

    // Batch lock multiple periods
    batchLock: (periodIds) => api.post('/approvals/batch/', { period_ids: periodIds }),

    // Batch approve multiple periods
    batchApprove: (periodIds) => api.post('/approvals/batch-approve/', { period_ids: periodIds }),
};

export const scheduledCleanse = {
    // Get scheduled cleanses for a client
    getForClient: (params) => api.get('/rules/scheduled_cleanses/for_client/', { params }),

    // Get single scheduled cleanse
    get: (id) => api.get(`/rules/scheduled_cleanses/${id}/`),

    // Create scheduled cleanse
    create: (data) => api.post('/rules/scheduled_cleanses/', data),

    // Update scheduled cleanse
    update: (id, data) => api.put(`/rules/scheduled_cleanses/${id}/`, data),

    // Delete scheduled cleanse
    delete: (id) => api.delete(`/rules/scheduled_cleanses/${id}/`),

    // Toggle enabled status
    toggle: (id) => api.post(`/rules/scheduled_cleanses/${id}/toggle/`),

    // Update rule groups
    updateRuleGroups: (id, data) => api.post(`/rules/scheduled_cleanses/${id}/update_rule_groups/`, data),

    // Get available rule groups
    getAvailableGroups: (id) => api.get(`/rules/scheduled_cleanses/${id}/available_groups/`),

    // Get run history
    getRuns: (params) => api.get('/rules/scheduled_cleanse_runs/', { params }),
};

export default api;
