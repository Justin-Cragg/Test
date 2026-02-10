import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import RuleGroupDetailsModal from '../../components/RuleGroupDetailsModal';
import api from '../../api';

// Mock the API module
vi.mock('../../api');

describe('RuleGroupDetailsModal', () => {
    const mockGroup = {
        id: 1,
        name: 'Test Rule Group',
        description: 'This is a test rule group',
        is_active: true,
        rules: [
            {
                id: 1,
                name: 'Rule 1',
                description: 'First test rule',
                rule_type: 'STANDARD',
                is_active: true,
                action: { type: 'highlight', color: 'yellow' },
                order: 0
            },
            {
                id: 2,
                name: 'Rule 2',
                description: 'Second test rule',
                rule_type: 'AI',
                is_active: true,
                action: { type: 'delete' },
                order: 1
            },
            {
                id: 3,
                name: 'Rule 3',
                description: 'Third test rule',
                rule_type: 'STANDARD',
                is_active: false,
                action: { type: 'highlight', color: 'red' },
                order: 2
            }
        ]
    };

    it('renders modal with rule group details', async () => {
        api.get.mockResolvedValueOnce({ data: mockGroup });

        const onClose = vi.fn();
        const onSave = vi.fn();

        render(
            <RuleGroupDetailsModal
                groupId={1}
                onClose={onClose}
                onSave={onSave}
                initialDisabledRuleIds={[]}
            />
        );

        // Wait for data to load
        await waitFor(() => {
            expect(screen.getByText('Test Rule Group')).toBeInTheDocument();
        });

        expect(screen.getByText('This is a test rule group')).toBeInTheDocument();
        expect(screen.getByText('Rule 1')).toBeInTheDocument();
        expect(screen.getByText('Rule 2')).toBeInTheDocument();
        expect(screen.getByText('Rule 3')).toBeInTheDocument();
    });

    it('shows correct count of active rules', async () => {
        api.get.mockResolvedValueOnce({ data: mockGroup });

        const onClose = vi.fn();
        const onSave = vi.fn();

        render(
            <RuleGroupDetailsModal
                groupId={1}
                onClose={onClose}
                onSave={onSave}
                initialDisabledRuleIds={[]}
            />
        );

        await waitFor(() => {
            expect(screen.getByText(/2 of 2/)).toBeInTheDocument();
        });
    });

    it('allows toggling rules on and off', async () => {
        api.get.mockResolvedValueOnce({ data: mockGroup });

        const onClose = vi.fn();
        const onSave = vi.fn();

        render(
            <RuleGroupDetailsModal
                groupId={1}
                onClose={onClose}
                onSave={onSave}
                initialDisabledRuleIds={[]}
            />
        );

        await waitFor(() => {
            expect(screen.getByText('Rule 1')).toBeInTheDocument();
        });

        // Find all power buttons (toggle buttons)
        const toggleButtons = screen.getAllByRole('button', { name: /Disable for this run|Enable for this run/i });
        
        // Click the first rule's toggle button
        fireEvent.click(toggleButtons[0]);

        // Verify the count updated
        await waitFor(() => {
            expect(screen.getByText(/1 of 2/)).toBeInTheDocument();
        });
    });

    it('calls onSave with disabled rule IDs when Apply Selection is clicked', async () => {
        api.get.mockResolvedValueOnce({ data: mockGroup });

        const onClose = vi.fn();
        const onSave = vi.fn();

        render(
            <RuleGroupDetailsModal
                groupId={1}
                onClose={onClose}
                onSave={onSave}
                initialDisabledRuleIds={[2]}
            />
        );

        await waitFor(() => {
            expect(screen.getByText('Rule 1')).toBeInTheDocument();
        });

        // Click Apply Selection
        const applyButton = screen.getByText('Apply Selection');
        fireEvent.click(applyButton);

        // Verify onSave was called with the initially disabled rule
        expect(onSave).toHaveBeenCalledWith([2]);
        expect(onClose).toHaveBeenCalled();
    });

    it('calls onClose when Cancel is clicked', async () => {
        api.get.mockResolvedValueOnce({ data: mockGroup });

        const onClose = vi.fn();
        const onSave = vi.fn();

        render(
            <RuleGroupDetailsModal
                groupId={1}
                onClose={onClose}
                onSave={onSave}
                initialDisabledRuleIds={[]}
            />
        );

        await waitFor(() => {
            expect(screen.getByText('Test Rule Group')).toBeInTheDocument();
        });

        const cancelButton = screen.getByText('Cancel');
        fireEvent.click(cancelButton);

        expect(onClose).toHaveBeenCalled();
        expect(onSave).not.toHaveBeenCalled();
    });

    it('displays inactive rules as disabled', async () => {
        api.get.mockResolvedValueOnce({ data: mockGroup });

        const onClose = vi.fn();
        const onSave = vi.fn();

        render(
            <RuleGroupDetailsModal
                groupId={1}
                onClose={onClose}
                onSave={onSave}
                initialDisabledRuleIds={[]}
            />
        );

        await waitFor(() => {
            expect(screen.getByText('Rule 3')).toBeInTheDocument();
        });

        // Check that the inactive badge is shown
        expect(screen.getByText('Inactive')).toBeInTheDocument();
    });
});
