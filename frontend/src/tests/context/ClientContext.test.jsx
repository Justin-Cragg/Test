import React from 'react';
import { render, screen, act } from '@testing-library/react';
import { ClientProvider, useClient } from '../../context/ClientContext';
import { describe, it, expect, vi, beforeEach } from 'vitest';

// Test component to consume context
const TestComponent = () => {
    const {
        selectedClientId,
        updateClient,
        datasetType,
        updateDatasetType,
        startDate,
        endDate,
        updateDateRange
    } = useClient();

    return (
        <div>
            <div data-testid="client-id">{selectedClientId}</div>
            <div data-testid="dataset-type">{datasetType}</div>
            <div data-testid="start-date">{startDate}</div>
            <div data-testid="end-date">{endDate}</div>
            <button onClick={() => updateClient('client-123')}>Set Client</button>
            <button onClick={() => updateDatasetType('concierge')}>Set Type</button>
            <button onClick={() => updateDateRange('2023-01-01', '2023-01-31')}>Set Dates</button>
        </div>
    );
};

describe('ClientContext', () => {
    beforeEach(() => {
        localStorage.clear();
        vi.clearAllMocks();
    });

    it('provides default values', () => {
        render(
            <ClientProvider>
                <TestComponent />
            </ClientProvider>
        );

        expect(screen.getByTestId('client-id').textContent).toBe('');
        expect(screen.getByTestId('dataset-type').textContent).toBe('job');
        // Dates default to current month, checking approximate existence
        expect(screen.getByTestId('start-date').textContent).toBeTruthy();
        expect(screen.getByTestId('end-date').textContent).toBeTruthy();
    });

    it('loads defaults from localStorage', () => {
        localStorage.setItem('selectedClientId', 'client-stored');
        localStorage.setItem('datasetType', 'stored-type');
        localStorage.setItem('startDate', '2022-01-01');
        localStorage.setItem('endDate', '2022-01-31');

        render(
            <ClientProvider>
                <TestComponent />
            </ClientProvider>
        );

        expect(screen.getByTestId('client-id').textContent).toBe('client-stored');
        expect(screen.getByTestId('dataset-type').textContent).toBe('stored-type');
        expect(screen.getByTestId('start-date').textContent).toBe('2022-01-01');
        expect(screen.getByTestId('end-date').textContent).toBe('2022-01-31');
    });

    it('updates state and localStorage when values change', () => {
        render(
            <ClientProvider>
                <TestComponent />
            </ClientProvider>
        );

        // Update Client
        act(() => {
            screen.getByText('Set Client').click();
        });
        expect(screen.getByTestId('client-id').textContent).toBe('client-123');
        expect(localStorage.getItem('selectedClientId')).toBe('client-123');

        // Update Type
        act(() => {
            screen.getByText('Set Type').click();
        });
        expect(screen.getByTestId('dataset-type').textContent).toBe('concierge');
        expect(localStorage.getItem('datasetType')).toBe('concierge');

        // Update Dates
        act(() => {
            screen.getByText('Set Dates').click();
        });
        expect(screen.getByTestId('start-date').textContent).toBe('2023-01-01');
        expect(screen.getByTestId('end-date').textContent).toBe('2023-01-31');
        expect(localStorage.getItem('startDate')).toBe('2023-01-01');
        expect(localStorage.getItem('endDate')).toBe('2023-01-31');
    });
});
