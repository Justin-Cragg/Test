import React from 'react';
import { AlertTriangle, RefreshCw } from 'lucide-react';
import Button from './Button';

/**
 * Error Boundary component for catching React errors
 * Displays a user-friendly error message instead of crashing
 */

class ErrorBoundary extends React.Component {
    constructor(props) {
        super(props);
        this.state = { hasError: false, error: null, errorInfo: null };
    }

    static getDerivedStateFromError(error) {
        return { hasError: true };
    }

    componentDidCatch(error, errorInfo) {
        this.setState({ error, errorInfo });
        // Log to console for debugging
        console.error('Error Boundary caught an error:', error, errorInfo);
    }

    handleRetry = () => {
        this.setState({ hasError: false, error: null, errorInfo: null });
        // Optionally reload the page
        if (this.props.onRetry) {
            this.props.onRetry();
        }
    };

    render() {
        if (this.state.hasError) {
            return (
                <div 
                    style={{
                        display: 'flex',
                        flexDirection: 'column',
                        alignItems: 'center',
                        justifyContent: 'center',
                        minHeight: '400px',
                        padding: '2rem',
                        textAlign: 'center',
                    }}
                    role="alert"
                >
                    <div 
                        style={{
                            background: 'rgba(239, 68, 68, 0.1)',
                            borderRadius: '50%',
                            padding: '1.5rem',
                            marginBottom: '1.5rem',
                        }}
                    >
                        <AlertTriangle size={48} style={{ color: '#ef4444' }} aria-hidden="true" />
                    </div>
                    
                    <h2 style={{ 
                        fontSize: '1.5rem', 
                        fontWeight: 600, 
                        marginBottom: '0.5rem',
                        color: 'var(--text-color)',
                    }}>
                        Something went wrong
                    </h2>
                    
                    <p style={{ 
                        color: 'var(--text-muted)', 
                        marginBottom: '1.5rem',
                        maxWidth: '400px',
                    }}>
                        We encountered an unexpected error. Please try refreshing the page or contact support if the problem persists.
                    </p>
                    
                    <div style={{ display: 'flex', gap: '0.75rem' }}>
                        <Button 
                            onClick={this.handleRetry}
                            variant="primary"
                            leftIcon={<RefreshCw size={18} />}
                        >
                            Try Again
                        </Button>
                        <Button 
                            onClick={() => window.location.reload()}
                            variant="outline"
                        >
                            Refresh Page
                        </Button>
                    </div>
                    
                    {process.env.NODE_ENV === 'development' && this.state.error && (
                        <details 
                            style={{ 
                                marginTop: '2rem', 
                                textAlign: 'left',
                                width: '100%',
                                maxWidth: '600px',
                            }}
                        >
                            <summary 
                                style={{ 
                                    cursor: 'pointer', 
                                    color: 'var(--text-muted)',
                                    marginBottom: '0.5rem',
                                }}
                            >
                                Technical Details (Development Only)
                            </summary>
                            <pre 
                                style={{
                                    background: 'rgba(0, 0, 0, 0.3)',
                                    padding: '1rem',
                                    borderRadius: '0.5rem',
                                    overflow: 'auto',
                                    fontSize: '0.75rem',
                                    color: '#f87171',
                                    whiteSpace: 'pre-wrap',
                                    wordBreak: 'break-word',
                                }}
                            >
                                {this.state.error.toString()}
                                {this.state.errorInfo?.componentStack}
                            </pre>
                        </details>
                    )}
                </div>
            );
        }

        return this.props.children;
    }
}

/**
 * Error message component for inline errors
 */
export const ErrorMessage = ({ 
    title = 'Error', 
    message, 
    onRetry,
    variant = 'inline', // 'inline' | 'card'
}) => {
    if (variant === 'card') {
        return (
            <div 
                className="glass-panel"
                style={{
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    padding: '2rem',
                    textAlign: 'center',
                }}
                role="alert"
            >
                <AlertTriangle size={32} style={{ color: '#ef4444', marginBottom: '1rem' }} aria-hidden="true" />
                <h3 style={{ fontSize: '1.125rem', marginBottom: '0.5rem' }}>{title}</h3>
                <p style={{ color: 'var(--text-muted)', marginBottom: '1rem' }}>{message}</p>
                {onRetry && (
                    <Button onClick={onRetry} variant="primary" size="sm">
                        Try Again
                    </Button>
                )}
            </div>
        );
    }

    return (
        <div 
            style={{
                display: 'flex',
                alignItems: 'center',
                gap: '0.5rem',
                padding: '0.75rem 1rem',
                background: 'rgba(239, 68, 68, 0.1)',
                border: '1px solid rgba(239, 68, 68, 0.3)',
                borderRadius: '0.5rem',
                color: '#fca5a5',
                fontSize: '0.875rem',
            }}
            role="alert"
        >
            <AlertTriangle size={18} style={{ flexShrink: 0 }} aria-hidden="true" />
            <span style={{ flex: 1 }}>{message}</span>
            {onRetry && (
                <Button onClick={onRetry} variant="action" size="xs">
                    Retry
                </Button>
            )}
        </div>
    );
};

export default ErrorBoundary;
