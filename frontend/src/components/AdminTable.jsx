import React from 'react';

/**
 * AdminTable component for consistent table rendering
 * @param {Array} columns - array of column headers
 * @param {Array} data - array of data rows
 * @param {function} renderRow - function to render each row
 * @param {string} className - additional CSS classes
 */
const AdminTable = ({ columns, data, renderRow, className = '' }) => {
    return (
        <div style={{ overflowX: 'auto' }}>
            <table className={`admin-table ${className}`}>
                <thead>
                    <tr>
                        {columns.map((column, index) => (
                            <th key={index}>{column}</th>
                        ))}
                    </tr>
                </thead>
                <tbody>
                    {data && data.length > 0 ? (
                        data.map((row, index) => renderRow(row, index))
                    ) : (
                        <tr>
                            <td colSpan={columns.length} style={{ textAlign: 'center', padding: '2rem', color: 'rgba(255, 255, 255, 0.5)' }}>
                                No data available
                            </td>
                        </tr>
                    )}
                </tbody>
            </table>
        </div>
    );
};

export default AdminTable;
