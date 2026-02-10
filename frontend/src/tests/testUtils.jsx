/**
 * Test utilities and helper functions for React component testing
 * 
 * This module provides common test utilities, mock data, and render wrappers
 * to simplify writing tests for React components.
 */

import React from 'react';
import { render } from '@testing-library/react';
import { BrowserRouter, MemoryRouter } from 'react-router-dom';
import { vi } from 'vitest';

// ============================================================================
// Mock Data
// ============================================================================

export const mockUser = {
    id: 1,
    email: 'testuser@example.com',
    first_name: 'Test',
    last_name: 'User',
    is_staff: false,
    is_active: true,
};

export const mockAdminUser = {
    id: 2,
    email: 'admin@example.com',
    first_name: 'Admin',
    last_name: 'User',
    is_staff: true,
    is_active: true,
};

export const mockClient = {
    id: 1,
    name: 'Test Client',
    is_active: true,
    created_at: '2024-01-01T00:00:00Z',
};

export const mockScheme = {
    id: 1,
    name: 'Test Scheme',
    client: 1,
    is_active: true,
};

export const mockRule = {
    id: 1,
    name: 'Test Rule',
    client: 1,
    rule_type: 'STANDARD',
    conditions: {
        operator: 'AND',
        conditions: [
            { field: 'Job_Status', operator: 'equals', value: 'Done' }
        ]
    },
    action: { type: 'highlight', color: 'green' },
    is_active: true,
    order: 1,
};

export const mockRuleGroup = {
    id: 1,
    name: 'Test Rule Group',
    client: 1,
    is_active: true,
    is_global: false,
};

export const mockJob = {
    id: 1,
    Job_ID: 'JOB001',
    Job_Type: 'Travel',
    Job_Status: 'Done',
    client: 1,
    cleansed_status: 'pending',
};

export const mockConciergeItem = {
    id: 1,
    Item_ID: 'ITEM001',
    Category: 'Travel',
    Status: 'Completed',
    client: 1,
    cleansed_status: 'pending',
};

export const mockCleanseRun = {
    id: 1,
    client: 1,
    status: 'completed',
    total_items: 100,
    processed_items: 100,
    created_at: '2024-01-01T00:00:00Z',
};

// ============================================================================
// Mock Functions
// ============================================================================

/**
 * Create a mock API module
 */
export const createMockApi = () => ({
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
});

/**
 * Create mock auth context value
 */
export const createMockAuthContext = (overrides = {}) => ({
    user: mockUser,
    loading: false,
    login: vi.fn().mockResolvedValue(true),
    logout: vi.fn(),
    ...overrides,
});

/**
 * Create mock admin auth context value
 */
export const createMockAdminAuthContext = (overrides = {}) => ({
    user: mockAdminUser,
    loading: false,
    login: vi.fn().mockResolvedValue(true),
    logout: vi.fn(),
    ...overrides,
});

// ============================================================================
// Render Utilities
// ============================================================================

/**
 * Render a component with BrowserRouter wrapper
 * Use for most component tests that need routing context
 */
export const renderWithRouter = (ui, { route = '/' } = {}) => {
    window.history.pushState({}, 'Test page', route);
    return {
        ...render(ui, { wrapper: BrowserRouter }),
    };
};

/**
 * Render a component with MemoryRouter wrapper
 * Use when you need to control initial route or history
 */
export const renderWithMemoryRouter = (ui, { initialEntries = ['/'] } = {}) => {
    return render(
        <MemoryRouter initialEntries={initialEntries}>
            {ui}
        </MemoryRouter>
    );
};

/**
 * Create a wrapper component with AuthContext
 */
export const createAuthWrapper = (authValue) => {
    const AuthContext = React.createContext(null);
    
    return ({ children }) => (
        <AuthContext.Provider value={authValue}>
            <BrowserRouter>
                {children}
            </BrowserRouter>
        </AuthContext.Provider>
    );
};

// ============================================================================
// Wait Utilities
// ============================================================================

/**
 * Wait for a specific amount of time (use sparingly)
 */
export const wait = (ms) => new Promise(resolve => setTimeout(resolve, ms));

/**
 * Flush all pending promises
 */
export const flushPromises = () => new Promise(resolve => setImmediate(resolve));

// ============================================================================
// Test Assertions Helpers
// ============================================================================

/**
 * Check if an element has a specific CSS class
 */
export const hasClass = (element, className) => {
    return element.classList.contains(className);
};

/**
 * Get the text content of an element, trimmed
 */
export const getTextContent = (element) => {
    return element.textContent?.trim() || '';
};
