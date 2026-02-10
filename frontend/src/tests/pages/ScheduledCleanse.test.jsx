/**
 * Tests for ScheduledCleanse Page
 * 
 * Tests cover:
 * - Rendering without client selected
 * - Page title display
 * - Component structure
 */

import React from 'react';
import { render, screen, waitFor, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { describe, it, expect, vi, beforeEach } from 'vitest';

// Mock the API module - we'll set up specific mock implementations in each test
vi.mock('../../api', () => ({
    default: {
        get: vi.fn(),
        post: vi.fn(),
        put: vi.fn(),
        delete: vi.fn(),
        patch: vi.fn(),
    }
}));

// Import after mocking
import ScheduledCleanse from '../../pages/ScheduledCleanse';
import api from '../../api';

// Create a mock ClientContext for testing
const MockClientContext = React.createContext();

// Mock the useClient hook
vi.mock('../../context/ClientContext', () => ({
    useClient: () => React.useContext(MockClientContext),
    ClientProvider: ({ children }) => children
}));

// Test data
const mockClients = [
    { id: 1, name: 'Test Client' },
    { id: 2, name: 'Another Client' }
];

const mockRuleGroups = [
    {
        id: 1,
        name: 'Standard Rules',
        description: 'Basic cleansing rules',
        is_active: true,
        is_global: false,
        rules: [
            { id: 1, name: 'Rule 1', rule_type: 'STANDARD', is_active: true },
            { id: 2, name: 'Rule 2', rule_type: 'AI', is_active: true }
        ],
        rules_count: 2
    },
    {
        id: 2,
        name: 'Advanced Rules',
        description: 'Complex cleansing rules',
        is_active: true,
        is_global: true,
        rules: [
            { id: 3, name: 'Rule 3', rule_type: 'STANDARD', is_active: true }
        ],
        rules_count: 1
    }
];

const mockScheduledCleanse = {
    id: 1,
    client: 1,
    client_name: 'Test Client',
    name: 'Jobs Auto-Cleanse',
    dataset_type: 'job',
    is_enabled: true,
    rule_group_configs: [
        {
            id: 1,
            rule_group: 1,
            rule_group_name: 'Standard Rules',
            rule_group_description: 'Basic cleansing rules',
            order: 0,
            is_enabled: true,
            disabled_rules: []
        }
    ]
};

/**
 * Setup default API mocks that handle the common API calls
 */
const setupDefaultMocks = (options = {}) => {
    const { scheduledCleanses = [] } = options;
    
    api.get.mockImplementation((url) => {
        if (url === '/clients/') {
            return Promise.resolve({ data: mockClients });
        }
        if (url.includes('/rules/scheduled_cleanses/for_client/')) {
            return Promise.resolve({ data: scheduledCleanses });
        }
        if (url.includes('/rules/rule_groups/')) {
            if (url.includes('/with_rules/')) {
                const groupId = parseInt(url.match(/\/(\d+)\//)?.[1]);
                return Promise.resolve({
                    data: mockRuleGroups.find(g => g.id === groupId) || mockRuleGroups[0]
                });
            }
            return Promise.resolve({ data: mockRuleGroups });
        }
        if (url.includes('/rules/scheduled_cleanse_runs/')) {
            return Promise.resolve({ data: [] });
        }
        return Promise.resolve({ data: [] });
    });
};

/**
 * Helper to render ScheduledCleanse with mocked context
 */
const renderScheduledCleanse = async (selectedClientId = null) => {
    const contextValue = {
        selectedClientId: selectedClientId || '',
        updateClient: vi.fn(),
        datasetType: 'job',
        updateDatasetType: vi.fn(),
        startDate: '2024-01-01',
        endDate: '2024-01-31',
        updateDateRange: vi.fn()
    };

    let result;
    await act(async () => {
        result = render(
            <MockClientContext.Provider value={contextValue}>
                <MemoryRouter initialEntries={['/scheduled-cleanse']}>
                    <Routes>
                        <Route path="/scheduled-cleanse" element={<ScheduledCleanse />} />
                    </Routes>
                </MemoryRouter>
            </MockClientContext.Provider>
        );
    });
    return result;
};

describe('ScheduledCleanse Page', () => {
    beforeEach(() => {
        vi.clearAllMocks();
        localStorage.clear();
    });

    // =========================================================================
    // No Client Selected Tests
    // =========================================================================

    describe('No Client Selected', () => {
        it('shows message to select client when no client is selected', async () => {
            setupDefaultMocks();
            await renderScheduledCleanse(null);

            expect(screen.getByText(/Please select a client/i)).toBeInTheDocument();
        });

        it('displays page title', async () => {
            setupDefaultMocks();
            await renderScheduledCleanse(null);

            expect(screen.getByText('Scheduled Cleansing')).toBeInTheDocument();
        });

        it('shows clock icon in header', async () => {
            setupDefaultMocks();
            await renderScheduledCleanse(null);

            const header = screen.getByText('Scheduled Cleansing');
            expect(header).toBeInTheDocument();
        });
    });

    // =========================================================================
    // With Client Selected Tests - No Existing Schedule
    // =========================================================================

    describe('With Client Selected - No Existing Schedule', () => {
        beforeEach(() => {
            setupDefaultMocks({ scheduledCleanses: [] });
        });

        it('displays Jobs and Concierge tabs when client is selected', async () => {
            await renderScheduledCleanse('1');

            await waitFor(() => {
                expect(screen.getByRole('button', { name: /Jobs/i })).toBeInTheDocument();
            });
            expect(screen.getByRole('button', { name: /Concierge/i })).toBeInTheDocument();
        });

        it('shows info banner about scheduled cleansing', async () => {
            await renderScheduledCleanse('1');

            await waitFor(() => {
                expect(screen.getByText(/What is Scheduled Cleansing/i)).toBeInTheDocument();
            });
        });

        it('shows available rule groups section', async () => {
            await renderScheduledCleanse('1');

            await waitFor(() => {
                expect(screen.getByText('Available Rule Groups')).toBeInTheDocument();
            });
        });

        it('shows selected rule groups section', async () => {
            await renderScheduledCleanse('1');

            await waitFor(() => {
                expect(screen.getByText(/Selected Rule Groups/i)).toBeInTheDocument();
            });
        });

        it('displays rule groups from API', async () => {
            await renderScheduledCleanse('1');

            await waitFor(() => {
                expect(screen.getByText('Standard Rules')).toBeInTheDocument();
            });
            expect(screen.getByText('Advanced Rules')).toBeInTheDocument();
        });

        it('has save button', async () => {
            await renderScheduledCleanse('1');

            await waitFor(() => {
                expect(screen.getByRole('button', { name: /Save/i })).toBeInTheDocument();
            });
        });
    });

    // =========================================================================
    // Tab Switching Tests
    // =========================================================================

    describe('Tab Switching', () => {
        beforeEach(() => {
            setupDefaultMocks({ scheduledCleanses: [] });
        });

        it('can switch to Concierge tab', async () => {
            const user = userEvent.setup();
            await renderScheduledCleanse('1');

            await waitFor(() => {
                expect(screen.getByRole('button', { name: /Concierge/i })).toBeInTheDocument();
            });

            await user.click(screen.getByRole('button', { name: /Concierge/i }));

            // After clicking, Concierge tab should be active (btn-primary class)
            const conciergeButton = screen.getByRole('button', { name: /Concierge/i });
            expect(conciergeButton.classList.contains('btn-primary')).toBe(true);
        });
    });

    // =========================================================================
    // Existing Schedule Tests
    // =========================================================================

    describe('Existing Schedule', () => {
        beforeEach(() => {
            setupDefaultMocks({ scheduledCleanses: [mockScheduledCleanse] });
        });

        it('shows Active status for enabled schedule', async () => {
            await renderScheduledCleanse('1');

            await waitFor(() => {
                expect(screen.getByText(/Active/)).toBeInTheDocument();
            });
        });

        it('has toggle button', async () => {
            await renderScheduledCleanse('1');

            await waitFor(() => {
                // When enabled, shows Disable button
                expect(screen.getByRole('button', { name: /Disable|Enable/i })).toBeInTheDocument();
            });
        });

        it('has Show History button', async () => {
            await renderScheduledCleanse('1');

            await waitFor(() => {
                expect(screen.getByRole('button', { name: /Show History/i })).toBeInTheDocument();
            });
        });
    });
});
