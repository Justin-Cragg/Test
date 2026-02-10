import React from 'react';
import { Info, AlertTriangle } from 'lucide-react';

/**
 * Renders an array of content blocks produced by guidesData.js.
 *
 * Supported block types:
 *   heading | paragraph | list | tip | warning | image | divider
 */

const styles = {
    heading2: {
        fontSize: '1.5rem',
        fontWeight: 700,
        color: '#f1f5f9',
        marginTop: '2rem',
        marginBottom: '0.75rem',
        letterSpacing: '-0.01em',
    },
    heading3: {
        fontSize: '1.15rem',
        fontWeight: 600,
        color: '#e2e8f0',
        marginTop: '1.5rem',
        marginBottom: '0.5rem',
    },
    paragraph: {
        color: '#cbd5e1',
        lineHeight: 1.7,
        marginBottom: '1rem',
    },
    list: {
        color: '#cbd5e1',
        lineHeight: 1.7,
        paddingLeft: '1.5rem',
        marginBottom: '1rem',
    },
    listItem: {
        marginBottom: '0.35rem',
    },
    callout: {
        display: 'flex',
        gap: '0.75rem',
        padding: '1rem 1.25rem',
        borderRadius: '0.5rem',
        marginBottom: '1rem',
        fontSize: '0.925rem',
        lineHeight: 1.6,
    },
    tipBox: {
        background: 'rgba(59, 130, 246, 0.1)',
        border: '1px solid rgba(59, 130, 246, 0.3)',
        color: '#93c5fd',
    },
    warningBox: {
        background: 'rgba(234, 179, 8, 0.1)',
        border: '1px solid rgba(234, 179, 8, 0.3)',
        color: '#fcd34d',
    },
    imageWrapper: {
        margin: '1.25rem 0',
        borderRadius: '0.75rem',
        overflow: 'hidden',
        border: '1px solid var(--glass-border)',
        background: 'rgba(30, 41, 59, 0.6)',
    },
    imagePlaceholder: {
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        minHeight: '200px',
        color: '#64748b',
        fontSize: '0.875rem',
        padding: '2rem',
        textAlign: 'center',
        flexDirection: 'column',
        gap: '0.5rem',
    },
    imageElement: {
        width: '100%',
        height: 'auto',
        display: 'block',
    },
    caption: {
        padding: '0.75rem 1rem',
        fontSize: '0.8rem',
        color: '#94a3b8',
        borderTop: '1px solid var(--glass-border)',
        fontStyle: 'italic',
    },
    divider: {
        border: 'none',
        borderTop: '1px solid var(--glass-border)',
        margin: '2rem 0',
    },
};

/**
 * Render HTML-safe inner text (supports <strong>, <em>, <code>).
 * Using dangerouslySetInnerHTML here is acceptable because all content
 * is authored in guidesData.js (first-party, not user input).
 */
const RichText = ({ html }) => (
    <span dangerouslySetInnerHTML={{ __html: html }} />
);

const ImageBlock = ({ src, alt, caption }) => {
    const [hasError, setHasError] = React.useState(false);
    const [loaded, setLoaded] = React.useState(false);

    return (
        <figure style={styles.imageWrapper}>
            {(!loaded || hasError) && (
                <div style={styles.imagePlaceholder}>
                    <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                        <rect x="3" y="3" width="18" height="18" rx="2" ry="2" />
                        <circle cx="8.5" cy="8.5" r="1.5" />
                        <polyline points="21 15 16 10 5 21" />
                    </svg>
                    <span>{alt || 'Screenshot placeholder'}</span>
                    <span style={{ fontSize: '0.75rem', color: '#475569' }}>Image will appear here once added</span>
                </div>
            )}
            {!hasError && (
                <img
                    src={src}
                    alt={alt}
                    style={{ ...styles.imageElement, display: loaded ? 'block' : 'none' }}
                    onLoad={() => setLoaded(true)}
                    onError={() => setHasError(true)}
                />
            )}
            {caption && <figcaption style={styles.caption}>{caption}</figcaption>}
        </figure>
    );
};

/**
 * Derive a stable React key from block content rather than array index.
 * Falls back to index only for content-less blocks (e.g. dividers).
 */
const getBlockKey = (block, idx) => {
    const content = block.text || block.src || block.items?.[0] || '';
    return `${block.type}-${content || idx}`;
};

const GuideContentRenderer = ({ blocks }) => {
    if (!blocks || blocks.length === 0) return null;

    return (
        <div>
            {blocks.map((block, idx) => {
                const key = getBlockKey(block, idx);
                switch (block.type) {
                    case 'heading':
                        if (block.level === 2) {
                            return <h2 key={key} style={styles.heading2}>{block.text}</h2>;
                        }
                        return <h3 key={key} style={styles.heading3}>{block.text}</h3>;

                    case 'paragraph':
                        return (
                            <p key={key} style={styles.paragraph}>
                                <RichText html={block.text} />
                            </p>
                        );

                    case 'list': {
                        const Tag = block.ordered ? 'ol' : 'ul';
                        return (
                            <Tag key={key} style={styles.list}>
                                {block.items.map((item) => (
                                    <li key={item} style={styles.listItem}>
                                        <RichText html={item} />
                                    </li>
                                ))}
                            </Tag>
                        );
                    }

                    case 'tip':
                        return (
                            <div key={key} style={{ ...styles.callout, ...styles.tipBox }}>
                                <Info size={20} style={{ flexShrink: 0, marginTop: '2px' }} aria-hidden="true" />
                                <span><RichText html={block.text} /></span>
                            </div>
                        );

                    case 'warning':
                        return (
                            <div key={key} style={{ ...styles.callout, ...styles.warningBox }}>
                                <AlertTriangle size={20} style={{ flexShrink: 0, marginTop: '2px' }} aria-hidden="true" />
                                <span><RichText html={block.text} /></span>
                            </div>
                        );

                    case 'image':
                        return <ImageBlock key={key} src={block.src} alt={block.alt} caption={block.caption} />;

                    case 'divider':
                        return <hr key={key} style={styles.divider} />;

                    default:
                        return null;
                }
            })}
        </div>
    );
};

export default GuideContentRenderer;
