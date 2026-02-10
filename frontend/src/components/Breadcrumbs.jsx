import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { ChevronRight, Home } from 'lucide-react';

/**
 * Breadcrumbs component for navigation context
 * 
 * Usage:
 * <Breadcrumbs items={[{ label: 'Admin', path: '/admin' }, { label: 'Users' }]} />
 * 
 * Or auto-generate from route:
 * <Breadcrumbs />
 */

const styles = {
    container: {
        display: 'flex',
        alignItems: 'center',
        gap: '0.5rem',
        fontSize: '0.875rem',
        marginBottom: '1.5rem',
        flexWrap: 'wrap',
    },
    item: {
        display: 'flex',
        alignItems: 'center',
        gap: '0.5rem',
    },
    link: {
        color: '#94a3b8',
        textDecoration: 'none',
        display: 'flex',
        alignItems: 'center',
        gap: '0.375rem',
        transition: 'color 0.2s',
        padding: '0.25rem 0.5rem',
        borderRadius: '0.25rem',
    },
    linkHover: {
        color: '#e2e8f0',
        background: 'rgba(255, 255, 255, 0.05)',
    },
    current: {
        color: '#f8fafc',
        fontWeight: 500,
    },
    separator: {
        color: '#475569',
        display: 'flex',
        alignItems: 'center',
    },
    homeIcon: {
        marginRight: '0.125rem',
    },
};

// Route label mapping for auto-generation
const routeLabels = {
    '': 'Dashboard',
    'upload': 'Upload Data',
    'cleanse': 'Cleanse Data',
    'review': 'Review',
    'rules': 'Rules',
    'analytics': 'Analytics',
    'approve': 'Approvals',
    'admin': 'Admin',
    'users': 'Users',
    'clients': 'Clients',
    'guides': 'Guides',
};

// Routes that don't have their own page (used as parent path prefixes only)
const nonNavigableRoutes = ['admin'];

const Breadcrumbs = ({ items = null, showHome = true }) => {
    const location = useLocation();
    const [hoveredIndex, setHoveredIndex] = React.useState(null);
    
    // Auto-generate breadcrumbs from current path if items not provided
    const breadcrumbItems = React.useMemo(() => {
        if (items) return items;
        
        const pathSegments = location.pathname.split('/').filter(Boolean);
        const generatedItems = [];
        
        // Build up path progressively
        let currentPath = '';
        pathSegments.forEach((segment, index) => {
            currentPath += `/${segment}`;
            const isLast = index === pathSegments.length - 1;
            const isNonNavigable = nonNavigableRoutes.includes(segment);
            
            // Skip numeric IDs in breadcrumbs (e.g., /admin/clients/123)
            if (/^\d+$/.test(segment)) {
                generatedItems.push({
                    label: 'Details',
                    path: isLast ? null : currentPath,
                });
            } else {
                generatedItems.push({
                    label: routeLabels[segment] || segment.charAt(0).toUpperCase() + segment.slice(1),
                    // Don't make it a link if it's non-navigable or the last item
                    path: (isLast || isNonNavigable) ? null : currentPath,
                });
            }
        });
        
        return generatedItems;
    }, [items, location.pathname]);

    // Don't render if on home page with no breadcrumbs
    if (breadcrumbItems.length === 0 && location.pathname === '/') {
        return null;
    }

    return (
        <nav aria-label="Breadcrumb" style={styles.container}>
            {showHome && (
                <>
                    <Link
                        to="/"
                        style={{
                            ...styles.link,
                            ...(hoveredIndex === -1 ? styles.linkHover : {}),
                        }}
                        onMouseEnter={() => setHoveredIndex(-1)}
                        onMouseLeave={() => setHoveredIndex(null)}
                        aria-label="Home"
                    >
                        <Home size={16} style={styles.homeIcon} aria-hidden="true" />
                        <span>Home</span>
                    </Link>
                    {breadcrumbItems.length > 0 && (
                        <span style={styles.separator} aria-hidden="true">
                            <ChevronRight size={14} />
                        </span>
                    )}
                </>
            )}
            
            {breadcrumbItems.map((item, index) => (
                <span key={index} style={styles.item}>
                    {item.path ? (
                        <>
                            <Link
                                to={item.path}
                                style={{
                                    ...styles.link,
                                    ...(hoveredIndex === index ? styles.linkHover : {}),
                                }}
                                onMouseEnter={() => setHoveredIndex(index)}
                                onMouseLeave={() => setHoveredIndex(null)}
                            >
                                {item.label}
                            </Link>
                            {index < breadcrumbItems.length - 1 && (
                                <span style={styles.separator} aria-hidden="true">
                                    <ChevronRight size={14} />
                                </span>
                            )}
                        </>
                    ) : (
                        <span style={styles.current} aria-current="page">
                            {item.label}
                        </span>
                    )}
                </span>
            ))}
        </nav>
    );
};

export default Breadcrumbs;
