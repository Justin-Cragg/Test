import React from 'react';

/**
 * AdminPanel component for consistent form containers
 * @param {string} title - panel title
 * @param {React.ReactNode} children - panel content
 * @param {string} className - additional CSS classes
 */
const AdminPanel = ({ title, children, className = '' }) => {
    return (
        <div className={`glass-panel ${className}`} style={{ marginBottom: '2.5rem' }}>
            {title && (
                <h2 style={{ 
                    fontSize: '1.125rem', 
                    fontWeight: '600', 
                    marginBottom: '1.5rem',
                    color: 'var(--text-color)'
                }}>
                    {title}
                </h2>
            )}
            {children}
        </div>
    );
};

export default AdminPanel;
