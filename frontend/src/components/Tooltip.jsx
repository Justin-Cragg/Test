import React, { useState, useRef, useEffect } from 'react';
import { HelpCircle } from 'lucide-react';

/**
 * Tooltip component for contextual help and guidance
 * 
 * Usage:
 * <Tooltip content="This is help text">
 *   <button>Hover me</button>
 * </Tooltip>
 * 
 * Or with help icon:
 * <Tooltip content="Explanation of this field" showIcon />
 */

const styles = {
    wrapper: {
        display: 'inline-flex',
        alignItems: 'center',
        position: 'relative',
    },
    trigger: {
        display: 'inline-flex',
        alignItems: 'center',
        cursor: 'help',
    },
    helpIcon: {
        color: '#64748b',
        marginLeft: '0.375rem',
        cursor: 'help',
        transition: 'color 0.2s',
    },
    helpIconHover: {
        color: '#94a3b8',
    },
    tooltip: {
        position: 'absolute',
        zIndex: 1000,
        padding: '0.625rem 0.875rem',
        background: 'rgba(30, 41, 59, 0.98)',
        border: '1px solid rgba(255, 255, 255, 0.15)',
        borderRadius: '0.5rem',
        color: '#e2e8f0',
        fontSize: '0.8125rem',
        lineHeight: 1.5,
        maxWidth: '280px',
        minWidth: '150px',
        boxShadow: '0 10px 25px rgba(0, 0, 0, 0.4)',
        backdropFilter: 'blur(10px)',
        animation: 'tooltipFadeIn 0.15s ease-out',
        whiteSpace: 'normal',
        wordWrap: 'break-word',
    },
    arrow: {
        position: 'absolute',
        width: '8px',
        height: '8px',
        background: 'rgba(30, 41, 59, 0.98)',
        border: '1px solid rgba(255, 255, 255, 0.15)',
        transform: 'rotate(45deg)',
    },
};

const positions = {
    top: {
        tooltip: { bottom: '100%', left: '50%', transform: 'translateX(-50%)', marginBottom: '8px' },
        arrow: { bottom: '-5px', left: '50%', transform: 'translateX(-50%) rotate(45deg)', borderTop: 'none', borderLeft: 'none' },
    },
    bottom: {
        tooltip: { top: '100%', left: '50%', transform: 'translateX(-50%)', marginTop: '8px' },
        arrow: { top: '-5px', left: '50%', transform: 'translateX(-50%) rotate(45deg)', borderBottom: 'none', borderRight: 'none' },
    },
    left: {
        tooltip: { right: '100%', top: '50%', transform: 'translateY(-50%)', marginRight: '8px' },
        arrow: { right: '-5px', top: '50%', transform: 'translateY(-50%) rotate(45deg)', borderBottom: 'none', borderLeft: 'none' },
    },
    right: {
        tooltip: { left: '100%', top: '50%', transform: 'translateY(-50%)', marginLeft: '8px' },
        arrow: { left: '-5px', top: '50%', transform: 'translateY(-50%) rotate(45deg)', borderTop: 'none', borderRight: 'none' },
    },
};

const Tooltip = ({ 
    content, 
    children, 
    position = 'top', 
    showIcon = false,
    iconSize = 14,
    delay = 200,
}) => {
    const [isVisible, setIsVisible] = useState(false);
    const [isHovered, setIsHovered] = useState(false);
    const timeoutRef = useRef(null);
    const tooltipRef = useRef(null);

    useEffect(() => {
        return () => {
            if (timeoutRef.current) {
                clearTimeout(timeoutRef.current);
            }
        };
    }, []);

    const handleMouseEnter = () => {
        setIsHovered(true);
        timeoutRef.current = setTimeout(() => {
            setIsVisible(true);
        }, delay);
    };

    const handleMouseLeave = () => {
        setIsHovered(false);
        if (timeoutRef.current) {
            clearTimeout(timeoutRef.current);
        }
        setIsVisible(false);
    };

    const handleFocus = () => {
        setIsVisible(true);
    };

    const handleBlur = () => {
        setIsVisible(false);
    };

    const positionStyles = positions[position] || positions.top;

    const trigger = showIcon ? (
        <span style={styles.trigger}>
            {children}
            <HelpCircle 
                size={iconSize} 
                style={{ 
                    ...styles.helpIcon, 
                    ...(isHovered ? styles.helpIconHover : {}) 
                }} 
                aria-hidden="true"
            />
        </span>
    ) : (
        children
    );

    return (
        <span 
            style={styles.wrapper}
            onMouseEnter={handleMouseEnter}
            onMouseLeave={handleMouseLeave}
            onFocus={handleFocus}
            onBlur={handleBlur}
        >
            <span 
                tabIndex={0} 
                aria-describedby={isVisible ? 'tooltip' : undefined}
                style={{ display: 'inline-flex', alignItems: 'center' }}
            >
                {trigger}
            </span>
            
            {isVisible && (
                <div 
                    ref={tooltipRef}
                    role="tooltip" 
                    id="tooltip"
                    style={{ 
                        ...styles.tooltip, 
                        ...positionStyles.tooltip 
                    }}
                >
                    {content}
                    <span style={{ ...styles.arrow, ...positionStyles.arrow }} />
                </div>
            )}
            
            <style>{`
                @keyframes tooltipFadeIn {
                    from {
                        opacity: 0;
                        transform: ${position === 'top' || position === 'bottom' ? 'translateX(-50%) scale(0.95)' : 'translateY(-50%) scale(0.95)'};
                    }
                    to {
                        opacity: 1;
                        transform: ${position === 'top' || position === 'bottom' ? 'translateX(-50%) scale(1)' : 'translateY(-50%) scale(1)'};
                    }
                }
            `}</style>
        </span>
    );
};

/**
 * HelpText component for inline field descriptions
 */
export const HelpText = ({ children, style = {} }) => (
    <p style={{ 
        fontSize: '0.75rem', 
        color: '#64748b', 
        marginTop: '0.375rem',
        marginBottom: 0,
        lineHeight: 1.4,
        ...style 
    }}>
        {children}
    </p>
);

/**
 * InfoTooltip - Just the icon with tooltip (no children)
 */
export const InfoTooltip = ({ content, position = 'top', size = 14 }) => (
    <Tooltip content={content} position={position}>
        <HelpCircle 
            size={size} 
            style={{ 
                color: '#64748b', 
                cursor: 'help',
                transition: 'color 0.2s',
            }} 
        />
    </Tooltip>
);

export default Tooltip;
