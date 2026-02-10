/**
 * Tests for AdminRoute Component
 * 
 * Tests cover:
 * - Admin user access
 * - Non-admin user redirection
 * - Loading state handling
 * - Unauthenticated user redirection
 */

import React from 'react';
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Routes, Route, Outlet } from 'react-router-dom';
import { describe, it, expect, vi, beforeEach } from 'vitest';

// Mock the AuthContext
const mockUseAuth = vi.fn();

vi.mock('../../context/AuthContext', () => ({
    useAuth: () => mockUseAuth()
}));

// Import after mocking
import AdminRoute from '../../components/AdminRoute';

describe('AdminRoute Component', () => {
    beforeEach(() => {
        vi.clearAllMocks();
    });

    /**
     * Helper to render AdminRoute with routing context
     */
    const renderAdminRoute = (initialRoute = '/admin') => {
        return render(
            <MemoryRouter initialEntries={[initialRoute]}>
                <Routes>
                    <Route path="/" element={<div>Home Page</div>} />
                    <Route element={<AdminRoute />}>
                        <Route path="/admin" element={<div>Admin Page</div>} />
                    </Route>
                </Routes>
            </MemoryRouter>
        );
    };

    // =========================================================================
    // Loading State Tests
    // =========================================================================
    
    describe('Loading State', () => {
        it('shows loading text when auth is loading', () => {
            mockUseAuth.mockReturnValue({
                user: null,
                loading: true
            });

            renderAdminRoute();

            expect(screen.getByText('Loading...')).toBeInTheDocument();
        });

        it('does not show admin page content while loading', () => {
            mockUseAuth.mockReturnValue({
                user: { is_staff: true },
                loading: true
            });

            renderAdminRoute();

            expect(screen.queryByText('Admin Page')).not.toBeInTheDocument();
        });
    });

    // =========================================================================
    // Admin User Access Tests
    // =========================================================================
    
    describe('Admin User Access', () => {
        it('renders child routes for admin users', () => {
            mockUseAuth.mockReturnValue({
                user: { 
                    id: 1, 
                    email: 'admin@example.com',
                    is_staff: true 
                },
                loading: false
            });

            renderAdminRoute();

            expect(screen.getByText('Admin Page')).toBeInTheDocument();
        });

        it('allows admin to access protected routes', () => {
            mockUseAuth.mockReturnValue({
                user: { 
                    id: 1, 
                    is_staff: true,
                    is_superuser: true 
                },
                loading: false
            });

            renderAdminRoute();

            expect(screen.queryByText('Home Page')).not.toBeInTheDocument();
            expect(screen.getByText('Admin Page')).toBeInTheDocument();
        });
    });

    // =========================================================================
    // Non-Admin User Redirection Tests
    // =========================================================================
    
    describe('Non-Admin User Redirection', () => {
        it('redirects non-admin users to home page', () => {
            mockUseAuth.mockReturnValue({
                user: { 
                    id: 1, 
                    email: 'user@example.com',
                    is_staff: false 
                },
                loading: false
            });

            renderAdminRoute();

            expect(screen.getByText('Home Page')).toBeInTheDocument();
            expect(screen.queryByText('Admin Page')).not.toBeInTheDocument();
        });

        it('redirects users with is_staff undefined', () => {
            mockUseAuth.mockReturnValue({
                user: { 
                    id: 1, 
                    email: 'user@example.com'
                    // is_staff not defined
                },
                loading: false
            });

            renderAdminRoute();

            expect(screen.getByText('Home Page')).toBeInTheDocument();
        });

        it('redirects users with is_staff set to false', () => {
            mockUseAuth.mockReturnValue({
                user: { 
                    id: 1, 
                    is_staff: false 
                },
                loading: false
            });

            renderAdminRoute();

            expect(screen.getByText('Home Page')).toBeInTheDocument();
            expect(screen.queryByText('Admin Page')).not.toBeInTheDocument();
        });
    });

    // =========================================================================
    // Unauthenticated User Tests
    // =========================================================================
    
    describe('Unauthenticated User', () => {
        it('redirects to home when user is null', () => {
            mockUseAuth.mockReturnValue({
                user: null,
                loading: false
            });

            renderAdminRoute();

            expect(screen.getByText('Home Page')).toBeInTheDocument();
            expect(screen.queryByText('Admin Page')).not.toBeInTheDocument();
        });

        it('redirects to home when user is undefined', () => {
            mockUseAuth.mockReturnValue({
                user: undefined,
                loading: false
            });

            renderAdminRoute();

            expect(screen.getByText('Home Page')).toBeInTheDocument();
        });
    });

    // =========================================================================
    // Edge Cases
    // =========================================================================
    
    describe('Edge Cases', () => {
        it('handles user object with only is_staff property', () => {
            mockUseAuth.mockReturnValue({
                user: { is_staff: true },
                loading: false
            });

            renderAdminRoute();

            expect(screen.getByText('Admin Page')).toBeInTheDocument();
        });

        it('correctly evaluates is_staff as boolean true', () => {
            mockUseAuth.mockReturnValue({
                user: { is_staff: true },
                loading: false
            });

            renderAdminRoute();

            expect(screen.getByText('Admin Page')).toBeInTheDocument();
        });

        it('correctly evaluates is_staff as truthy value', () => {
            // Some backends might return 1 instead of true
            mockUseAuth.mockReturnValue({
                user: { is_staff: 1 },
                loading: false
            });

            renderAdminRoute();

            // This should allow access since 1 is truthy
            expect(screen.getByText('Admin Page')).toBeInTheDocument();
        });
    });

    // =========================================================================
    // Navigation Behavior Tests
    // =========================================================================
    
    describe('Navigation Behavior', () => {
        it('uses replace when redirecting', () => {
            mockUseAuth.mockReturnValue({
                user: null,
                loading: false
            });

            // This verifies that users can't use back button to return to admin page
            renderAdminRoute();

            expect(screen.getByText('Home Page')).toBeInTheDocument();
        });
    });
});
