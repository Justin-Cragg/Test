/**
 * Tests for Cleanse Page - Scheme Filtering
 * 
 * Tests cover:
 * - Scheme filter dropdown rendering
 * - Scheme selection functionality
 * - API calls include scheme_ids parameter
 * - Keyboard accessibility of scheme filter
 */

import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { ClientProvider } from '../../context/ClientContext';

// Mock the API
const mockApi = {
    get: vi.fn(),
    post: vi.fn()
};

vi.mock('../../api', () => ({
    default: {
        get: (...args) => mockApi.get(...args),
        post: (...args) => mockApi.post(...args)
    }
}));

// Import after mocking
import Cleanse from '../../pages/Cleanse';

describe('Cleanse Page - Scheme Filtering', () => {
    beforeEach(() => {
        vi.clearAllMocks();
        localStorage.setItem('selectedClientId', '1');
        
        // Mock clients endpoint
        mockApi.get.mockImplementation((url) => {
            if (url.includes('/cleanser/runs/')) {
                return Promise.resolve({ data: [] });
            }
            return Promise.resolve({ data: [] });
        });
        
        // Mock preview endpoint
        mockApi.post.mockResolvedValue({
            data: {
                items_in_range: 10,
                available_items: 8,
                previously_cleansed: 2,
                available_schemes: [
                    { scheme_id: 'SCH001', scheme_name: 'Alpha Scheme', count: 5 },
                    { scheme_id: 'SCH002', scheme_name: 'Beta Scheme', count: 3 },
                    { scheme_id: 'SCH003', scheme_name: 'Gamma Scheme', count: 2 }
                ]
            }
        });
    });

    /**
     * Helper to render Cleanse page with routing context
     */
    const renderCleanse = () => {
        return render(
            <ClientProvider>
                <MemoryRouter initialEntries={['/cleanse']}>
                    <Cleanse />
                </MemoryRouter>
            </ClientProvider>
        );
    };

    // =========================================================================
    // Scheme Filter Rendering Tests
    // =========================================================================

    describe('Scheme Filter Display', () => {
        it('displays scheme filter dropdown button', async () => {
            renderCleanse();
            
            // Wait for the filter button to appear (may need to set dates first)
            await waitFor(() => {
                const filterButtons = screen.queryAllByText(/All Schemes|schemes selected/i);
                expect(filterButtons.length).toBeGreaterThan(0);
            }, { timeout: 3000 });
        });

        it('shows available schemes when dropdown is opened', async () => {
            renderCleanse();
            
            // Set dates to trigger preview
            const startDateInput = screen.getByLabelText(/start date/i);
            const endDateInput = screen.getByLabelText(/end date/i);
            
            await userEvent.type(startDateInput, '2025-11-01');
            await userEvent.type(endDateInput, '2025-11-30');
            
            // Wait for preview to load
            await waitFor(() => {
                expect(mockApi.post).toHaveBeenCalledWith(
                    '/cleanser/preview/',
                    expect.objectContaining({
                        start_date: '2025-11-01',
                        end_date: '2025-11-30'
                    })
                );
            });
            
            // Find and click the scheme filter button
            const filterButton = screen.getByText(/All Schemes/i);
            await userEvent.click(filterButton);
            
            // Check that schemes are displayed
            await waitFor(() => {
                expect(screen.getByText('Alpha Scheme')).toBeInTheDocument();
                expect(screen.getByText('Beta Scheme')).toBeInTheDocument();
                expect(screen.getByText('Gamma Scheme')).toBeInTheDocument();
            });
        });
    });

    // =========================================================================
    // Scheme Selection Tests
    // =========================================================================

    describe('Scheme Selection', () => {
        it('allows selecting a single scheme', async () => {
            renderCleanse();
            
            // Set dates
            const startDateInput = screen.getByLabelText(/start date/i);
            const endDateInput = screen.getByLabelText(/end date/i);
            await userEvent.type(startDateInput, '2025-11-01');
            await userEvent.type(endDateInput, '2025-11-30');
            
            // Wait for preview
            await waitFor(() => {
                expect(mockApi.post).toHaveBeenCalled();
            });
            
            // Open dropdown
            const filterButton = screen.getByText(/All Schemes/i);
            await userEvent.click(filterButton);
            
            // Select a scheme
            const alphaScheme = await screen.findByText('Alpha Scheme');
            await userEvent.click(alphaScheme);
            
            // Verify API is called with scheme_ids
            await waitFor(() => {
                const previewCalls = mockApi.post.mock.calls.filter(
                    call => call[0] === '/cleanser/preview/'
                );
                const lastCall = previewCalls[previewCalls.length - 1];
                expect(lastCall[1].scheme_ids).toEqual(['SCH001']);
            });
        });

        it('allows selecting multiple schemes', async () => {
            renderCleanse();
            
            // Set dates
            const startDateInput = screen.getByLabelText(/start date/i);
            const endDateInput = screen.getByLabelText(/end date/i);
            await userEvent.type(startDateInput, '2025-11-01');
            await userEvent.type(endDateInput, '2025-11-30');
            
            await waitFor(() => {
                expect(mockApi.post).toHaveBeenCalled();
            });
            
            // Open dropdown
            const filterButton = screen.getByText(/All Schemes/i);
            await userEvent.click(filterButton);
            
            // Select multiple schemes
            const alphaScheme = await screen.findByText('Alpha Scheme');
            const betaScheme = await screen.findByText('Beta Scheme');
            
            await userEvent.click(alphaScheme);
            await userEvent.click(betaScheme);
            
            // Verify API is called with multiple scheme_ids
            await waitFor(() => {
                const previewCalls = mockApi.post.mock.calls.filter(
                    call => call[0] === '/cleanser/preview/'
                );
                const lastCall = previewCalls[previewCalls.length - 1];
                expect(lastCall[1].scheme_ids).toContain('SCH001');
                expect(lastCall[1].scheme_ids).toContain('SCH002');
            });
        });

        it('allows deselecting schemes', async () => {
            renderCleanse();
            
            // Set dates
            const startDateInput = screen.getByLabelText(/start date/i);
            const endDateInput = screen.getByLabelText(/end date/i);
            await userEvent.type(startDateInput, '2025-11-01');
            await userEvent.type(endDateInput, '2025-11-30');
            
            await waitFor(() => {
                expect(mockApi.post).toHaveBeenCalled();
            });
            
            // Open dropdown
            const filterButton = screen.getByText(/All Schemes/i);
            await userEvent.click(filterButton);
            
            // Select and then deselect a scheme
            const alphaScheme = await screen.findByText('Alpha Scheme');
            await userEvent.click(alphaScheme);
            await userEvent.click(alphaScheme);
            
            // Verify API is called with empty scheme_ids
            await waitFor(() => {
                const previewCalls = mockApi.post.mock.calls.filter(
                    call => call[0] === '/cleanser/preview/'
                );
                const lastCall = previewCalls[previewCalls.length - 1];
                expect(lastCall[1].scheme_ids).toEqual([]);
            });
        });
    });

    // =========================================================================
    // API Integration Tests
    // =========================================================================

    describe('API Integration with Scheme Filters', () => {
        it('includes scheme_ids in preview API call', async () => {
            renderCleanse();
            
            const startDateInput = screen.getByLabelText(/start date/i);
            const endDateInput = screen.getByLabelText(/end date/i);
            await userEvent.type(startDateInput, '2025-11-01');
            await userEvent.type(endDateInput, '2025-11-30');
            
            await waitFor(() => {
                expect(mockApi.post).toHaveBeenCalledWith(
                    '/cleanser/preview/',
                    expect.objectContaining({
                        client_id: '1',
                        type: 'job',
                        start_date: '2025-11-01',
                        end_date: '2025-11-30',
                        scheme_ids: expect.any(Array)
                    })
                );
            });
        });

        it('includes scheme_ids in trigger API call', async () => {
            // Mock rule groups
            mockApi.get.mockImplementation((url) => {
                if (url.includes('/rules/rule-groups/')) {
                    return Promise.resolve({
                        data: [{ id: 1, name: 'Test Group', is_active: true }]
                    });
                }
                return Promise.resolve({ data: [] });
            });
            
            // Mock trigger response
            mockApi.post.mockImplementation((url, data) => {
                if (url === '/cleanser/trigger/') {
                    return Promise.resolve({
                        data: { run_id: 1, task_id: 'task-123' }
                    });
                }
                return Promise.resolve({
                    data: {
                        items_in_range: 10,
                        available_items: 8,
                        available_schemes: []
                    }
                });
            });
            
            renderCleanse();
            
            // Set dates
            const startDateInput = screen.getByLabelText(/start date/i);
            const endDateInput = screen.getByLabelText(/end date/i);
            await userEvent.type(startDateInput, '2025-11-01');
            await userEvent.type(endDateInput, '2025-11-30');
            
            await waitFor(() => {
                expect(mockApi.post).toHaveBeenCalledWith(
                    '/cleanser/preview/',
                    expect.anything()
                );
            });
            
            // Select schemes
            const filterButton = screen.getByText(/All Schemes/i);
            await userEvent.click(filterButton);
            
            const alphaScheme = await screen.findByText('Alpha Scheme');
            await userEvent.click(alphaScheme);
            
            // Trigger cleansing
            const triggerButton = screen.getByRole('button', { name: /trigger|start|run/i });
            await userEvent.click(triggerButton);
            
            // Verify trigger call includes scheme_ids
            await waitFor(() => {
                const triggerCalls = mockApi.post.mock.calls.filter(
                    call => call[0] === '/cleanser/trigger/'
                );
                expect(triggerCalls.length).toBeGreaterThan(0);
                expect(triggerCalls[0][1].scheme_ids).toContain('SCH001');
            });
        });
    });

    // =========================================================================
    // Keyboard Accessibility Tests
    // =========================================================================

    describe('Keyboard Accessibility', () => {
        it('scheme filter rows are keyboard accessible', async () => {
            renderCleanse();
            
            // Set dates
            const startDateInput = screen.getByLabelText(/start date/i);
            const endDateInput = screen.getByLabelText(/end date/i);
            await userEvent.type(startDateInput, '2025-11-01');
            await userEvent.type(endDateInput, '2025-11-30');
            
            await waitFor(() => {
                expect(mockApi.post).toHaveBeenCalled();
            });
            
            // Open dropdown
            const filterButton = screen.getByText(/All Schemes/i);
            await userEvent.click(filterButton);
            
            // Find scheme buttons
            const schemeButtons = await screen.findAllByRole('button', { name: /scheme/i });
            
            // Verify buttons are keyboard accessible (they should have button role)
            expect(schemeButtons.length).toBeGreaterThan(0);
            schemeButtons.forEach(button => {
                expect(button).toBeInTheDocument();
                expect(button.tagName).toBe('BUTTON');
            });
        });

        it('can navigate and select schemes with keyboard', async () => {
            renderCleanse();
            
            // Set dates
            const startDateInput = screen.getByLabelText(/start date/i);
            const endDateInput = screen.getByLabelText(/end date/i);
            await userEvent.type(startDateInput, '2025-11-01');
            await userEvent.type(endDateInput, '2025-11-30');
            
            await waitFor(() => {
                expect(mockApi.post).toHaveBeenCalled();
            });
            
            // Open dropdown
            const filterButton = screen.getByText(/All Schemes/i);
            await userEvent.click(filterButton);
            
            // Get first scheme button and activate with keyboard
            const schemeButtons = await screen.findAllByRole('button');
            const alphaButton = schemeButtons.find(btn => 
                btn.textContent.includes('Alpha Scheme')
            );
            
            if (alphaButton) {
                alphaButton.focus();
                fireEvent.keyDown(alphaButton, { key: 'Enter', code: 'Enter' });
                
                // Verify selection occurred
                await waitFor(() => {
                    const previewCalls = mockApi.post.mock.calls.filter(
                        call => call[0] === '/cleanser/preview/'
                    );
                    const lastCall = previewCalls[previewCalls.length - 1];
                    expect(lastCall[1].scheme_ids).toContain('SCH001');
                });
            }
        });
    });
});
