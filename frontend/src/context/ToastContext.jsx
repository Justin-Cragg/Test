import React, { createContext, useContext, useState, useCallback } from 'react';
import { X, CheckCircle, AlertCircle, AlertTriangle, Info } from 'lucide-react';

const ToastContext = createContext(null);

const TOAST_DURATION = 5000;

const toastStyles = {
    container: {
        position: 'fixed',
        top: '1rem',
        right: '1rem',
        zIndex: 9999,
        display: 'flex',
        flexDirection: 'column',
        gap: '0.5rem',
        maxWidth: '400px',
        width: '100%',
        pointerEvents: 'none',
    },
    toast: {
        display: 'flex',
        alignItems: 'flex-start',
        gap: '0.75rem',
        padding: '1rem',
        borderRadius: '0.5rem',
        backdropFilter: 'blur(10px)',
        boxShadow: '0 10px 40px rgba(0, 0, 0, 0.3)',
        pointerEvents: 'auto',
        animation: 'slideIn 0.3s ease-out',
    },
    success: {
        background: 'rgba(16, 185, 129, 0.15)',
        border: '1px solid rgba(16, 185, 129, 0.3)',
    },
    error: {
        background: 'rgba(239, 68, 68, 0.15)',
        border: '1px solid rgba(239, 68, 68, 0.3)',
    },
    warning: {
        background: 'rgba(245, 158, 11, 0.15)',
        border: '1px solid rgba(245, 158, 11, 0.3)',
    },
    info: {
        background: 'rgba(59, 130, 246, 0.15)',
        border: '1px solid rgba(59, 130, 246, 0.3)',
    },
    iconColors: {
        success: '#10b981',
        error: '#ef4444',
        warning: '#f59e0b',
        info: '#3b82f6',
    },
    content: {
        flex: 1,
        minWidth: 0,
    },
    title: {
        fontWeight: 600,
        fontSize: '0.875rem',
        marginBottom: '0.25rem',
        color: '#f8fafc',
    },
    message: {
        fontSize: '0.875rem',
        color: '#94a3b8',
        lineHeight: 1.4,
    },
    closeButton: {
        background: 'none',
        border: 'none',
        color: '#64748b',
        cursor: 'pointer',
        padding: '0.25rem',
        borderRadius: '0.25rem',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        transition: 'color 0.2s',
    },
};

const icons = {
    success: CheckCircle,
    error: AlertCircle,
    warning: AlertTriangle,
    info: Info,
};

const Toast = ({ toast, onRemove }) => {
    const Icon = icons[toast.type] || icons.info;
    
    return (
        <div 
            style={{ 
                ...toastStyles.toast, 
                ...toastStyles[toast.type] 
            }}
            role="alert"
            aria-live="polite"
        >
            <Icon 
                size={20} 
                style={{ color: toastStyles.iconColors[toast.type], flexShrink: 0, marginTop: '2px' }} 
                aria-hidden="true"
            />
            <div style={toastStyles.content}>
                {toast.title && <div style={toastStyles.title}>{toast.title}</div>}
                <div style={toastStyles.message}>{toast.message}</div>
            </div>
            <button 
                onClick={() => onRemove(toast.id)}
                style={toastStyles.closeButton}
                aria-label="Dismiss notification"
            >
                <X size={16} />
            </button>
        </div>
    );
};

export const ToastProvider = ({ children }) => {
    const [toasts, setToasts] = useState([]);

    const removeToast = useCallback((id) => {
        setToasts(prev => prev.filter(t => t.id !== id));
    }, []);

    const addToast = useCallback(({ type = 'info', title, message, duration = TOAST_DURATION }) => {
        const id = Date.now() + Math.random();
        const newToast = { id, type, title, message };
        
        setToasts(prev => [...prev, newToast]);

        if (duration > 0) {
            setTimeout(() => removeToast(id), duration);
        }

        return id;
    }, [removeToast]);

    const toast = {
        success: (message, title = 'Success') => addToast({ type: 'success', title, message }),
        error: (message, title = 'Error') => addToast({ type: 'error', title, message }),
        warning: (message, title = 'Warning') => addToast({ type: 'warning', title, message }),
        info: (message, title = 'Info') => addToast({ type: 'info', title, message }),
        custom: addToast,
    };

    return (
        <ToastContext.Provider value={toast}>
            {children}
            <div style={toastStyles.container} aria-label="Notifications">
                {toasts.map(t => (
                    <Toast key={t.id} toast={t} onRemove={removeToast} />
                ))}
            </div>
            <style>{`
                @keyframes slideIn {
                    from {
                        transform: translateX(100%);
                        opacity: 0;
                    }
                    to {
                        transform: translateX(0);
                        opacity: 1;
                    }
                }
            `}</style>
        </ToastContext.Provider>
    );
};

export const useToast = () => {
    const context = useContext(ToastContext);
    if (!context) {
        throw new Error('useToast must be used within a ToastProvider');
    }
    return context;
};
