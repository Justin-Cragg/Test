import React, { useMemo, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { ArrowLeft, ArrowRight, Clock, BookOpen } from 'lucide-react';
import { getGuideById, guides, categories } from './guidesData';
import GuideContentRenderer from './GuideContentRenderer';

const styles = {
    wrapper: {
        maxWidth: '820px',
    },
    backLink: {
        display: 'inline-flex',
        alignItems: 'center',
        gap: '0.4rem',
        color: '#94a3b8',
        textDecoration: 'none',
        fontSize: '0.875rem',
        marginBottom: '1.5rem',
        transition: 'color 0.2s',
    },
    header: {
        marginBottom: '2rem',
    },
    categoryBadge: {
        display: 'inline-block',
        padding: '0.25rem 0.75rem',
        borderRadius: '999px',
        fontSize: '0.75rem',
        fontWeight: 600,
        background: 'rgba(59, 130, 246, 0.15)',
        color: '#60a5fa',
        marginBottom: '0.75rem',
        letterSpacing: '0.02em',
    },
    title: {
        fontSize: '2rem',
        fontWeight: 700,
        color: '#f1f5f9',
        marginBottom: '0.5rem',
        lineHeight: 1.3,
    },
    meta: {
        display: 'flex',
        alignItems: 'center',
        gap: '1rem',
        color: '#64748b',
        fontSize: '0.85rem',
    },
    metaItem: {
        display: 'flex',
        alignItems: 'center',
        gap: '0.35rem',
    },
    contentPanel: {
        background: 'rgba(30, 41, 59, 0.4)',
        border: '1px solid var(--glass-border)',
        borderRadius: '0.75rem',
        padding: '2rem',
        marginBottom: '2rem',
    },
    navFooter: {
        display: 'flex',
        justifyContent: 'space-between',
        gap: '1rem',
        flexWrap: 'wrap',
    },
    navCard: {
        flex: '1 1 45%',
        background: 'rgba(30, 41, 59, 0.5)',
        border: '1px solid var(--glass-border)',
        borderRadius: '0.75rem',
        padding: '1rem 1.25rem',
        textDecoration: 'none',
        color: 'inherit',
        transition: 'all 0.2s',
    },
    navCardHover: {
        border: '1px solid rgba(59, 130, 246, 0.4)',
        background: 'rgba(30, 41, 59, 0.7)',
    },
    navLabel: {
        fontSize: '0.75rem',
        color: '#64748b',
        marginBottom: '0.25rem',
        display: 'flex',
        alignItems: 'center',
        gap: '0.35rem',
    },
    navTitle: {
        fontSize: '0.95rem',
        fontWeight: 600,
        color: '#e2e8f0',
    },
    notFound: {
        textAlign: 'center',
        padding: '4rem 1rem',
        color: '#64748b',
    },
};

const GuideDetail = () => {
    const { guideId } = useParams();
    const guide = useMemo(() => getGuideById(guideId), [guideId]);

    const [hoveredNav, setHoveredNav] = useState(null);

    // Determine previous / next guide for navigation
    const { prevGuide, nextGuide, category } = useMemo(() => {
        if (!guide) return {};
        const idx = guides.findIndex((g) => g.id === guide.id);
        return {
            prevGuide: idx > 0 ? guides[idx - 1] : null,
            nextGuide: idx < guides.length - 1 ? guides[idx + 1] : null,
            category: categories.find((c) => c.id === guide.categoryId),
        };
    }, [guide]);

    if (!guide) {
        return (
            <div style={styles.notFound}>
                <BookOpen size={48} color="#475569" aria-hidden="true" />
                <h2 style={{ color: '#e2e8f0', marginTop: '1rem' }}>Guide not found</h2>
                <p>The guide you're looking for doesn't exist or may have been moved.</p>
                <Link to="/guides" className="btn" style={{ marginTop: '1rem', display: 'inline-block' }}>
                    Back to Guides
                </Link>
            </div>
        );
    }

    return (
        <div style={styles.wrapper}>
            {/* Back link */}
            <Link to="/guides" style={styles.backLink}>
                <ArrowLeft size={16} aria-hidden="true" />
                Back to all guides
            </Link>

            {/* Header */}
            <header style={styles.header}>
                {category && <span style={styles.categoryBadge}>{category.title}</span>}
                <h1 style={styles.title}>{guide.title}</h1>
                <div style={styles.meta}>
                    {guide.estimatedTime && (
                        <span style={styles.metaItem}>
                            <Clock size={14} aria-hidden="true" />
                            {guide.estimatedTime} read
                        </span>
                    )}
                </div>
            </header>

            {/* Content */}
            <div style={styles.contentPanel}>
                <GuideContentRenderer blocks={guide.content} />
            </div>

            {/* Prev / Next navigation */}
            <div style={styles.navFooter}>
                {prevGuide ? (
                    <Link
                        to={`/guides/${prevGuide.id}`}
                        style={{
                            ...styles.navCard,
                            ...(hoveredNav === 'prev' ? styles.navCardHover : {}),
                        }}
                        onMouseEnter={() => setHoveredNav('prev')}
                        onMouseLeave={() => setHoveredNav(null)}
                    >
                        <div style={styles.navLabel}>
                            <ArrowLeft size={12} aria-hidden="true" />
                            Previous
                        </div>
                        <div style={styles.navTitle}>{prevGuide.title}</div>
                    </Link>
                ) : <div />}

                {nextGuide ? (
                    <Link
                        to={`/guides/${nextGuide.id}`}
                        style={{
                            ...styles.navCard,
                            ...(hoveredNav === 'next' ? styles.navCardHover : {}),
                            textAlign: 'right',
                        }}
                        onMouseEnter={() => setHoveredNav('next')}
                        onMouseLeave={() => setHoveredNav(null)}
                    >
                        <div style={{ ...styles.navLabel, justifyContent: 'flex-end' }}>
                            Next
                            <ArrowRight size={12} aria-hidden="true" />
                        </div>
                        <div style={styles.navTitle}>{nextGuide.title}</div>
                    </Link>
                ) : <div />}
            </div>
        </div>
    );
};

export default GuideDetail;
