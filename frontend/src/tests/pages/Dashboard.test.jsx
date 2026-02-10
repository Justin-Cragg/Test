/**
 * Tests for Dashboard Page
 * 
 * Tests cover:
 * - Loading state
 * - Client list rendering
 * - Empty state
 * - Client selection
 * - Navigation after selection
 * - API error handling
 */

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { ClientProvider } from '../../context/ClientContext';

// Mock the API
const mockApi = {
    get: vi.fn()
};

vi.mock('../../api', () => ({
    default: {
        get: (...args) => mockApi.get(...args)
    }
}));

// Import after mocking
import Dashboard from '../../pages/Dashboard';

describe('Dashboard Page', () => {
    beforeEach(() => {
        vi.clearAllMocks();
        localStorage.clear();
    });

    /**
     * Helper to render Dashboard with routing context
     */
    const renderDashboard = () => {
        return render(
            <ClientProvider>
                <MemoryRouter initialEntries={['/']}>
                    <Routes>
                        <Route path="/" element={<Dashboard />} />
                        <Route path="/cleanse" element={<div>Cleanse Page</div>} />
                    </Routes>
                </MemoryRouter>
            </ClientProvider>
        );
    };

    const mockClients = [
        { id: 1, name: 'Acme Corporation' },
        { id: 2, name: 'Globex Industries' },
        { id: 3, name: 'Wayne Enterprises' }
    ];

    // =========================================================================
    // Loading State Tests
    // =========================================================================

    describe('Loading State', () => {
        it('shows loading text while fetching clients', () => {
            // Never resolve the promise to keep it in loading state
            mockApi.get.mockReturnValue(new Promise(() => { }));

            renderDashboard();

            expect(screen.getByText('Loading...')).toBeInTheDocument();
        });

        it('removes loading text after clients load', async () => {
            mockApi.get.mockResolvedValue({ data: mockClients });

            renderDashboard();

            await waitFor(() => {
                expect(screen.queryByText('Loading...')).not.toBeInTheDocument();
            });
        });
    });

    // =========================================================================
    // Header Rendering Tests
    // =========================================================================

    describe('Header Rendering', () => {
        it('displays welcome message', async () => {
            mockApi.get.mockResolvedValue({ data: mockClients });

            renderDashboard();

            await waitFor(() => {
                expect(screen.getByText('Welcome Back')).toBeInTheDocument();
            });
        });

        it('displays instruction text', async () => {
            mockApi.get.mockResolvedValue({ data: mockClients });

            renderDashboard();

            await waitFor(() => {
                expect(screen.getByText('Select a corporate client to manage.')).toBeInTheDocument();
            });
        });
    });

    // =========================================================================
    // Client List Rendering Tests
    // =========================================================================

    describe('Client List Rendering', () => {
        it('renders all clients', async () => {
            mockApi.get.mockResolvedValue({ data: mockClients });

            renderDashboard();

            await waitFor(() => {
                expect(screen.getByText('Acme Corporation')).toBeInTheDocument();
                expect(screen.getByText('Globex Industries')).toBeInTheDocument();
                expect(screen.getByText('Wayne Enterprises')).toBeInTheDocument();
            });
        });

        it('displays "Corporate Client" label for each client', async () => {
            mockApi.get.mockResolvedValue({ data: mockClients });

            renderDashboard();

            await waitFor(() => {
                const labels = screen.getAllByText('Corporate Client');
                expect(labels).toHaveLength(3);
            });
        });

        it('renders Manage Data button for each client', async () => {
            mockApi.get.mockResolvedValue({ data: mockClients });

            renderDashboard();

            await waitFor(() => {
                const buttons = screen.getAllByRole('button', { name: /Manage Data/i });
                expect(buttons).toHaveLength(3);
            });
        });
    });

    // =========================================================================
    // Empty State Tests
    // =========================================================================

    describe('Empty State', () => {
        it('shows message when no clients assigned', async () => {
            mockApi.get.mockResolvedValue({ data: [] });

            renderDashboard();

            await waitFor(() => {
                expect(screen.getByText('No clients assigned. Please contact an administrator.')).toBeInTheDocument();
            });
        });

        it('does not show empty message when clients exist', async () => {
            mockApi.get.mockResolvedValue({ data: mockClients });

            renderDashboard();

            await waitFor(() => {
                expect(screen.queryByText('No clients assigned. Please contact an administrator.')).not.toBeInTheDocument();
            });
        });
    });

    // =========================================================================
    // Client Selection Tests
    // =========================================================================

    describe('Client Selection', () => {
        it('stores selected client ID in localStorage', async () => {
            mockApi.get.mockResolvedValue({ data: mockClients });
            const user = userEvent.setup();

            renderDashboard();

            await waitFor(() => {
                expect(screen.getByText('Acme Corporation')).toBeInTheDocument();
            });

            const buttons = screen.getAllByRole('button', { name: /Manage Data/i });
            await user.click(buttons[0]);

            expect(localStorage.getItem('selectedClientId')).toBe('1');
        });

        it('navigates to cleanse page after selecting client', async () => {
            mockApi.get.mockResolvedValue({ data: mockClients });
            const user = userEvent.setup();

            renderDashboard();

            await waitFor(() => {
                expect(screen.getByText('Acme Corporation')).toBeInTheDocument();
            });

            const buttons = screen.getAllByRole('button', { name: /Manage Data/i });
            await user.click(buttons[0]);

            await waitFor(() => {
                expect(screen.getByText('Cleanse Page')).toBeInTheDocument();
            });
        });

        it('stores correct client ID for each client', async () => {
            mockApi.get.mockResolvedValue({ data: mockClients });
            const user = userEvent.setup();

            renderDashboard();

            await waitFor(() => {
                expect(screen.getByText('Globex Industries')).toBeInTheDocument();
            });

            // Click second client's button
            const buttons = screen.getAllByRole('button', { name: /Manage Data/i });
            await user.click(buttons[1]);

            expect(localStorage.getItem('selectedClientId')).toBe('2');
        });
    });

    // =========================================================================
    // API Call Tests
    // =========================================================================

    describe('API Calls', () => {
        it('calls clients API endpoint on mount', async () => {
            mockApi.get.mockResolvedValue({ data: mockClients });

            renderDashboard();

            await waitFor(() => {
                expect(mockApi.get).toHaveBeenCalledWith('/clients/');
            });
        });

        it('only calls API once', async () => {
            mockApi.get.mockResolvedValue({ data: mockClients });

            renderDashboard();

            await waitFor(() => {
                expect(screen.getByText('Acme Corporation')).toBeInTheDocument();
            });

            expect(mockApi.get).toHaveBeenCalledTimes(1);
        });
    });

    // =========================================================================
    // Error Handling Tests
    // =========================================================================

    describe('Error Handling', () => {
        it('handles API error gracefully', async () => {
            const consoleSpy = vi.spyOn(console, 'error').mockImplementation(() => { });
            mockApi.get.mockRejectedValue(new Error('Network error'));

            renderDashboard();

            await waitFor(() => {
                expect(screen.queryByText('Loading...')).not.toBeInTheDocument();
            });

            // Should still render the page structure
            expect(screen.getByText('Welcome Back')).toBeInTheDocument();

            consoleSpy.mockRestore();
        });

        it('shows empty state on API error', async () => {
            const consoleSpy = vi.spyOn(console, 'error').mockImplementation(() => { });
            mockApi.get.mockRejectedValue(new Error('Network error'));

            renderDashboard();

            await waitFor(() => {
                expect(screen.getByText('No clients assigned. Please contact an administrator.')).toBeInTheDocument();
            });

            consoleSpy.mockRestore();
        });
    });
});
