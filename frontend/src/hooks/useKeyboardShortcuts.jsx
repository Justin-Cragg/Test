import { useEffect, useCallback } from 'react';

/**
 * useKeyboardShortcuts hook for global keyboard shortcuts
 * 
 * Usage:
 * const shortcuts = {
 *   'ctrl+k': () => openSearch(),
 *   'ctrl+s': () => saveChanges(),
 *   'escape': () => closeModal(),
 * };
 * useKeyboardShortcuts(shortcuts, { enabled: true });
 */

const parseShortcut = (shortcut) => {
    const parts = shortcut.toLowerCase().split('+');
    return {
        ctrl: parts.includes('ctrl') || parts.includes('control'),
        shift: parts.includes('shift'),
        alt: parts.includes('alt'),
        meta: parts.includes('meta') || parts.includes('cmd') || parts.includes('command'),
        key: parts.filter(p => !['ctrl', 'control', 'shift', 'alt', 'meta', 'cmd', 'command'].includes(p))[0],
    };
};

const matchesShortcut = (event, parsed) => {
    const key = event.key.toLowerCase();
    
    // Handle special keys
    const keyMap = {
        'escape': 'escape',
        'esc': 'escape',
        'enter': 'enter',
        'return': 'enter',
        'space': ' ',
        'arrowup': 'arrowup',
        'arrowdown': 'arrowdown',
        'arrowleft': 'arrowleft',
        'arrowright': 'arrowright',
    };
    
    const normalizedEventKey = keyMap[key] || key;
    const normalizedParsedKey = keyMap[parsed.key] || parsed.key;
    
    return (
        event.ctrlKey === parsed.ctrl &&
        event.shiftKey === parsed.shift &&
        event.altKey === parsed.alt &&
        event.metaKey === parsed.meta &&
        normalizedEventKey === normalizedParsedKey
    );
};

const useKeyboardShortcuts = (shortcuts, options = {}) => {
    const { 
        enabled = true, 
        preventDefault = true,
        ignoreInputs = true, // Ignore when typing in inputs
    } = options;

    const handleKeyDown = useCallback((event) => {
        if (!enabled) return;

        // Optionally ignore when focused on input elements
        if (ignoreInputs) {
            const tagName = event.target.tagName.toLowerCase();
            const isEditable = event.target.isContentEditable;
            if (tagName === 'input' || tagName === 'textarea' || tagName === 'select' || isEditable) {
                // Only allow Escape to work in inputs
                if (event.key.toLowerCase() !== 'escape') {
                    return;
                }
            }
        }

        for (const [shortcut, handler] of Object.entries(shortcuts)) {
            const parsed = parseShortcut(shortcut);
            if (matchesShortcut(event, parsed)) {
                if (preventDefault) {
                    event.preventDefault();
                    event.stopPropagation();
                }
                handler(event);
                return;
            }
        }
    }, [shortcuts, enabled, preventDefault, ignoreInputs]);

    useEffect(() => {
        if (enabled) {
            document.addEventListener('keydown', handleKeyDown);
            return () => document.removeEventListener('keydown', handleKeyDown);
        }
    }, [handleKeyDown, enabled]);
};

/**
 * Common keyboard shortcut presets
 */
export const COMMON_SHORTCUTS = {
    SAVE: 'ctrl+s',
    SEARCH: 'ctrl+k',
    NEW: 'ctrl+n',
    CLOSE: 'escape',
    REFRESH: 'ctrl+r',
    DELETE: 'delete',
    SELECT_ALL: 'ctrl+a',
    UNDO: 'ctrl+z',
    REDO: 'ctrl+shift+z',
};

/**
 * KeyboardShortcutHint - Visual hint for keyboard shortcuts
 */
export const KeyboardShortcutHint = ({ shortcut, style = {} }) => {
    const parts = shortcut.split('+');
    
    const formatKey = (key) => {
        const keyMap = {
            'ctrl': '⌃',
            'control': '⌃',
            'shift': '⇧',
            'alt': '⌥',
            'meta': '⌘',
            'cmd': '⌘',
            'command': '⌘',
            'escape': 'Esc',
            'esc': 'Esc',
            'enter': '↵',
            'return': '↵',
            'space': '␣',
            'arrowup': '↑',
            'arrowdown': '↓',
            'arrowleft': '←',
            'arrowright': '→',
            'delete': 'Del',
            'backspace': '⌫',
        };
        return keyMap[key.toLowerCase()] || key.toUpperCase();
    };

    return (
        <span style={{ 
            display: 'inline-flex', 
            gap: '0.125rem',
            ...style 
        }}>
            {parts.map((key, index) => (
                <kbd 
                    key={index}
                    style={{
                        display: 'inline-flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        padding: '0.125rem 0.375rem',
                        fontSize: '0.6875rem',
                        fontFamily: 'inherit',
                        fontWeight: 500,
                        color: '#94a3b8',
                        background: 'rgba(255, 255, 255, 0.1)',
                        border: '1px solid rgba(255, 255, 255, 0.15)',
                        borderRadius: '0.25rem',
                        minWidth: '1.25rem',
                    }}
                >
                    {formatKey(key)}
                </kbd>
            ))}
        </span>
    );
};

export default useKeyboardShortcuts;
