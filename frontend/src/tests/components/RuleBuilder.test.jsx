/**
 * Tests for RuleBuilder Component
 * 
 * Tests cover:
 * - Rendering condition groups
 * - Rendering single conditions
 * - Adding conditions
 * - Adding groups
 * - Deleting conditions/groups
 * - Updating field values
 * - Operator selection
 * - Nested groups
 */

import React from 'react';
import { render, screen, fireEvent, within } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import RuleBuilder from '../../components/RuleBuilder';

// Mock the constants
vi.mock('../../constants/fields', () => ({
    JOB_FIELDS: ['Job_ID', 'Job_Type', 'Job_Status', 'Client_Name'],
    CONCIERGE_FIELDS: ['Item_ID', 'Category', 'Status', 'Member_Name']
}));

describe('RuleBuilder Component', () => {
    const defaultOnChange = vi.fn();
    const defaultOnDelete = vi.fn();

    beforeEach(() => {
        vi.clearAllMocks();
    });

    // =========================================================================
    // Basic Group Rendering Tests
    // =========================================================================
    
    describe('Group Rendering', () => {
        it('renders empty condition group with default operator', () => {
            render(
                <RuleBuilder 
                    condition={{ operator: 'AND', conditions: [] }}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                />
            );

            // Should show operator dropdown
            expect(screen.getByRole('combobox')).toHaveValue('AND');
        });

        it('renders "No conditions" message for empty group', () => {
            render(
                <RuleBuilder 
                    condition={{ operator: 'AND', conditions: [] }}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                />
            );

            expect(screen.getByText(/No conditions/i)).toBeInTheDocument();
        });

        it('renders OR operator when specified', () => {
            render(
                <RuleBuilder 
                    condition={{ operator: 'OR', conditions: [] }}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                />
            );

            expect(screen.getByRole('combobox')).toHaveValue('OR');
        });

        it('renders Add Condition and Add Group buttons', () => {
            render(
                <RuleBuilder 
                    condition={{ operator: 'AND', conditions: [] }}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                />
            );

            expect(screen.getByTitle('Add Condition')).toBeInTheDocument();
            expect(screen.getByTitle('Add Group')).toBeInTheDocument();
        });

        it('does not render delete button for top-level group', () => {
            render(
                <RuleBuilder 
                    condition={{ operator: 'AND', conditions: [] }}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                    depth={0}
                />
            );

            expect(screen.queryByTitle('Delete Group')).not.toBeInTheDocument();
        });
    });

    // =========================================================================
    // Single Condition Rendering Tests
    // =========================================================================
    
    describe('Single Condition Rendering', () => {
        it('renders single condition with field input', () => {
            render(
                <RuleBuilder 
                    condition={{ field: 'Job_Status', operator: 'equals', value: 'Done' }}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                    depth={1}
                />
            );

            const inputs = screen.getAllByRole('textbox');
            expect(inputs[0]).toHaveValue('Job_Status');
        });

        it('renders condition operator dropdown', () => {
            render(
                <RuleBuilder 
                    condition={{ field: 'Job_Status', operator: 'equals', value: 'Done' }}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                    depth={1}
                />
            );

            expect(screen.getByRole('combobox')).toHaveValue('equals');
        });

        it('renders condition value input', () => {
            render(
                <RuleBuilder 
                    condition={{ field: 'Job_Status', operator: 'equals', value: 'Done' }}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                    depth={1}
                />
            );

            const inputs = screen.getAllByRole('textbox');
            expect(inputs[1]).toHaveValue('Done');
        });

        it('shows all operator options', () => {
            render(
                <RuleBuilder 
                    condition={{ field: '', operator: 'equals', value: '' }}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                    depth={1}
                />
            );

            const select = screen.getByRole('combobox');
            
            expect(within(select).getByText('Equals')).toBeInTheDocument();
            expect(within(select).getByText('Not Equals')).toBeInTheDocument();
            expect(within(select).getByText('Contains')).toBeInTheDocument();
            expect(within(select).getByText('Does Not Contain')).toBeInTheDocument();
            expect(within(select).getByText('Begins With')).toBeInTheDocument();
            expect(within(select).getByText('Ends With')).toBeInTheDocument();
            expect(within(select).getByText('Is Blank')).toBeInTheDocument();
            expect(within(select).getByText('Is Not Blank')).toBeInTheDocument();
            expect(within(select).getByText('Regex')).toBeInTheDocument();
        });

        it('hides value input for is_blank operator', () => {
            render(
                <RuleBuilder 
                    condition={{ field: 'Job_Status', operator: 'is_blank', value: '' }}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                    depth={1}
                />
            );

            // Only field input should exist, not value input
            const inputs = screen.getAllByRole('textbox');
            expect(inputs).toHaveLength(1);
        });

        it('hides value input for is_not_blank operator', () => {
            render(
                <RuleBuilder 
                    condition={{ field: 'Job_Status', operator: 'is_not_blank', value: '' }}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                    depth={1}
                />
            );

            const inputs = screen.getAllByRole('textbox');
            expect(inputs).toHaveLength(1);
        });
    });

    // =========================================================================
    // Add Condition Tests
    // =========================================================================
    
    describe('Add Condition', () => {
        it('calls onChange with new condition when Add Condition clicked', () => {
            render(
                <RuleBuilder 
                    condition={{ operator: 'AND', conditions: [] }}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                />
            );

            fireEvent.click(screen.getByTitle('Add Condition'));

            expect(defaultOnChange).toHaveBeenCalledWith({
                operator: 'AND',
                conditions: [{ field: '', operator: 'equals', value: '' }]
            });
        });

        it('appends new condition to existing conditions', () => {
            const existingCondition = {
                operator: 'AND',
                conditions: [
                    { field: 'Job_Status', operator: 'equals', value: 'Done' }
                ]
            };

            render(
                <RuleBuilder 
                    condition={existingCondition}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                />
            );

            fireEvent.click(screen.getByTitle('Add Condition'));

            expect(defaultOnChange).toHaveBeenCalledWith({
                operator: 'AND',
                conditions: [
                    { field: 'Job_Status', operator: 'equals', value: 'Done' },
                    { field: '', operator: 'equals', value: '' }
                ]
            });
        });
    });

    // =========================================================================
    // Add Group Tests
    // =========================================================================
    
    describe('Add Group', () => {
        it('calls onChange with new group when Add Group clicked', () => {
            render(
                <RuleBuilder 
                    condition={{ operator: 'AND', conditions: [] }}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                />
            );

            fireEvent.click(screen.getByTitle('Add Group'));

            expect(defaultOnChange).toHaveBeenCalledWith({
                operator: 'AND',
                conditions: [{ operator: 'AND', conditions: [] }]
            });
        });
    });

    // =========================================================================
    // Update Field Tests
    // =========================================================================
    
    describe('Update Fields', () => {
        it('calls onChange when operator is changed', () => {
            render(
                <RuleBuilder 
                    condition={{ operator: 'AND', conditions: [] }}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                />
            );

            fireEvent.change(screen.getByRole('combobox'), {
                target: { value: 'OR' }
            });

            expect(defaultOnChange).toHaveBeenCalledWith({
                operator: 'OR',
                conditions: []
            });
        });

        it('calls onChange when field name is changed in single condition', () => {
            render(
                <RuleBuilder 
                    condition={{ field: '', operator: 'equals', value: '' }}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                    depth={1}
                />
            );

            const inputs = screen.getAllByRole('textbox');
            fireEvent.change(inputs[0], {
                target: { value: 'Job_Status' }
            });

            expect(defaultOnChange).toHaveBeenCalledWith({
                field: 'Job_Status',
                operator: 'equals',
                value: ''
            });
        });

        it('calls onChange when value is changed in single condition', () => {
            render(
                <RuleBuilder 
                    condition={{ field: 'Job_Status', operator: 'equals', value: '' }}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                    depth={1}
                />
            );

            const inputs = screen.getAllByRole('textbox');
            fireEvent.change(inputs[1], {
                target: { value: 'Completed' }
            });

            expect(defaultOnChange).toHaveBeenCalledWith({
                field: 'Job_Status',
                operator: 'equals',
                value: 'Completed'
            });
        });

        it('calls onChange when condition operator is changed', () => {
            render(
                <RuleBuilder 
                    condition={{ field: 'Job_Status', operator: 'equals', value: 'Done' }}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                    depth={1}
                />
            );

            fireEvent.change(screen.getByRole('combobox'), {
                target: { value: 'contains' }
            });

            expect(defaultOnChange).toHaveBeenCalledWith({
                field: 'Job_Status',
                operator: 'contains',
                value: 'Done'
            });
        });
    });

    // =========================================================================
    // Delete Tests
    // =========================================================================
    
    describe('Delete Operations', () => {
        it('calls onDelete when delete button clicked on single condition', () => {
            render(
                <RuleBuilder 
                    condition={{ field: 'Job_Status', operator: 'equals', value: 'Done' }}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                    depth={1}
                />
            );

            const deleteButton = screen.getByRole('button');
            fireEvent.click(deleteButton);

            expect(defaultOnDelete).toHaveBeenCalledTimes(1);
        });

        it('renders delete button for nested groups', () => {
            render(
                <RuleBuilder 
                    condition={{ operator: 'AND', conditions: [] }}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                    depth={1}
                />
            );

            expect(screen.getByTitle('Delete Group')).toBeInTheDocument();
        });
    });

    // =========================================================================
    // Nested Groups Tests
    // =========================================================================
    
    describe('Nested Groups', () => {
        it('renders nested conditions', () => {
            const nestedCondition = {
                operator: 'AND',
                conditions: [
                    { field: 'Job_Status', operator: 'equals', value: 'Done' },
                    { field: 'Job_Type', operator: 'contains', value: 'Travel' }
                ]
            };

            render(
                <RuleBuilder 
                    condition={nestedCondition}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                />
            );

            // Should have field inputs for both conditions
            const inputs = screen.getAllByRole('textbox');
            expect(inputs).toHaveLength(4); // 2 fields + 2 values
        });

        it('renders nested group within group', () => {
            const nestedGroup = {
                operator: 'AND',
                conditions: [
                    {
                        operator: 'OR',
                        conditions: [
                            { field: 'Job_Status', operator: 'equals', value: 'Done' }
                        ]
                    }
                ]
            };

            render(
                <RuleBuilder 
                    condition={nestedGroup}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                />
            );

            // Should have both AND and OR selects
            const selects = screen.getAllByRole('combobox');
            expect(selects).toHaveLength(3); // AND, OR, and operator for condition
        });
    });

    // =========================================================================
    // Default Condition Tests
    // =========================================================================
    
    describe('Default Condition Handling', () => {
        it('handles undefined condition', () => {
            render(
                <RuleBuilder 
                    condition={undefined}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                />
            );

            // Should render default empty group
            expect(screen.getByRole('combobox')).toHaveValue('AND');
        });

        it('handles null condition', () => {
            render(
                <RuleBuilder 
                    condition={null}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                />
            );

            expect(screen.getByRole('combobox')).toHaveValue('AND');
        });
    });

    // =========================================================================
    // Field Datalist Tests
    // =========================================================================
    
    describe('Field Datalist', () => {
        it('renders datalist with field options', () => {
            render(
                <RuleBuilder 
                    condition={{ field: '', operator: 'equals', value: '' }}
                    onChange={defaultOnChange}
                    onDelete={defaultOnDelete}
                    depth={1}
                />
            );

            const datalist = document.getElementById('field-options');
            expect(datalist).toBeInTheDocument();
        });
    });
});
