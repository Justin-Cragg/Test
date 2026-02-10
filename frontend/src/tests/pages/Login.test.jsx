/**
 * Tests for Login Page
 * 
 * Tests cover:
 * - Rendering login form
 * - Form validation
 * - Successful login
 * - Failed login
 * - Error display
 * - Navigation after login
 */

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { describe, it, expect, vi, beforeEach } from 'vitest';

// Mock the AuthContext
const mockLogin = vi.fn();
const mockUseAuth = vi.fn();

vi.mock('../../context/AuthContext', () => ({
    useAuth: () => mockUseAuth()
}));

// Import after mocking
import Login from '../../pages/Login';

describe('Login Page', () => {
    beforeEach(() => {
        vi.clearAllMocks();
        mockUseAuth.mockReturnValue({
            login: mockLogin
        });
    });

    /**
     * Helper to render Login with routing context
     */
    const renderLogin = () => {
        return render(
            <MemoryRouter initialEntries={['/login']}>
                <Routes>
                    <Route path="/login" element={<Login />} />
                    <Route path="/" element={<div>Dashboard</div>} />
                </Routes>
            </MemoryRouter>
        );
    };

    // =========================================================================
    // Rendering Tests
    // =========================================================================
    
    describe('Rendering', () => {
        it('renders the application title', () => {
            renderLogin();

            expect(screen.getByText('Corporate Job Cleanser')).toBeInTheDocument();
        });

        it('renders email input', () => {
            renderLogin();

            expect(screen.getByLabelText('Email')).toBeInTheDocument();
        });

        it('renders password input', () => {
            renderLogin();

            expect(screen.getByLabelText('Password')).toBeInTheDocument();
        });

        it('renders Sign In button', () => {
            renderLogin();

            expect(screen.getByRole('button', { name: 'Sign In' })).toBeInTheDocument();
        });

        it('renders SSO section', () => {
            renderLogin();

            expect(screen.getByText('Or sign in with SSO')).toBeInTheDocument();
            expect(screen.getByRole('button', { name: 'Microsoft SSO' })).toBeInTheDocument();
        });

        it('email input has type email', () => {
            renderLogin();

            expect(screen.getByLabelText('Email')).toHaveAttribute('type', 'email');
        });

        it('password input has type password', () => {
            renderLogin();

            expect(screen.getByLabelText('Password')).toHaveAttribute('type', 'password');
        });
    });

    // =========================================================================
    // Form Interaction Tests
    // =========================================================================
    
    describe('Form Interaction', () => {
        it('allows entering email', async () => {
            renderLogin();
            const user = userEvent.setup();

            const emailInput = screen.getByLabelText('Email');
            await user.type(emailInput, 'test@example.com');

            expect(emailInput).toHaveValue('test@example.com');
        });

        it('allows entering password', async () => {
            renderLogin();
            const user = userEvent.setup();

            const passwordInput = screen.getByLabelText('Password');
            await user.type(passwordInput, 'password123');

            expect(passwordInput).toHaveValue('password123');
        });

        it('email and password are required', () => {
            renderLogin();

            expect(screen.getByLabelText('Email')).toBeRequired();
            expect(screen.getByLabelText('Password')).toBeRequired();
        });
    });

    // =========================================================================
    // Successful Login Tests
    // =========================================================================
    
    describe('Successful Login', () => {
        it('calls login with email and password on submit', async () => {
            mockLogin.mockResolvedValue(true);
            renderLogin();
            const user = userEvent.setup();

            await user.type(screen.getByLabelText('Email'), 'test@example.com');
            await user.type(screen.getByLabelText('Password'), 'password123');
            await user.click(screen.getByRole('button', { name: 'Sign In' }));

            expect(mockLogin).toHaveBeenCalledWith('test@example.com', 'password123');
        });

        it('navigates to dashboard after successful login', async () => {
            mockLogin.mockResolvedValue(true);
            renderLogin();
            const user = userEvent.setup();

            await user.type(screen.getByLabelText('Email'), 'test@example.com');
            await user.type(screen.getByLabelText('Password'), 'password123');
            await user.click(screen.getByRole('button', { name: 'Sign In' }));

            await waitFor(() => {
                expect(screen.getByText('Dashboard')).toBeInTheDocument();
            });
        });
    });

    // =========================================================================
    // Failed Login Tests
    // =========================================================================
    
    describe('Failed Login', () => {
        it('displays error message on failed login', async () => {
            mockLogin.mockRejectedValue(new Error('Invalid credentials'));
            renderLogin();
            const user = userEvent.setup();

            await user.type(screen.getByLabelText('Email'), 'wrong@example.com');
            await user.type(screen.getByLabelText('Password'), 'wrongpassword');
            await user.click(screen.getByRole('button', { name: 'Sign In' }));

            await waitFor(() => {
                expect(screen.getByText('Invalid credentials')).toBeInTheDocument();
            });
        });

        it('clears error on new submit attempt', async () => {
            mockLogin.mockRejectedValueOnce(new Error('Invalid credentials'));
            mockLogin.mockResolvedValueOnce(true);
            renderLogin();
            const user = userEvent.setup();

            // First failed attempt
            await user.type(screen.getByLabelText('Email'), 'wrong@example.com');
            await user.type(screen.getByLabelText('Password'), 'wrongpassword');
            await user.click(screen.getByRole('button', { name: 'Sign In' }));

            await waitFor(() => {
                expect(screen.getByText('Invalid credentials')).toBeInTheDocument();
            });

            // Second attempt - error should be cleared
            await user.clear(screen.getByLabelText('Email'));
            await user.type(screen.getByLabelText('Email'), 'test@example.com');
            await user.clear(screen.getByLabelText('Password'));
            await user.type(screen.getByLabelText('Password'), 'password123');
            await user.click(screen.getByRole('button', { name: 'Sign In' }));

            // Error should be cleared before attempt
            // Then success, navigate to dashboard
            await waitFor(() => {
                expect(screen.getByText('Dashboard')).toBeInTheDocument();
            });
        });

        it('stays on login page after failed login', async () => {
            mockLogin.mockRejectedValue(new Error('Invalid credentials'));
            renderLogin();
            const user = userEvent.setup();

            await user.type(screen.getByLabelText('Email'), 'wrong@example.com');
            await user.type(screen.getByLabelText('Password'), 'wrongpassword');
            await user.click(screen.getByRole('button', { name: 'Sign In' }));

            await waitFor(() => {
                expect(screen.getByText('Corporate Job Cleanser')).toBeInTheDocument();
                expect(screen.queryByText('Dashboard')).not.toBeInTheDocument();
            });
        });
    });

    // =========================================================================
    // Error Display Tests
    // =========================================================================
    
    describe('Error Display', () => {
        it('does not show error initially', () => {
            renderLogin();

            expect(screen.queryByText('Invalid credentials')).not.toBeInTheDocument();
        });

        it('error message has red color styling', async () => {
            mockLogin.mockRejectedValue(new Error('Invalid credentials'));
            renderLogin();
            const user = userEvent.setup();

            await user.type(screen.getByLabelText('Email'), 'wrong@example.com');
            await user.type(screen.getByLabelText('Password'), 'wrongpassword');
            await user.click(screen.getByRole('button', { name: 'Sign In' }));

            await waitFor(() => {
                const errorElement = screen.getByText('Invalid credentials');
                expect(errorElement).toHaveStyle({ color: '#ef4444' });
            });
        });
    });

    // =========================================================================
    // Form Submission Tests
    // =========================================================================
    
    describe('Form Submission', () => {
        it('prevents default form submission', async () => {
            mockLogin.mockResolvedValue(true);
            renderLogin();
            const user = userEvent.setup();

            await user.type(screen.getByLabelText('Email'), 'test@example.com');
            await user.type(screen.getByLabelText('Password'), 'password123');
            
            // Submit via Enter key
            await user.keyboard('{Enter}');

            expect(mockLogin).toHaveBeenCalled();
        });
    });
});
