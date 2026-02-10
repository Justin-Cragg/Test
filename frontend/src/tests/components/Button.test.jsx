/**
 * Tests for Button Component
 * 
 * Tests cover:
 * - Rendering with different variants
 * - Rendering with different sizes
 * - Click handling
 * - Disabled state
 * - Custom class names
 * - Prop spreading
 */

import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import Button from '../../components/Button';

describe('Button Component', () => {
    // =========================================================================
    // Basic Rendering Tests
    // =========================================================================
    
    describe('Basic Rendering', () => {
        it('renders children correctly', () => {
            render(<Button>Click Me</Button>);
            
            expect(screen.getByRole('button')).toHaveTextContent('Click Me');
        });

        it('renders with default props', () => {
            render(<Button>Default Button</Button>);
            
            const button = screen.getByRole('button');
            expect(button).toHaveAttribute('type', 'button');
            expect(button).not.toBeDisabled();
        });

        it('renders as submit button when type is specified', () => {
            render(<Button type="submit">Submit</Button>);
            
            expect(screen.getByRole('button')).toHaveAttribute('type', 'submit');
        });
    });

    // =========================================================================
    // Variant Tests
    // =========================================================================
    
    describe('Variants', () => {
        it('renders primary variant by default', () => {
            render(<Button>Primary</Button>);
            
            const button = screen.getByRole('button');
            expect(button).toHaveClass('btn');
        });

        it('renders success variant', () => {
            render(<Button variant="success">Success</Button>);
            
            const button = screen.getByRole('button');
            expect(button).toHaveClass('btn--success');
        });

        it('renders danger variant', () => {
            render(<Button variant="danger">Danger</Button>);
            
            const button = screen.getByRole('button');
            expect(button).toHaveClass('btn--danger');
        });

        it('renders muted variant', () => {
            render(<Button variant="muted">Muted</Button>);
            
            const button = screen.getByRole('button');
            expect(button).toHaveClass('btn--muted');
        });

        it('renders action variant', () => {
            render(<Button variant="action">Action</Button>);
            
            const button = screen.getByRole('button');
            expect(button).toHaveClass('action-btn');
        });

        it('renders action-danger variant', () => {
            render(<Button variant="action-danger">Action Danger</Button>);
            
            const button = screen.getByRole('button');
            expect(button).toHaveClass('action-btn');
            expect(button).toHaveClass('action-btn--danger');
        });
    });

    // =========================================================================
    // Size Tests
    // =========================================================================
    
    describe('Sizes', () => {
        it('renders medium size by default', () => {
            render(<Button>Medium</Button>);
            
            const button = screen.getByRole('button');
            expect(button).toHaveClass('btn');
            expect(button).not.toHaveClass('btn-small');
        });

        it('renders small size', () => {
            render(<Button size="sm">Small</Button>);
            
            const button = screen.getByRole('button');
            expect(button).toHaveClass('btn-small');
        });

        it('renders small danger button correctly', () => {
            render(<Button size="sm" variant="danger">Small Danger</Button>);
            
            const button = screen.getByRole('button');
            expect(button).toHaveClass('btn-small');
            expect(button).toHaveClass('btn-small-danger');
        });
    });

    // =========================================================================
    // Interaction Tests
    // =========================================================================
    
    describe('Interactions', () => {
        it('calls onClick when clicked', () => {
            const handleClick = vi.fn();
            render(<Button onClick={handleClick}>Click Me</Button>);
            
            fireEvent.click(screen.getByRole('button'));
            
            expect(handleClick).toHaveBeenCalledTimes(1);
        });

        it('does not call onClick when disabled', () => {
            const handleClick = vi.fn();
            render(<Button onClick={handleClick} disabled>Disabled</Button>);
            
            fireEvent.click(screen.getByRole('button'));
            
            expect(handleClick).not.toHaveBeenCalled();
        });

        it('has disabled attribute when disabled prop is true', () => {
            render(<Button disabled>Disabled</Button>);
            
            expect(screen.getByRole('button')).toBeDisabled();
        });
    });

    // =========================================================================
    // Custom Class Names Tests
    // =========================================================================
    
    describe('Custom Class Names', () => {
        it('applies custom className', () => {
            render(<Button className="custom-class">Custom</Button>);
            
            const button = screen.getByRole('button');
            expect(button).toHaveClass('custom-class');
        });

        it('combines custom className with variant classes', () => {
            render(
                <Button variant="success" className="custom-class">
                    Combined
                </Button>
            );
            
            const button = screen.getByRole('button');
            expect(button).toHaveClass('btn');
            expect(button).toHaveClass('btn--success');
            expect(button).toHaveClass('custom-class');
        });
    });

    // =========================================================================
    // Prop Spreading Tests
    // =========================================================================
    
    describe('Prop Spreading', () => {
        it('spreads additional props to button element', () => {
            render(
                <Button data-testid="test-button" aria-label="Test">
                    Props
                </Button>
            );
            
            const button = screen.getByRole('button');
            expect(button).toHaveAttribute('data-testid', 'test-button');
            expect(button).toHaveAttribute('aria-label', 'Test');
        });

        it('supports id prop', () => {
            render(<Button id="my-button">ID Button</Button>);
            
            expect(screen.getByRole('button')).toHaveAttribute('id', 'my-button');
        });
    });
});
