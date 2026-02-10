import React, { useState, useEffect } from 'react';
import { Link, useLocation, Outlet, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { LayoutDashboard, Settings, Upload, BarChart2, LogOut, User, Users, Briefcase, CheckCircle, CheckSquare, Shield, Search, Menu, X, Clock, BookOpen } from 'lucide-react';
import Breadcrumbs from './Breadcrumbs';
import useKeyboardShortcuts, { KeyboardShortcutHint } from '../hooks/useKeyboardShortcuts';
import Tooltip from './Tooltip';

import { useClient } from '../context/ClientContext';
import { clients } from '../api';

const Layout = () => {
    const { user, logout } = useAuth();
    const { selectedClientId } = useClient();
    const location = useLocation();
    const navigate = useNavigate();
    const [sidebarOpen, setSidebarOpen] = useState(true);
    const [selectedClientName, setSelectedClientName] = useState('');

    useEffect(() => {
        const fetchClientName = async () => {
            if (!selectedClientId) {
                setSelectedClientName('');
                return;
            }
            try {
                const response = await clients.list();
                const client = response.data.find(c => String(c.id) === String(selectedClientId));
                if (client) setSelectedClientName(client.name);
            } catch (error) {
                console.error("Error fetching client name", error);
            }
        };
        fetchClientName();
    }, [selectedClientId]);

    const navItems = [
        { path: '/', icon: LayoutDashboard, label: 'Dashboard', shortcut: 'Alt+1' },
        { path: '/upload', icon: Upload, label: 'Upload Data', shortcut: 'Alt+2' },
        { path: '/rules', icon: Settings, label: 'Rules', shortcut: 'Alt+3' },
        { path: '/cleanse', icon: CheckCircle, label: 'Cleanse Data', shortcut: 'Alt+4' },
        { path: '/scheduled-cleanse', icon: Clock, label: 'Scheduled Cleanse' },
        { path: '/review', icon: CheckSquare, label: 'Review', shortcut: 'Alt+5' },
    ];

    if (user?.is_staff) {
        navItems.push(
            { path: '/approve', icon: Shield, label: 'Approvals' }
        );
    }

    navItems.push(
        { path: '/analytics', icon: BarChart2, label: 'Analytics', shortcut: 'Alt+6' },
        { path: '/guides', icon: BookOpen, label: 'Guides' }
    );

    if (user?.is_staff) {
        navItems.push(
            { path: '/admin/clients', icon: Briefcase, label: 'Clients' },
            { path: '/admin/users', icon: Users, label: 'Users' }
        );
    }

    // Keyboard shortcuts for navigation
    const shortcuts = {
        'alt+1': () => navigate('/'),
        'alt+2': () => navigate('/upload'),
        'alt+3': () => navigate('/rules'),
        'alt+4': () => navigate('/cleanse'),
        'alt+5': () => navigate('/review'),
        'alt+6': () => navigate('/analytics'),
    };

    useKeyboardShortcuts(shortcuts);

    return (
        <div style={{ display: 'flex', height: '100vh' }}>
            {/* Sidebar */}
            <aside
                style={{
                    width: sidebarOpen ? '250px' : '80px',
                    background: 'rgba(15, 23, 42, 0.95)',
                    borderRight: '1px solid var(--glass-border)',
                    padding: sidebarOpen ? '1.5rem' : '1rem 0.5rem',
                    display: 'flex',
                    flexDirection: 'column',
                    transition: 'all 0.3s ease',
                    overflow: 'hidden',
                    position: 'relative'
                }}
                role="navigation"
                aria-label="Main navigation"
            >
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: sidebarOpen ? 'space-between' : 'center', marginBottom: sidebarOpen ? '2rem' : '1rem' }}>
                    {sidebarOpen && <div style={{ fontWeight: 'bold', fontSize: '1.25rem', color: 'var(--primary-color)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        Job Cleanser
                    </div>}
                    <button
                        onClick={() => setSidebarOpen(!sidebarOpen)}
                        style={{
                            background: 'none',
                            border: 'none',
                            color: 'var(--primary-color)',
                            cursor: 'pointer',
                            padding: '0.5rem',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            flexShrink: 0
                        }}
                        aria-label="Toggle sidebar"
                    >
                        {sidebarOpen ? <X size={20} /> : <Menu size={20} />}
                    </button>
                </div>

                {selectedClientId && sidebarOpen && (
                    <div style={{
                        padding: '0.75rem',
                        marginBottom: '1rem',
                        background: 'rgba(59, 130, 246, 0.1)',
                        border: '1px solid rgba(59, 130, 246, 0.3)',
                        borderRadius: '0.5rem',
                        fontSize: '0.875rem'
                    }}>
                        <div style={{ color: '#94a3b8', fontSize: '0.75rem', marginBottom: '0.25rem' }}>Active Client</div>
                        <div style={{ fontWeight: 'bold', color: '#60a5fa', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                            {selectedClientName || 'Loading...'}
                        </div>
                    </div>
                )}

                <nav style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
                    {navItems.map((item) => {
                        const Icon = item.icon;
                        const isActive = location.pathname === item.path ||
                            (item.path !== '/' && location.pathname.startsWith(item.path));
                        return (
                            <Tooltip
                                key={item.path}
                                content={item.shortcut ? (
                                    <span style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                        {item.label} <KeyboardShortcutHint shortcut={item.shortcut} />
                                    </span>
                                ) : item.label}
                                position="right"
                            >
                                <Link
                                    to={item.path}
                                    style={{
                                        display: 'flex',
                                        alignItems: 'center',
                                        justifyContent: sidebarOpen ? 'flex-start' : 'center',
                                        padding: '0.75rem 1rem',
                                        marginBottom: '0.5rem',
                                        borderRadius: '0.5rem',
                                        textDecoration: 'none',
                                        color: isActive ? 'white' : '#94a3b8',
                                        background: isActive ? 'var(--primary-color)' : 'transparent',
                                        transition: 'all 0.2s',
                                        fontWeight: isActive ? 600 : 400,
                                    }}
                                    aria-current={isActive ? 'page' : undefined}
                                >
                                    <Icon size={20} style={{ marginRight: sidebarOpen ? '0.75rem' : '0' }} aria-hidden="true" />
                                    {sidebarOpen && item.label}
                                </Link>
                            </Tooltip>
                        );
                    })}
                </nav>

                <div style={{ borderTop: '1px solid var(--glass-border)', paddingTop: '1rem', display: 'flex', flexDirection: 'column', alignItems: sidebarOpen ? 'stretch' : 'center' }}>
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: sidebarOpen ? 'flex-start' : 'center', marginBottom: sidebarOpen ? '1rem' : '0.5rem', color: '#e2e8f0' }}>
                        <User size={20} style={{ marginRight: sidebarOpen ? '0.75rem' : '0' }} aria-hidden="true" />
                        {sidebarOpen && <div style={{ overflow: 'hidden', textOverflow: 'ellipsis' }}>
                            <div style={{ fontSize: '0.875rem', fontWeight: '600' }}>{user?.username || 'User'}</div>
                            <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>{user?.email}</div>
                        </div>}
                    </div>
                    <button
                        onClick={logout}
                        style={{
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: sidebarOpen ? 'flex-start' : 'center',
                            width: '100%',
                            padding: '0.75rem',
                            background: 'rgba(255, 255, 255, 0.05)',
                            border: 'none',
                            borderRadius: '0.5rem',
                            color: '#ef4444',
                            cursor: 'pointer',
                            fontWeight: 500,
                            transition: 'background 0.2s',
                        }}
                        aria-label="Sign out"
                    >
                        <LogOut size={18} style={{ marginRight: sidebarOpen ? '0.75rem' : '0' }} aria-hidden="true" />
                        {sidebarOpen && 'Sign Out'}
                    </button>
                </div>
            </aside>

            {/* Main Content */}
            <main style={{ flex: 1, overflow: 'auto', padding: '2rem' }} role="main">
                <Breadcrumbs />
                <Outlet />
            </main>
        </div>
    );
};

export default Layout;
