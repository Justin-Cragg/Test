import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
    BookOpen, Clock, ChevronRight, Search,
    Rocket, Database, Settings, Sparkles, CheckSquare, BarChart2,
} from 'lucide-react';
import { categories, guides, getGuidesByCategory } from './guidesData';

/**
 * Map category icon names (strings in guidesData) to Lucide components.
 */
const iconMap = {
    Rocket,
    Database,
    Settings,
    Sparkles,
    CheckSquare,
    BarChart2,
};

const styles = {
    header: {
        marginBottom: '2rem',
    },
    title: {
        fontSize: '2rem',
        fontWeight: 700,
        color: '#f1f5f9',
        marginBottom: '0.5rem',
        display: 'flex',
        alignItems: 'center',
        gap: '0.75rem',
    },
    subtitle: {
        color: '#94a3b8',
        fontSize: '1rem',
        lineHeight: 1.6,
    },
    searchWrapper: {
        position: 'relative',
        marginBottom: '2rem',
        maxWidth: '480px',
    },
    searchInput: {
        width: '100%',
        padding: '0.75rem 1rem 0.75rem 2.75rem',
        background: 'rgba(30, 41, 59, 0.6)',
        border: '1px solid var(--glass-border)',
        borderRadius: '0.5rem',
        color: '#f1f5f9',
        fontSize: '0.95rem',
        outline: 'none',
        transition: 'border-color 0.2s',
        boxSizing: 'border-box',
    },
    searchIcon: {
        position: 'absolute',
        left: '0.85rem',
        top: '50%',
        transform: 'translateY(-50%)',
        color: '#64748b',
        pointerEvents: 'none',
    },
    categorySection: {
        marginBottom: '2.5rem',
    },
    categoryHeader: {
        display: 'flex',
        alignItems: 'center',
        gap: '0.6rem',
        marginBottom: '1rem',
    },
    categoryTitle: {
        fontSize: '1.25rem',
        fontWeight: 600,
        color: '#e2e8f0',
        margin: 0,
    },
    categoryDesc: {
        color: '#94a3b8',
        fontSize: '0.875rem',
        margin: '0 0 1rem 0',
    },
    grid: {
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))',
        gap: '1rem',
    },
    card: {
        background: 'rgba(30, 41, 59, 0.5)',
        border: '1px solid var(--glass-border)',
        borderRadius: '0.75rem',
        padding: '1.25rem',
        textDecoration: 'none',
        color: 'inherit',
        transition: 'all 0.2s ease',
        display: 'flex',
        flexDirection: 'column',
        cursor: 'pointer',
    },
    cardHover: {
        border: '1px solid rgba(59, 130, 246, 0.4)',
        background: 'rgba(30, 41, 59, 0.7)',
        transform: 'translateY(-2px)',
        boxShadow: '0 4px 12px rgba(0, 0, 0, 0.2)',
    },
    cardTitle: {
        fontSize: '1.05rem',
        fontWeight: 600,
        color: '#f1f5f9',
        marginBottom: '0.4rem',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
    },
    cardSummary: {
        color: '#94a3b8',
        fontSize: '0.875rem',
        lineHeight: 1.5,
        flex: 1,
    },
    cardMeta: {
        display: 'flex',
        alignItems: 'center',
        gap: '0.4rem',
        color: '#64748b',
        fontSize: '0.8rem',
        marginTop: '0.75rem',
    },
    emptyState: {
        textAlign: 'center',
        padding: '3rem 1rem',
        color: '#64748b',
    },
};

const GuidesIndex = () => {
    const [search, setSearch] = useState('');
    const [hoveredCard, setHoveredCard] = useState(null);

    const searchLower = search.toLowerCase().trim();

    // Filter guides by search query (match title or summary)
    const filteredGuides = searchLower
        ? guides.filter(
            (g) =>
                g.title.toLowerCase().includes(searchLower) ||
                g.summary.toLowerCase().includes(searchLower)
        )
        : guides;

    // Determine which categories have any visible guides
    const visibleCategories = categories.filter((cat) =>
        filteredGuides.some((g) => g.categoryId === cat.id)
    );

    return (
        <div>
            {/* Header */}
            <div style={styles.header}>
                <h1 style={styles.title}>
                    <BookOpen size={28} aria-hidden="true" />
                    How-To Guides
                </h1>
                <p style={styles.subtitle}>
                    Learn how to use the Job Cleanser application with step-by-step guides.
                </p>
            </div>

            {/* Search */}
            <div style={styles.searchWrapper}>
                <Search size={18} style={styles.searchIcon} aria-hidden="true" />
                <input
                    type="text"
                    placeholder="Search guides…"
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    style={styles.searchInput}
                    aria-label="Search guides"
                />
            </div>

            {/* Category sections */}
            {visibleCategories.length === 0 && (
                <div style={styles.emptyState}>
                    <p>No guides match your search.</p>
                </div>
            )}

            {visibleCategories.map((cat) => {
                const Icon = iconMap[cat.icon] || BookOpen;
                const categoryGuides = filteredGuides.filter((g) => g.categoryId === cat.id);

                return (
                    <section key={cat.id} style={styles.categorySection}>
                        <div style={styles.categoryHeader}>
                            <Icon size={20} color="var(--primary-color)" aria-hidden="true" />
                            <h2 style={styles.categoryTitle}>{cat.title}</h2>
                        </div>
                        <p style={styles.categoryDesc}>{cat.description}</p>

                        <div style={styles.grid}>
                            {categoryGuides.map((guide) => {
                                const isHovered = hoveredCard === guide.id;
                                return (
                                    <Link
                                        key={guide.id}
                                        to={`/guides/${guide.id}`}
                                        style={{
                                            ...styles.card,
                                            ...(isHovered ? styles.cardHover : {}),
                                        }}
                                        onMouseEnter={() => setHoveredCard(guide.id)}
                                        onMouseLeave={() => setHoveredCard(null)}
                                    >
                                        <div style={styles.cardTitle}>
                                            <span>{guide.title}</span>
                                            <ChevronRight size={16} color="#64748b" aria-hidden="true" />
                                        </div>
                                        <div style={styles.cardSummary}>{guide.summary}</div>
                                        {guide.estimatedTime && (
                                            <div style={styles.cardMeta}>
                                                <Clock size={14} aria-hidden="true" />
                                                <span>{guide.estimatedTime} read</span>
                                            </div>
                                        )}
                                    </Link>
                                );
                            })}
                        </div>
                    </section>
                );
            })}
        </div>
    );
};

export default GuidesIndex;
