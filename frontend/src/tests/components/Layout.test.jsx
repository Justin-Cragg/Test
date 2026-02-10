/**
 * Tests for Layout Component
 * 
 * Tests cover:
 * - Navigation rendering
 * - User-specific navigation items
 * - Admin-specific navigation items
 * - Active route highlighting
 * - User info display
 * - Logout functionality
 */

import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { describe, it, expect, vi, beforeEach } from 'vitest';

// Mock the AuthContext
const mockLogout = vi.fn();
const mockUseAuth = vi.fn();

vi.mock('../../context/AuthContext', () => ({
    useAuth: () => mockUseAuth()
}));

// Import after mocking
import Layout from '../../components/Layout';

describe('Layout Component', () => {
    beforeEach(() => {
        vi.clearAllMocks();
    });

    /**
     * Helper to render Layout with routing context
     */
    const renderLayout = (user, initialRoute = '/') => {
        mockUseAuth.mockReturnValue({
            user,
            logout: mockLogout
        });

        return render(
            <MemoryRouter initialEntries={[initialRoute]}>
                <Routes>
                    <Route element={<Layout />}>
                        <Route path="/" element={<div>Dashboard Page</div>} />
                        <Route path="/upload" element={<div>Upload Page</div>} />
                        <Route path="/cleanse" element={<div>Cleanse Page</div>} />
                        <Route path="/review" element={<div>Review Page</div>} />
                        <Route path="/rules" element={<div>Rules Page</div>} />
                        <Route path="/analytics" element={<div>Analytics Page</div>} />
                        <Route path="/approve" element={<div>Approve Page</div>} />
                        <Route path="/admin/users" element={<div>Users Page</div>} />
                        <Route path="/admin/clients" element={<div>Clients Page</div>} />
                    </Route>
                </Routes>
            </MemoryRouter>
        );
    };

    const regularUser = {
        id: 1,
        email: 'user@example.com',
        is_staff: false
    };

    const adminUser = {
        id: 2,
        email: 'admin@example.com',
        is_staff: true
    };

    // =========================================================================
    // Basic Navigation Tests
    // =========================================================================
    
    describe('Basic Navigation', () => {
        it('renders the application title', () => {
            renderLayout(regularUser);

            expect(screen.getByText('Job Cleanser')).toBeInTheDocument();
        });

        it('renders all standard navigation items for regular users', () => {
            renderLayout(regularUser);

            expect(screen.getByText('Dashboard')).toBeInTheDocument();
            expect(screen.getByText('Upload Data')).toBeInTheDocument();
            expect(screen.getByText('Cleanse Data')).toBeInTheDocument();
            expect(screen.getByText('Review')).toBeInTheDocument();
            expect(screen.getByText('Rules')).toBeInTheDocument();
            expect(screen.getByText('Analytics')).toBeInTheDocument();
        });

        it('does not render admin navigation items for regular users', () => {
            renderLayout(regularUser);

            expect(screen.queryByText('Approvals')).not.toBeInTheDocument();
            expect(screen.queryByText('Users')).not.toBeInTheDocument();
            expect(screen.queryByText('Clients')).not.toBeInTheDocument();
        });
    });

    // =========================================================================
    // Admin Navigation Tests
    // =========================================================================
    
    describe('Admin Navigation', () => {
        it('renders admin navigation items for admin users', () => {
            renderLayout(adminUser);

            expect(screen.getByText('Approvals')).toBeInTheDocument();
            expect(screen.getByText('Users')).toBeInTheDocument();
            expect(screen.getByText('Clients')).toBeInTheDocument();
        });

        it('includes all standard items plus admin items', () => {
            renderLayout(adminUser);

            // Standard items
            expect(screen.getByText('Dashboard')).toBeInTheDocument();
            expect(screen.getByText('Upload Data')).toBeInTheDocument();
            expect(screen.getByText('Cleanse Data')).toBeInTheDocument();
            expect(screen.getByText('Review')).toBeInTheDocument();
            expect(screen.getByText('Rules')).toBeInTheDocument();
            expect(screen.getByText('Analytics')).toBeInTheDocument();

            // Admin items
            expect(screen.getByText('Approvals')).toBeInTheDocument();
            expect(screen.getByText('Users')).toBeInTheDocument();
            expect(screen.getByText('Clients')).toBeInTheDocument();
        });
    });

    // =========================================================================
    // User Information Display Tests
    // =========================================================================
    
    describe('User Information Display', () => {
        it('displays user email in sidebar', () => {
            renderLayout(regularUser);

            expect(screen.getByText('user@example.com')).toBeInTheDocument();
        });

        it('displays admin email in sidebar', () => {
            renderLayout(adminUser);

            expect(screen.getByText('admin@example.com')).toBeInTheDocument();
        });

        it('displays User label', () => {
            renderLayout(regularUser);

            expect(screen.getByText('User')).toBeInTheDocument();
        });
    });

    // =========================================================================
    // Logout Tests
    // =========================================================================
    
    describe('Logout Functionality', () => {
        it('renders Sign Out button', () => {
            renderLayout(regularUser);

            expect(screen.getByText('Sign Out')).toBeInTheDocument();
        });

        it('calls logout when Sign Out is clicked', () => {
            renderLayout(regularUser);

            fireEvent.click(screen.getByText('Sign Out'));

            expect(mockLogout).toHaveBeenCalledTimes(1);
        });
    });

    // =========================================================================
    // Content Area Tests
    // =========================================================================
    
    describe('Content Area', () => {
        it('renders child route content for Dashboard', () => {
            renderLayout(regularUser, '/');

            expect(screen.getByText('Dashboard Page')).toBeInTheDocument();
        });

        it('renders child route content for Upload', () => {
            renderLayout(regularUser, '/upload');

            expect(screen.getByText('Upload Page')).toBeInTheDocument();
        });

        it('renders child route content for Cleanse', () => {
            renderLayout(regularUser, '/cleanse');

            expect(screen.getByText('Cleanse Page')).toBeInTheDocument();
        });

        it('renders child route content for Analytics', () => {
            renderLayout(regularUser, '/analytics');

            expect(screen.getByText('Analytics Page')).toBeInTheDocument();
        });
    });

    // =========================================================================
    // Navigation Links Tests
    // =========================================================================
    
    describe('Navigation Links', () => {
        it('navigation items are links with correct hrefs', () => {
            renderLayout(regularUser);

            const dashboardLink = screen.getByText('Dashboard').closest('a');
            expect(dashboardLink).toHaveAttribute('href', '/');

            const uploadLink = screen.getByText('Upload Data').closest('a');
            expect(uploadLink).toHaveAttribute('href', '/upload');

            const cleanseLink = screen.getByText('Cleanse Data').closest('a');
            expect(cleanseLink).toHaveAttribute('href', '/cleanse');

            const reviewLink = screen.getByText('Review').closest('a');
            expect(reviewLink).toHaveAttribute('href', '/review');

            const rulesLink = screen.getByText('Rules').closest('a');
            expect(rulesLink).toHaveAttribute('href', '/rules');

            const analyticsLink = screen.getByText('Analytics').closest('a');
            expect(analyticsLink).toHaveAttribute('href', '/analytics');
        });

        it('admin navigation items have correct hrefs', () => {
            renderLayout(adminUser);

            const approveLink = screen.getByText('Approvals').closest('a');
            expect(approveLink).toHaveAttribute('href', '/approve');

            const usersLink = screen.getByText('Users').closest('a');
            expect(usersLink).toHaveAttribute('href', '/admin/users');

            const clientsLink = screen.getByText('Clients').closest('a');
            expect(clientsLink).toHaveAttribute('href', '/admin/clients');
        });
    });

    // =========================================================================
    // Edge Cases
    // =========================================================================
    
    describe('Edge Cases', () => {
        it('handles null user gracefully', () => {
            renderLayout(null);

            // Standard navigation should still render
            expect(screen.getByText('Dashboard')).toBeInTheDocument();
            // But admin items should not
            expect(screen.queryByText('Approvals')).not.toBeInTheDocument();
        });

        it('handles undefined is_staff', () => {
            const userWithNoStaff = { id: 1, email: 'test@example.com' };
            renderLayout(userWithNoStaff);

            expect(screen.queryByText('Approvals')).not.toBeInTheDocument();
        });
    });
});
