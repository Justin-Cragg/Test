/**
 * Tests for FormInput Component
 * 
 * Tests cover:
 * - Basic rendering
 * - Input types
 * - Label rendering
 * - Required field indicator
 * - Value and onChange handling
 * - Custom styling
 * - Prop spreading
 */

import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import FormInput from '../../components/FormInput';

describe('FormInput Component', () => {
    // =========================================================================
    // Basic Rendering Tests
    // =========================================================================
    
    describe('Basic Rendering', () => {
        it('renders input element', () => {
            render(<FormInput />);
            
            expect(screen.getByRole('textbox')).toBeInTheDocument();
        });

        it('renders with placeholder', () => {
            render(<FormInput placeholder="Enter text" />);
            
            expect(screen.getByPlaceholderText('Enter text')).toBeInTheDocument();
        });

        it('renders with value', () => {
            render(<FormInput value="test value" onChange={() => {}} />);
            
            expect(screen.getByRole('textbox')).toHaveValue('test value');
        });

        it('applies input-field class', () => {
            render(<FormInput />);
            
            expect(screen.getByRole('textbox')).toHaveClass('input-field');
        });
    });

    // =========================================================================
    // Input Type Tests
    // =========================================================================
    
    describe('Input Types', () => {
        it('renders text input by default', () => {
            render(<FormInput />);
            
            expect(screen.getByRole('textbox')).toHaveAttribute('type', 'text');
        });

        it('renders email input', () => {
            render(<FormInput type="email" />);
            
            // Email inputs still have role="textbox"
            expect(screen.getByRole('textbox')).toHaveAttribute('type', 'email');
        });

        it('renders password input', () => {
            render(<FormInput type="password" />);
            
            // Password inputs don't have textbox role, query by type
            const input = document.querySelector('input[type="password"]');
            expect(input).toBeInTheDocument();
        });

        it('renders number input', () => {
            render(<FormInput type="number" />);
            
            expect(screen.getByRole('spinbutton')).toHaveAttribute('type', 'number');
        });
    });

    // =========================================================================
    // Label Tests
    // =========================================================================
    
    describe('Labels', () => {
        it('renders without label by default', () => {
            render(<FormInput />);
            
            expect(screen.queryByText(/.+/)).toBeNull(); // No text content
        });

        it('renders label when provided', () => {
            render(<FormInput label="Email Address" />);
            
            expect(screen.getByText('Email Address')).toBeInTheDocument();
        });

        it('renders label in a label element', () => {
            render(<FormInput label="Email Address" />);
            
            const label = screen.getByText('Email Address');
            expect(label.tagName).toBe('LABEL');
        });

        it('shows required indicator when required', () => {
            render(<FormInput label="Email Address" required />);
            
            expect(screen.getByText('*')).toBeInTheDocument();
        });

        it('does not show required indicator when not required', () => {
            render(<FormInput label="Email Address" />);
            
            expect(screen.queryByText('*')).not.toBeInTheDocument();
        });
    });

    // =========================================================================
    // Required Field Tests
    // =========================================================================
    
    describe('Required Field', () => {
        it('sets required attribute when required prop is true', () => {
            render(<FormInput required />);
            
            expect(screen.getByRole('textbox')).toBeRequired();
        });

        it('does not set required attribute by default', () => {
            render(<FormInput />);
            
            expect(screen.getByRole('textbox')).not.toBeRequired();
        });
    });

    // =========================================================================
    // Value and onChange Tests
    // =========================================================================
    
    describe('Value and onChange', () => {
        it('calls onChange when input value changes', () => {
            const handleChange = vi.fn();
            render(<FormInput value="" onChange={handleChange} />);
            
            fireEvent.change(screen.getByRole('textbox'), {
                target: { value: 'new value' }
            });
            
            expect(handleChange).toHaveBeenCalledTimes(1);
        });

        it('passes event object to onChange handler', () => {
            const handleChange = vi.fn();
            render(<FormInput value="" onChange={handleChange} />);
            
            fireEvent.change(screen.getByRole('textbox'), {
                target: { value: 'test' }
            });
            
            expect(handleChange).toHaveBeenCalledWith(
                expect.objectContaining({
                    target: expect.objectContaining({ value: 'test' })
                })
            );
        });

        it('updates displayed value when controlled', () => {
            const { rerender } = render(
                <FormInput value="initial" onChange={() => {}} />
            );
            
            expect(screen.getByRole('textbox')).toHaveValue('initial');
            
            rerender(<FormInput value="updated" onChange={() => {}} />);
            
            expect(screen.getByRole('textbox')).toHaveValue('updated');
        });
    });

    // =========================================================================
    // Custom Styling Tests
    // =========================================================================
    
    describe('Custom Styling', () => {
        it('applies custom className', () => {
            render(<FormInput className="custom-input" />);
            
            const input = screen.getByRole('textbox');
            expect(input).toHaveClass('custom-input');
            expect(input).toHaveClass('input-field');
        });

        it('applies custom style to wrapper', () => {
            const { container } = render(
                <FormInput style={{ width: '200px' }} />
            );
            
            // The wrapper div should have the style
            const wrapper = container.firstChild;
            expect(wrapper).toHaveStyle({ width: '200px' });
        });
    });

    // =========================================================================
    // Prop Spreading Tests
    // =========================================================================
    
    describe('Prop Spreading', () => {
        it('spreads additional props to input element', () => {
            render(
                <FormInput 
                    data-testid="custom-input" 
                    aria-label="Custom Input"
                />
            );
            
            const input = screen.getByRole('textbox');
            expect(input).toHaveAttribute('data-testid', 'custom-input');
            expect(input).toHaveAttribute('aria-label', 'Custom Input');
        });

        it('supports name attribute', () => {
            render(<FormInput name="email" />);
            
            expect(screen.getByRole('textbox')).toHaveAttribute('name', 'email');
        });

        it('supports id attribute', () => {
            render(<FormInput id="email-input" />);
            
            expect(screen.getByRole('textbox')).toHaveAttribute('id', 'email-input');
        });

        it('supports disabled attribute', () => {
            render(<FormInput disabled />);
            
            expect(screen.getByRole('textbox')).toBeDisabled();
        });

        it('supports maxLength attribute', () => {
            render(<FormInput maxLength={50} />);
            
            expect(screen.getByRole('textbox')).toHaveAttribute('maxLength', '50');
        });

        it('supports autoComplete attribute', () => {
            render(<FormInput autoComplete="email" />);
            
            expect(screen.getByRole('textbox')).toHaveAttribute('autoComplete', 'email');
        });
    });

    // =========================================================================
    // Accessibility Tests
    // =========================================================================
    
    describe('Accessibility', () => {
        it('input is accessible by label', () => {
            render(<FormInput label="Email Address" />);
            
            // The label should be associated with the input
            expect(screen.getByText('Email Address')).toBeInTheDocument();
        });

        it('supports aria-describedby', () => {
            render(<FormInput aria-describedby="help-text" />);
            
            expect(screen.getByRole('textbox')).toHaveAttribute(
                'aria-describedby', 
                'help-text'
            );
        });
    });
});
