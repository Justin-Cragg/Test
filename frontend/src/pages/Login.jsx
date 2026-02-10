import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import { AlertCircle, Loader2, LogIn } from 'lucide-react';
import Button from '../components/Button';

const Login = () => {
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);
    const { login } = useAuth();
    const navigate = useNavigate();

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');
        
        // Basic validation
        if (!email.trim()) {
            setError('Please enter your email address.');
            return;
        }
        if (!password) {
            setError('Please enter your password.');
            return;
        }
        
        setLoading(true);
        try {
            await login(email, password);
            navigate('/');
        } catch (err) {
            // Provide user-friendly error messages
            if (err.response?.status === 400) {
                setError('Invalid email or password. Please check your credentials and try again.');
            } else if (err.response?.status === 401) {
                setError('Your session has expired. Please log in again.');
            } else if (err.response?.status === 429) {
                setError('Too many login attempts. Please wait a few minutes and try again.');
            } else if (!err.response) {
                setError('Unable to connect to the server. Please check your internet connection.');
            } else {
                setError('An unexpected error occurred. Please try again later.');
            }
        } finally {
            setLoading(false);
        }
    };

    return (
        <div style={{
            display: 'flex',
            justifyContent: 'center',
            alignItems: 'center',
            height: '100vh',
            background: 'radial-gradient(circle at top right, #1e293b, #0f172a)'
        }}>
            <div className="glass-panel" style={{ width: '100%', maxWidth: '400px' }}>
                <h1 style={{ textAlign: 'center', marginBottom: '0.5rem', fontSize: '1.5rem' }}>
                    Corporate Job Cleanser
                </h1>
                <p style={{ textAlign: 'center', color: '#94a3b8', marginBottom: '2rem', fontSize: '0.875rem' }}>
                    Sign in to manage your data cleansing
                </p>
                
                {error && (
                    <div 
                        style={{ 
                            background: 'rgba(239, 68, 68, 0.1)',
                            border: '1px solid rgba(239, 68, 68, 0.3)',
                            color: '#fca5a5', 
                            padding: '0.875rem', 
                            marginBottom: '1.5rem', 
                            borderRadius: '0.5rem',
                            display: 'flex',
                            alignItems: 'flex-start',
                            gap: '0.5rem',
                            fontSize: '0.875rem',
                        }}
                        role="alert"
                    >
                        <AlertCircle size={18} style={{ flexShrink: 0, marginTop: '1px' }} aria-hidden="true" />
                        <span>{error}</span>
                    </div>
                )}
                
                <form onSubmit={handleSubmit}>
                    <div style={{ marginBottom: '1rem' }}>
                        <label 
                            htmlFor="email"
                            style={{ display: 'block', marginBottom: '0.5rem', fontSize: '0.875rem', fontWeight: 500 }}
                        >
                            Email
                        </label>
                        <input
                            id="email"
                            type="email"
                            className="input-field"
                            value={email}
                            onChange={(e) => setEmail(e.target.value)}
                            placeholder="Enter your email"
                            autoComplete="email"
                            autoFocus
                            disabled={loading}
                            aria-describedby={error ? 'login-error' : undefined}
                        />
                    </div>
                    <div style={{ marginBottom: '1.5rem' }}>
                        <label 
                            htmlFor="password"
                            style={{ display: 'block', marginBottom: '0.5rem', fontSize: '0.875rem', fontWeight: 500 }}
                        >
                            Password
                        </label>
                        <input
                            id="password"
                            type="password"
                            className="input-field"
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            placeholder="Enter your password"
                            autoComplete="current-password"
                            disabled={loading}
                        />
                    </div>
                    <Button 
                        type="submit" 
                        variant="primary"
                        fullWidth
                        loading={loading}
                        leftIcon={!loading && <LogIn size={18} />}
                    >
                        {loading ? 'Signing In...' : 'Sign In'}
                    </Button>
                </form>
                
                <div style={{ marginTop: '1.5rem', textAlign: 'center', fontSize: '0.875rem', color: '#94a3b8' }}>
                    <p style={{ marginBottom: '0.75rem' }}>Or sign in with SSO</p>
                    <Button 
                        type="button"
                        variant="outline"
                        fullWidth
                        disabled={loading}
                    >
                        Microsoft SSO
                    </Button>
                </div>
                
                <p style={{ 
                    textAlign: 'center', 
                    marginTop: '1.5rem', 
                    fontSize: '0.75rem', 
                    color: '#64748b' 
                }}>
                    Having trouble signing in? Contact your administrator.
                </p>
            </div>
        </div>
    );
};

export default Login;
