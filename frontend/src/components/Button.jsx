import React from 'react';
import { Loader2 } from 'lucide-react';

/**
 * Button component with consistent styling and improved hierarchy
 * 
 * Variants (visual hierarchy from strongest to weakest):
 * - 'primary' (default): Main action buttons - gradient background
 * - 'secondary': Important secondary actions - outlined style
 * - 'success': Positive/confirm actions - green gradient
 * - 'danger': Destructive actions - red gradient  
 * - 'warning': Caution actions - amber/orange
 * - 'ghost': Subtle actions - transparent with hover
 * - 'outline': Bordered but minimal - good for cancel buttons
 * - 'muted': Low emphasis - gray
 * - 'action': Table/inline actions - minimal
 * - 'action-danger': Destructive inline actions
 * - 'link': Text-only button that looks like a link
 * 
 * @param {string} variant - Button style variant
 * @param {string} size - 'xs' | 'sm' | 'md' | 'lg' (default: 'md')
 * @param {string} type - button type (default: 'button')
 * @param {function} onClick - click handler
 * @param {boolean} disabled - disabled state
 * @param {boolean} loading - loading state (shows spinner)
 * @param {boolean} fullWidth - take full container width
 * @param {React.ReactNode} leftIcon - icon before text
 * @param {React.ReactNode} rightIcon - icon after text
 * @param {React.ReactNode} children - button content
 */
const Button = ({ 
    variant = 'primary', 
    size = 'md', 
    type = 'button',
    onClick, 
    disabled = false,
    loading = false,
    fullWidth = false,
    leftIcon,
    rightIcon,
    className = '',
    children,
    title,
    'aria-label': ariaLabel,
    ...rest 
}) => {
    const isDisabled = disabled || loading;

    const baseStyles = {
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        gap: '0.5rem',
        border: 'none',
        borderRadius: '0.5rem',
        cursor: isDisabled ? 'not-allowed' : 'pointer',
        fontWeight: 600,
        transition: 'all 0.2s ease',
        opacity: isDisabled ? 0.6 : 1,
        width: fullWidth ? '100%' : undefined,
        whiteSpace: 'nowrap',
        textDecoration: 'none',
        fontFamily: 'inherit',
    };

    const sizeStyles = {
        xs: {
            padding: '0.375rem 0.625rem',
            fontSize: '0.75rem',
            borderRadius: '0.375rem',
            gap: '0.25rem',
        },
        sm: {
            padding: '0.5rem 1rem',
            fontSize: '0.875rem',
            borderRadius: '0.375rem',
            gap: '0.375rem',
        },
        md: {
            padding: '0.75rem 1.5rem',
            fontSize: '0.875rem',
        },
        lg: {
            padding: '1rem 2rem',
            fontSize: '1rem',
        },
    };

    const variantStyles = {
        primary: {
            background: 'linear-gradient(135deg, var(--primary-color), var(--secondary-color))',
            color: 'white',
        },
        secondary: {
            background: 'transparent',
            color: 'var(--primary-color)',
            border: '1px solid var(--primary-color)',
        },
        success: {
            background: 'linear-gradient(135deg, #10b981, #059669)',
            color: 'white',
        },
        danger: {
            background: 'linear-gradient(135deg, #ef4444, #dc2626)',
            color: 'white',
        },
        warning: {
            background: 'linear-gradient(135deg, #f59e0b, #d97706)',
            color: 'white',
        },
        ghost: {
            background: 'transparent',
            color: '#e2e8f0',
        },
        outline: {
            background: 'transparent',
            color: '#94a3b8',
            border: '1px solid rgba(255, 255, 255, 0.2)',
        },
        muted: {
            background: 'linear-gradient(135deg, #6b7280, #4b5563)',
            color: 'white',
        },
        action: {
            background: 'none',
            color: 'var(--primary-color)',
            padding: '0.25rem 0.5rem',
            borderRadius: '0.25rem',
            fontWeight: 500,
        },
        'action-danger': {
            background: 'none',
            color: '#ef4444',
            padding: '0.25rem 0.5rem',
            borderRadius: '0.25rem',
            fontWeight: 500,
        },
        link: {
            background: 'none',
            color: 'var(--primary-color)',
            padding: '0',
            textDecoration: 'underline',
            textUnderlineOffset: '2px',
        },
    };

    const getClassName = () => {
        const baseClasses = [];
        
        // For backward compatibility, add CSS class names
        if (size === 'sm' || size === 'xs') {
            baseClasses.push('btn-small');
        } else {
            baseClasses.push('btn');
        }
        
        if (variant === 'success') {
            baseClasses.push('btn--success');
        } else if (variant === 'danger') {
            if (size === 'sm' || size === 'xs') {
                baseClasses.push('btn-small-danger');
            } else {
                baseClasses.push('btn--danger');
            }
        } else if (variant === 'muted') {
            baseClasses.push('btn--muted');
        } else if (variant === 'action') {
            baseClasses.push('action-btn');
        } else if (variant === 'action-danger') {
            baseClasses.push('action-btn action-btn--danger');
        }
        
        if (className) {
            baseClasses.push(className);
        }
        
        return baseClasses.join(' ');
    };

    const combinedStyles = {
        ...baseStyles,
        ...sizeStyles[size] || sizeStyles.md,
        ...variantStyles[variant] || variantStyles.primary,
    };

    return (
        <button
            type={type}
            className={getClassName()}
            style={combinedStyles}
            onClick={onClick}
            disabled={isDisabled}
            title={title}
            aria-label={ariaLabel}
            aria-busy={loading}
            {...rest}
        >
            {loading ? (
                <Loader2 
                    size={size === 'xs' ? 12 : size === 'sm' ? 14 : 16} 
                    style={{ animation: 'spin 1s linear infinite' }} 
                    aria-hidden="true"
                />
            ) : leftIcon ? (
                <span style={{ display: 'flex', alignItems: 'center' }} aria-hidden="true">
                    {leftIcon}
                </span>
            ) : null}
            {children}
            {rightIcon && !loading && (
                <span style={{ display: 'flex', alignItems: 'center' }} aria-hidden="true">
                    {rightIcon}
                </span>
            )}
            <style>{`
                @keyframes spin {
                    from { transform: rotate(0deg); }
                    to { transform: rotate(360deg); }
                }
            `}</style>
        </button>
    );
};

/**
 * Button Group for related actions
 */
export const ButtonGroup = ({ children, gap = '0.5rem', style = {} }) => (
    <div style={{ display: 'flex', gap, alignItems: 'center', flexWrap: 'wrap', ...style }}>
        {children}
    </div>
);

/**
 * IconButton for icon-only buttons
 */
export const IconButton = ({ 
    icon, 
    variant = 'ghost', 
    size = 'md',
    'aria-label': ariaLabel,
    ...rest 
}) => {
    const sizeMap = {
        xs: { padding: '0.25rem', iconSize: 14 },
        sm: { padding: '0.375rem', iconSize: 16 },
        md: { padding: '0.5rem', iconSize: 18 },
        lg: { padding: '0.625rem', iconSize: 20 },
    };

    const { padding } = sizeMap[size] || sizeMap.md;

    return (
        <Button
            variant={variant}
            aria-label={ariaLabel}
            style={{ padding, minWidth: 'auto' }}
            {...rest}
        >
            {icon}
        </Button>
    );
};

export default Button;
