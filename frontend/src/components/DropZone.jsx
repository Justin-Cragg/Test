import React, { useState, useCallback } from 'react';
import { Upload, File, X, CheckCircle, AlertCircle } from 'lucide-react';

/**
 * DropZone component for drag-and-drop file uploads
 * 
 * Usage:
 * <DropZone
 *   onFileSelect={handleFile}
 *   accept=".csv,.xlsx,.xls"
 *   maxSize={10 * 1024 * 1024}
 * />
 */

const styles = {
    container: {
        position: 'relative',
    },
    dropZone: {
        border: '2px dashed rgba(255, 255, 255, 0.2)',
        borderRadius: '0.75rem',
        padding: '2rem',
        textAlign: 'center',
        cursor: 'pointer',
        transition: 'all 0.2s ease',
        background: 'rgba(0, 0, 0, 0.1)',
    },
    dropZoneActive: {
        borderColor: 'var(--primary-color)',
        background: 'rgba(59, 130, 246, 0.1)',
        transform: 'scale(1.01)',
    },
    dropZoneHasFile: {
        borderColor: 'rgba(16, 185, 129, 0.5)',
        background: 'rgba(16, 185, 129, 0.05)',
    },
    dropZoneError: {
        borderColor: 'rgba(239, 68, 68, 0.5)',
        background: 'rgba(239, 68, 68, 0.05)',
    },
    iconContainer: {
        marginBottom: '1rem',
    },
    icon: {
        color: '#64748b',
    },
    iconActive: {
        color: 'var(--primary-color)',
    },
    title: {
        fontSize: '1rem',
        fontWeight: 600,
        color: '#e2e8f0',
        marginBottom: '0.5rem',
    },
    subtitle: {
        fontSize: '0.875rem',
        color: '#64748b',
    },
    acceptedFormats: {
        fontSize: '0.75rem',
        color: '#475569',
        marginTop: '0.75rem',
    },
    fileInfo: {
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        gap: '0.75rem',
        padding: '1rem',
        background: 'rgba(255, 255, 255, 0.05)',
        borderRadius: '0.5rem',
        marginTop: '1rem',
    },
    fileName: {
        color: '#e2e8f0',
        fontWeight: 500,
        overflow: 'hidden',
        textOverflow: 'ellipsis',
        whiteSpace: 'nowrap',
        maxWidth: '250px',
    },
    fileSize: {
        color: '#64748b',
        fontSize: '0.875rem',
    },
    removeButton: {
        background: 'rgba(239, 68, 68, 0.1)',
        border: 'none',
        color: '#ef4444',
        cursor: 'pointer',
        padding: '0.375rem',
        borderRadius: '0.375rem',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        transition: 'background 0.2s',
    },
    error: {
        color: '#ef4444',
        fontSize: '0.875rem',
        marginTop: '0.5rem',
        display: 'flex',
        alignItems: 'center',
        gap: '0.375rem',
    },
    hiddenInput: {
        position: 'absolute',
        top: 0,
        left: 0,
        width: '100%',
        height: '100%',
        opacity: 0,
        cursor: 'pointer',
    },
};

const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
};

