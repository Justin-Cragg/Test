import React, { useState, useCallback } from 'react';
import { CheckCircle, AlertCircle, HelpCircle } from 'lucide-react';
import Tooltip from './Tooltip';

/**
 * FormInput component with consistent styling and validation support
 * @param {string} type - input type (text, email, password, number, etc.)
 * @param {string} placeholder - placeholder text
 * @param {string} value - input value
 * @param {function} onChange - change handler
 * @param {boolean} required - required field
 * @param {string} label - optional label text
 * @param {string} className - additional CSS classes
 * @param {string} error - error message to display
 * @param {string} helperText - helper text below the input
 * @param {string} tooltip - tooltip text for the label
 * @param {function} validate - validation function (value) => error string or null
 * @param {boolean} showValidIcon - show success icon when valid
 * @param {boolean} validateOnBlur - validate on blur instead of onChange
 */
const FormInput = ({ 
    type = 'text',
    placeholder,
    value,
    onChange,
    required = false,
    label,
    className = '',
    style = {},
    error: externalError,
    helperText,
    tooltip,
    validate,
    showValidIcon = false,
    validateOnBlur = true,
    disabled = false,
    id,
    ...rest
}) => {
    const [internalError, setInternalError] = useState(null);
    const [touched, setTouched] = useState(false);
    const [focused, setFocused] = useState(false);
    
    const displayError = externalError || (touched ? internalError : null);
    const isValid = touched && !displayError && value && validate;
    
    const inputId = id || (label ? `input-${label.toLowerCase().replace(/\s+/g, '-')}` : undefined);
    const errorId = displayError ? `${inputId}-error` : undefined;
    const helperId = helperText ? `${inputId}-helper` : undefined;

    const runValidation = useCallback((val) => {
        if (validate) {
            const error = validate(val);
            setInternalError(error);
            return error;
        }
        if (required && !val) {
            const error = 'This field is required';
            setInternalError(error);
            return error;
        }
        setInternalError(null);
        return null;
    }, [validate, required]);

    const handleChange = (e) => {
        onChange(e);
        if (!validateOnBlur && touched) {
            runValidation(e.target.value);
        }
    };

    const handleBlur = (e) => {
        setTouched(true);
        setFocused(false);
        if (validateOnBlur) {
            runValidation(e.target.value);
        }
        rest.onBlur?.(e);
    };

    const handleFocus = (e) => {
        setFocused(true);
        rest.onFocus?.(e);
    };

    const getInputStyle = () => {
        let borderColor = 'var(--glass-border)';
        if (focused) {
            borderColor = displayError ? '#ef4444' : 'var(--primary-color)';
        } else if (displayError) {
            borderColor = '#ef4444';
        } else if (isValid && showValidIcon) {
            borderColor = '#10b981';
        }

        return {
            borderColor,
            paddingRight: (displayError || (isValid && showValidIcon)) ? '2.5rem' : undefined,
        };
    };

    const inputClasses = `input-field ${displayError ? 'input-field--error' : ''} ${className}`;

    return (
        <div style={{ marginBottom: '0', ...style }}>
            {label && (
                <label 
                    htmlFor={inputId}
                    style={{ 
                        display: 'flex', 
                        alignItems: 'center',
                        gap: '0.375rem',
                        marginBottom: '0.5rem',
                        fontWeight: '500',
                        color: 'var(--text-color)'
                    }}
                >
                    {label}
                    {required && <span style={{ color: '#ef4444' }} aria-hidden="true">*</span>}
                    {tooltip && (
                        <Tooltip content={tooltip} position="right">
                            <HelpCircle size={14} style={{ color: '#64748b', cursor: 'help' }} />
                        </Tooltip>
                    )}
                </label>
            )}
            <div style={{ position: 'relative' }}>
                <input
                    id={inputId}
                    type={type}
                    placeholder={placeholder}
                    value={value}
                    onChange={handleChange}
                    onBlur={handleBlur}
                    onFocus={handleFocus}
                    required={required}
                    disabled={disabled}
                    className={inputClasses}
                    style={getInputStyle()}
                    aria-invalid={displayError ? 'true' : 'false'}
                    aria-describedby={[errorId, helperId].filter(Boolean).join(' ') || undefined}
                    {...rest}
                />
                {/* Validation Icon */}
                {(displayError || (isValid && showValidIcon)) && (
                    <span style={{
                        position: 'absolute',
                        right: '0.75rem',
                        top: '50%',
                        transform: 'translateY(-50%)',
                        display: 'flex',
                        alignItems: 'center',
                        pointerEvents: 'none',
                    }}>
                        {displayError ? (
                            <AlertCircle size={18} style={{ color: '#ef4444' }} aria-hidden="true" />
                        ) : (
                            <CheckCircle size={18} style={{ color: '#10b981' }} aria-hidden="true" />
                        )}
                    </span>
                )}
            </div>
            {/* Error Message */}
            {displayError && (
                <p 
                    id={errorId}
                    role="alert"
                    style={{ 
                        color: '#ef4444', 
                        fontSize: '0.75rem', 
                        marginTop: '0.375rem',
                        marginBottom: 0,
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.25rem',
                    }}
                >
                    {displayError}
                </p>
            )}
            {/* Helper Text */}
            {helperText && !displayError && (
                <p 
                    id={helperId}
                    style={{ 
                        color: '#64748b', 
                        fontSize: '0.75rem', 
                        marginTop: '0.375rem',
                        marginBottom: 0,
                    }}
                >
                    {helperText}
                </p>
            )}
        </div>
    );
};

/**
 * Common validation functions
 */
export const validators = {
    required: (message = 'This field is required') => (value) => {
        return value && value.toString().trim() ? null : message;
    },
    email: (message = 'Please enter a valid email address') => (value) => {
        if (!value) return null;
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return emailRegex.test(value) ? null : message;
    },
    minLength: (min, message) => (value) => {
        if (!value) return null;
        return value.length >= min ? null : (message || `Must be at least ${min} characters`);
    },
    maxLength: (max, message) => (value) => {
        if (!value) return null;
        return value.length <= max ? null : (message || `Must be no more than ${max} characters`);
    },
    pattern: (regex, message = 'Invalid format') => (value) => {
        if (!value) return null;
        return regex.test(value) ? null : message;
    },
    compose: (...validators) => (value) => {
        for (const validator of validators) {
            const error = validator(value);
            if (error) return error;
        }
        return null;
    },
};

export default FormInput;
