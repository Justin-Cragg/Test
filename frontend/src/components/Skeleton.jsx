import React from 'react';

/**
 * Skeleton loading components for better perceived performance
 */

const baseSkeletonStyle = {
    background: 'linear-gradient(90deg, rgba(255,255,255,0.05) 0%, rgba(255,255,255,0.1) 50%, rgba(255,255,255,0.05) 100%)',
    backgroundSize: '200% 100%',
    animation: 'shimmer 1.5s infinite',
    borderRadius: '0.375rem',
};

// Add shimmer animation via CSS
const ShimmerStyle = () => (
    <style>{`
        @keyframes shimmer {
            0% { background-position: 200% 0; }
            100% { background-position: -200% 0; }
        }
    `}</style>
);

/**
 * Basic skeleton box
 */
export const Skeleton = ({ 
    width = '100%', 
    height = '1rem', 
    borderRadius = '0.375rem',
    style = {},
    className = '',
}) => (
    <>
        <ShimmerStyle />
        <div 
            className={className}
            style={{ 
                ...baseSkeletonStyle, 
                width, 
                height, 
                borderRadius,
                ...style 
            }}
            aria-hidden="true"
        />
    </>
);

/**
 * Text skeleton with variable lines
 */
export const SkeletonText = ({ lines = 3, gap = '0.5rem' }) => (
    <div style={{ display: 'flex', flexDirection: 'column', gap }}>
        <ShimmerStyle />
        {Array.from({ length: lines }).map((_, index) => (
            <Skeleton 
                key={index} 
                width={index === lines - 1 ? '60%' : '100%'} 
                height="0.875rem" 
            />
        ))}
    </div>
);

/**
 * Avatar skeleton
 */
export const SkeletonAvatar = ({ size = '2.5rem' }) => (
    <Skeleton width={size} height={size} borderRadius="50%" />
);

/**
 * Button skeleton
 */
export const SkeletonButton = ({ width = '6rem', height = '2.5rem' }) => (
    <Skeleton width={width} height={height} borderRadius="0.5rem" />
);

/**
 * Card skeleton
 */
export const SkeletonCard = ({ height = '200px' }) => (
    <div 
        className="glass-panel" 
        style={{ padding: '1.5rem', height }}
        aria-hidden="true"
    >
        <ShimmerStyle />
        <div style={{ display: 'flex', alignItems: 'center', marginBottom: '1rem' }}>
            <SkeletonAvatar />
            <div style={{ marginLeft: '1rem', flex: 1 }}>
                <Skeleton width="60%" height="1rem" style={{ marginBottom: '0.5rem' }} />
                <Skeleton width="40%" height="0.75rem" />
            </div>
        </div>
        <SkeletonText lines={2} />
        <div style={{ marginTop: 'auto', paddingTop: '1rem' }}>
            <SkeletonButton width="100%" />
        </div>
    </div>
);

/**
 * Table row skeleton
 */
export const SkeletonTableRow = ({ columns = 4 }) => (
    <tr aria-hidden="true">
        <ShimmerStyle />
        {Array.from({ length: columns }).map((_, index) => (
            <td key={index} style={{ padding: '0.75rem 1rem' }}>
                <Skeleton 
                    width={index === 0 ? '80%' : index === columns - 1 ? '60%' : '70%'} 
                    height="1rem" 
                />
            </td>
        ))}
    </tr>
);

/**
 * Table skeleton with multiple rows
 */
export const SkeletonTable = ({ 
    rows = 5, 
    columns = 4, 
    showHeader = true,
    columnHeaders = [],
}) => (
    <table className="admin-table" aria-hidden="true" aria-label="Loading...">
        <ShimmerStyle />
        {showHeader && (
            <thead>
                <tr>
                    {columnHeaders.length > 0 
                        ? columnHeaders.map((header, index) => (
                            <th key={index}>{header}</th>
                        ))
                        : Array.from({ length: columns }).map((_, index) => (
                            <th key={index}>
                                <Skeleton width="60%" height="0.875rem" />
                            </th>
                        ))
                    }
                </tr>
            </thead>
        )}
        <tbody>
            {Array.from({ length: rows }).map((_, index) => (
                <SkeletonTableRow key={index} columns={columns} />
            ))}
        </tbody>
    </table>
);

/**
 * Form skeleton
 */
export const SkeletonForm = ({ fields = 3 }) => (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
        <ShimmerStyle />
        {Array.from({ length: fields }).map((_, index) => (
            <div key={index}>
                <Skeleton width="30%" height="0.875rem" style={{ marginBottom: '0.5rem' }} />
                <Skeleton width="100%" height="2.75rem" />
            </div>
        ))}
        <div style={{ display: 'flex', gap: '0.75rem', marginTop: '0.5rem' }}>
            <SkeletonButton width="8rem" />
            <SkeletonButton width="6rem" />
        </div>
    </div>
);

/**
 * Dashboard stats skeleton
 */
export const SkeletonStats = ({ count = 4 }) => (
    <div style={{ 
        display: 'grid', 
        gridTemplateColumns: `repeat(auto-fit, minmax(200px, 1fr))`, 
        gap: '1rem' 
    }}>
        <ShimmerStyle />
        {Array.from({ length: count }).map((_, index) => (
            <div 
                key={index} 
                className="glass-panel" 
                style={{ padding: '1.25rem' }}
                aria-hidden="true"
            >
                <Skeleton width="40%" height="0.75rem" style={{ marginBottom: '0.75rem' }} />
                <Skeleton width="60%" height="1.75rem" />
            </div>
        ))}
    </div>
);

/**
 * Page loading skeleton
 */
export const SkeletonPage = () => (
    <div aria-hidden="true" aria-label="Loading page...">
        <ShimmerStyle />
        <Skeleton width="200px" height="2rem" style={{ marginBottom: '0.5rem' }} />
        <Skeleton width="300px" height="1rem" style={{ marginBottom: '2rem' }} />
        <SkeletonStats count={4} />
        <div style={{ marginTop: '2rem' }}>
            <SkeletonTable rows={5} columns={5} />
        </div>
    </div>
);

/**
 * Client card grid skeleton (for Dashboard)
 */
export const SkeletonClientGrid = ({ count = 4 }) => (
    <div style={{ 
        display: 'grid', 
        gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', 
        gap: '1.5rem' 
    }}>
        <ShimmerStyle />
        {Array.from({ length: count }).map((_, index) => (
            <SkeletonCard key={index} height="180px" />
        ))}
    </div>
);

export default {
    Skeleton,
    SkeletonText,
    SkeletonAvatar,
    SkeletonButton,
    SkeletonCard,
    SkeletonTableRow,
    SkeletonTable,
    SkeletonForm,
    SkeletonStats,
    SkeletonPage,
    SkeletonClientGrid,
};