const DropZone = ({
    onFileSelect,
    accept = '.csv,.xlsx,.xls',
    maxSize = 10 * 1024 * 1024, // 10MB default
    title = 'Drop your file here',
    subtitle = 'or click to browse',
    disabled = false,
    file = null,
    error = null,
    onClear,
}) => {
    const [isDragging, setIsDragging] = useState(false);
    const [internalError, setInternalError] = useState(null);

    const displayError = error || internalError;

    const validateFile = useCallback((file) => {
        setInternalError(null);

        // Check file size
        if (file.size > maxSize) {
            setInternalError(`File size exceeds ${formatFileSize(maxSize)}. Please choose a smaller file.`);
            return false;
        }

        // Check file type
        const acceptedTypes = accept.split(',').map(t => t.trim().toLowerCase());
        const fileExtension = '.' + file.name.split('.').pop().toLowerCase();
        
        if (!acceptedTypes.includes(fileExtension)) {
            setInternalError(`Invalid file type. Accepted formats: ${accept}`);
            return false;
        }

        return true;
    }, [accept, maxSize]);

    const handleDragOver = useCallback((e) => {
        e.preventDefault();
        e.stopPropagation();
        if (!disabled) {
            setIsDragging(true);
        }
    }, [disabled]);

    const handleDragLeave = useCallback((e) => {
        e.preventDefault();
        e.stopPropagation();
        setIsDragging(false);
    }, []);

    const handleDrop = useCallback((e) => {
        e.preventDefault();
        e.stopPropagation();
        setIsDragging(false);

        if (disabled) return;

        const droppedFile = e.dataTransfer.files[0];
        if (droppedFile && validateFile(droppedFile)) {
            onFileSelect(droppedFile);
        }
    }, [disabled, onFileSelect, validateFile]);

    const handleFileInput = useCallback((e) => {
        const selectedFile = e.target.files[0];
        if (selectedFile && validateFile(selectedFile)) {
            onFileSelect(selectedFile);
        }
        // Reset input value so same file can be selected again
        e.target.value = '';
    }, [onFileSelect, validateFile]);

    const handleClear = useCallback((e) => {
        e.stopPropagation();
        setInternalError(null);
        if (onClear) {
            onClear();
        }
    }, [onClear]);

    const getDropZoneStyle = () => {
        let style = { ...styles.dropZone };
        if (disabled) {
            style.opacity = 0.5;
            style.cursor = 'not-allowed';
        } else if (displayError) {
            style = { ...style, ...styles.dropZoneError };
        } else if (file) {
            style = { ...style, ...styles.dropZoneHasFile };
        } else if (isDragging) {
            style = { ...style, ...styles.dropZoneActive };
        }
        return style;
    };

    return (
        <div style={styles.container}>
            <div
                style={getDropZoneStyle()}
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                role="button"
                tabIndex={disabled ? -1 : 0}
                aria-label={file ? `Selected file: ${file.name}` : 'File upload area'}
                onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                        document.getElementById('dropzone-input')?.click();
                    }
                }}
            >
                <input
                    id="dropzone-input"
                    type="file"
                    accept={accept}
                    onChange={handleFileInput}
                    disabled={disabled}
                    style={styles.hiddenInput}
                    aria-hidden="true"
                />

                <div style={styles.iconContainer}>
                    {file ? (
                        <CheckCircle 
                            size={40} 
                            style={{ color: '#10b981' }} 
                            aria-hidden="true"
                        />
                    ) : (
                        <Upload 
                            size={40} 
                            style={isDragging ? styles.iconActive : styles.icon} 
                            aria-hidden="true"
                        />
                    )}
                </div>

                {file ? (
                    <div>
                        <div style={styles.title}>File selected</div>
                        <div style={styles.fileInfo}>
                            <File size={18} style={{ color: '#64748b' }} aria-hidden="true" />
                            <span style={styles.fileName}>{file.name}</span>
                            <span style={styles.fileSize}>({formatFileSize(file.size)})</span>
                            {onClear && (
                                <button
                                    onClick={handleClear}
                                    style={styles.removeButton}
                                    aria-label="Remove file"
                                    type="button"
                                >
                                    <X size={16} />
                                </button>
                            )}
                        </div>
                    </div>
                ) : (
                    <>
                        <div style={styles.title}>{title}</div>
                        <div style={styles.subtitle}>{subtitle}</div>
                        <div style={styles.acceptedFormats}>
                            Accepted formats: {accept} (Max {formatFileSize(maxSize)})
                        </div>
                    </>
                )}
            </div>

            {displayError && (
                <div style={styles.error} role="alert">
                    <AlertCircle size={14} aria-hidden="true" />
                    {displayError}
                </div>
            )}
        </div>
    );
};

export default DropZone;
