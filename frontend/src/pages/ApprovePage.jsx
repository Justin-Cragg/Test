import React, { useState, useEffect, useCallback } from 'react';
import { approvals, clients } from '../api';
import { useAuth } from '../context/AuthContext';
import {
    Lock, Unlock, Send, CheckCircle, AlertTriangle, RefreshCw,
    Calendar, Users, FileText, Trash2, Eye, ChevronDown, ChevronUp,
    BarChart2, Info, X, Download
} from 'lucide-react';

import { useClient } from '../context/ClientContext';
// ... existing imports

const ApprovePage = () => {
    const { user } = useAuth();
    const {
        selectedClientId,
        updateClient,
        datasetType: type,
        updateDatasetType: setType,
        startDate,
        endDate,
        updateDateRange
    } = useClient();

    // Client selection list
    const [clientList, setClientList] = useState([]);
    // Remove local state for client, type, dates as they now come from context

    // Alias for compatibility if needed
    const selectedClient = selectedClientId;

    // Dashboard data
    const [dashboardData, setDashboardData] = useState(null);
    const [loadingDashboard, setLoadingDashboard] = useState(false);

    // Approval periods list
    const [periods, setPeriods] = useState([]);
    const [loadingPeriods, setLoadingPeriods] = useState(false);

    // Modal states
    const [showLockModal, setShowLockModal] = useState(false);
    const [showSubmitModal, setShowSubmitModal] = useState(false);
    const [showApproveModal, setShowApproveModal] = useState(false);
    const [selectedPeriod, setSelectedPeriod] = useState(null);

    // Form states
    const [lockReason, setLockReason] = useState('');
    const [submissionNotes, setSubmissionNotes] = useState('');
    const [approvalNotes, setApprovalNotes] = useState('');
    const [generateExport, setGenerateExport] = useState(true);

    // Action loading
    const [actionLoading, setActionLoading] = useState(false);

    // Expanded sections
    const [expandedSection, setExpandedSection] = useState('dashboard');

    // Initialize - Fetch clients only
    useEffect(() => {
        fetchClients();
    }, []);

    // Fetch dashboard data when parameters change
    useEffect(() => {
        if (selectedClient && startDate && endDate) {
            fetchDashboard();
            fetchPeriods();
        }
    }, [selectedClient, type, startDate, endDate]);

    const fetchClients = async () => {
        try {
            const response = await clients.list();
            setClientList(response.data);
            if (response.data.length > 0) {
                setSelectedClient(response.data[0].id);
            }
        } catch (error) {
            console.error("Error fetching clients", error);
        }
    };

    const fetchDashboard = async () => {
        setLoadingDashboard(true);
        try {
            const response = await approvals.getDashboard({
                client_id: selectedClient,
                type,
                start_date: startDate,
                end_date: endDate
            });
            setDashboardData(response.data);
        } catch (error) {
            console.error("Error fetching dashboard", error);
        } finally {
            setLoadingDashboard(false);
        }
    };

    const fetchPeriods = async () => {
        setLoadingPeriods(true);
        try {
            const response = await approvals.getPeriods({
                client_id: selectedClient
            });
            setPeriods(response.data);
        } catch (error) {
            console.error("Error fetching periods", error);
        } finally {
            setLoadingPeriods(false);
        }
    };

    const handleLockPeriod = async () => {
        setActionLoading(true);
        try {
            await approvals.lockPeriod({
                client_id: parseInt(selectedClient),
                dataset_type: type,
                start_date: startDate,
                end_date: endDate,
                lock_reason: lockReason
            });
            setShowLockModal(false);
            setLockReason('');
            fetchDashboard();
            fetchPeriods();
        } catch (error) {
            console.error("Error locking period", error);
            alert(error.response?.data?.error || "Error locking period");
        } finally {
            setActionLoading(false);
        }
    };

    const handleUnlockPeriod = async (periodId) => {
        if (!confirm("Are you sure you want to unlock this period? This will allow modifications to the data.")) {
            return;
        }
        setActionLoading(true);
        try {
            await approvals.unlockPeriod({
                period_id: periodId
            });
            fetchDashboard();
            fetchPeriods();
        } catch (error) {
            console.error("Error unlocking period", error);
            alert(error.response?.data?.error || "Error unlocking period");
        } finally {
            setActionLoading(false);
        }
    };

    const handleSubmitPeriod = async () => {
        if (!selectedPeriod) return;
        setActionLoading(true);
        try {
            await approvals.submitPeriod({
                period_id: selectedPeriod.id,
                submission_notes: submissionNotes,
                generate_export: generateExport
            });
            setShowSubmitModal(false);
            setSubmissionNotes('');
            setSelectedPeriod(null);
            fetchDashboard();
            fetchPeriods();
        } catch (error) {
            console.error("Error submitting period", error);
            alert(error.response?.data?.error || "Error submitting period");
        } finally {
            setActionLoading(false);
        }
    };

    const handleApprovePeriod = async () => {
        if (!selectedPeriod) return;
        setActionLoading(true);
        try {
            await approvals.approvePeriod({
                period_id: selectedPeriod.id,
                approval_notes: approvalNotes
            });
            setShowApproveModal(false);
            setApprovalNotes('');
            setSelectedPeriod(null);
            fetchDashboard();
            fetchPeriods();
        } catch (error) {
            console.error("Error approving period", error);
            alert(error.response?.data?.error || "Error approving period");
        } finally {
            setActionLoading(false);
        }
    };

    const handleDeletePeriod = async (periodId) => {
        if (!confirm("Are you sure you want to delete this approval period?")) {
            return;
        }
        try {
            await approvals.deletePeriod(periodId);
            fetchPeriods();
        } catch (error) {
            console.error("Error deleting period", error);
            alert(error.response?.data?.error || "Error deleting period");
        }
    };

    const getStatusColor = (status) => {
        switch (status) {
            case 'open': return '#22c55e';
            case 'locked': return '#eab308';
            case 'submitted': return '#3b82f6';
            case 'approved': return '#8b5cf6';
            default: return '#6b7280';
        }
    };

    const getStatusIcon = (status) => {
        switch (status) {
            case 'open': return <Unlock size={16} />;
            case 'locked': return <Lock size={16} />;
            case 'submitted': return <Send size={16} />;
            case 'approved': return <CheckCircle size={16} />;
            default: return <Info size={16} />;
        }
    };

    const StatCard = ({ label, value, icon: Icon, color = 'var(--primary-color)', warning = false }) => (
        <div style={{
            background: 'var(--glass-bg)',
            border: warning ? '1px solid #eab308' : '1px solid var(--glass-border)',
            borderRadius: '0.75rem',
            padding: '1.25rem',
            display: 'flex',
            flexDirection: 'column'
        }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                <span style={{ color: '#94a3b8', fontSize: '0.875rem' }}>{label}</span>
                {Icon && <Icon size={20} style={{ color: warning ? '#eab308' : color }} />}
            </div>
            <span style={{ fontSize: '1.75rem', fontWeight: 'bold', color: warning ? '#eab308' : color }}>{value}</span>
        </div>
    );

    return (
        <div className="page-container">
            <h1 style={{ marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                <CheckCircle size={28} />
                Approval Management
            </h1>

            {/* Selection Controls */}
            <div className="glass-card" style={{ marginBottom: '1.5rem' }}>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '1rem', minWidth: 0 }}>
                    <div style={{ minWidth: 0 }}>
                        <label style={{ display: 'block', marginBottom: '0.5rem', color: '#94a3b8', fontSize: '0.875rem' }}>
                            Client
                        </label>
                        <select
                            value={selectedClientId}
                            onChange={(e) => updateClient(e.target.value)}
                            style={{
                                width: '100%',
                                padding: '0.75rem',
                                background: '#1e293b',
                                border: '1px solid #334155',
                                borderRadius: '0.5rem',
                                color: 'white',
                                boxSizing: 'border-box'
                            }}
                        >
                            {clientList.map(client => (
                                <option key={client.id} value={client.id}>{client.name}</option>
                            ))}
                        </select>
                    </div>

                    <div style={{ minWidth: 0 }}>
                        <label style={{ display: 'block', marginBottom: '0.5rem', color: '#94a3b8', fontSize: '0.875rem' }}>
                            Dataset Type
                        </label>
                        <select
                            value={type}
                            onChange={(e) => setType(e.target.value)}
                            style={{
                                width: '100%',
                                padding: '0.75rem',
                                background: '#1e293b',
                                border: '1px solid #334155',
                                borderRadius: '0.5rem',
                                color: 'white',
                                boxSizing: 'border-box'
                            }}
                        >
                            <option value="concierge">Concierge Items</option>
                            <option value="job">Jobs</option>
                        </select>
                    </div>

                    <div style={{ minWidth: 0 }}>
                        <label style={{ display: 'block', marginBottom: '0.5rem', color: '#94a3b8', fontSize: '0.875rem' }}>
                            Start Date
                        </label>
                        <input
                            type="date"
                            value={startDate}
                            onChange={(e) => updateDateRange(e.target.value, endDate)}
                            style={{
                                width: '100%',
                                padding: '0.75rem',
                                background: 'rgba(255,255,255,0.05)',
                                border: '1px solid var(--glass-border)',
                                borderRadius: '0.5rem',
                                color: 'white',
                                boxSizing: 'border-box'
                            }}
                        />
                    </div>

                    <div style={{ minWidth: 0 }}>
                        <label style={{ display: 'block', marginBottom: '0.5rem', color: '#94a3b8', fontSize: '0.875rem' }}>
                            End Date
                        </label>
                        <input
                            type="date"
                            value={endDate}
                            onChange={(e) => updateDateRange(startDate, e.target.value)}
                            style={{
                                width: '100%',
                                padding: '0.75rem',
                                background: 'rgba(255,255,255,0.05)',
                                border: '1px solid var(--glass-border)',
                                borderRadius: '0.5rem',
                                color: 'white',
                                boxSizing: 'border-box'
                            }}
                        />
                    </div>
                </div>
            </div>

            {/* Dashboard Section */}
            <div className="glass-card" style={{ marginBottom: '1.5rem' }}>
                <div
                    style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        cursor: 'pointer',
                        marginBottom: expandedSection === 'dashboard' ? '1rem' : 0
                    }}
                    onClick={() => setExpandedSection(expandedSection === 'dashboard' ? '' : 'dashboard')}
                >
                    <h2 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <BarChart2 size={20} />
                        Period Summary
                        {loadingDashboard && <RefreshCw size={16} className="spin" style={{ marginLeft: '0.5rem' }} />}
                    </h2>
                    {expandedSection === 'dashboard' ? <ChevronUp size={20} /> : <ChevronDown size={20} />}
                </div>

                {expandedSection === 'dashboard' && dashboardData && (
                    <>
                        {/* Current Period Status */}
                        {dashboardData.approval_period && (
                            <div style={{
                                background: 'rgba(255,255,255,0.05)',
                                borderRadius: '0.5rem',
                                padding: '1rem',
                                marginBottom: '1rem',
                                display: 'flex',
                                alignItems: 'center',
                                gap: '1rem'
                            }}>
                                <div style={{
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '0.5rem',
                                    color: getStatusColor(dashboardData.approval_period.status)
                                }}>
                                    {getStatusIcon(dashboardData.approval_period.status)}
                                    <span style={{ fontWeight: 'bold', textTransform: 'uppercase' }}>
                                        {dashboardData.approval_period.status}
                                    </span>
                                </div>
                                <span style={{ color: '#94a3b8' }}>|</span>
                                <span style={{ color: '#94a3b8' }}>
                                    {dashboardData.approval_period.period_display}
                                </span>
                                {dashboardData.approval_period.locked_by_name && (
                                    <>
                                        <span style={{ color: '#94a3b8' }}>|</span>
                                        <span style={{ color: '#94a3b8' }}>
                                            Locked by: {dashboardData.approval_period.locked_by_name}
                                        </span>
                                    </>
                                )}
                            </div>
                        )}

                        {/* Warnings */}
                        {dashboardData.warnings && dashboardData.warnings.length > 0 && (
                            <div style={{
                                background: 'rgba(234, 179, 8, 0.1)',
                                border: '1px solid rgba(234, 179, 8, 0.3)',
                                borderRadius: '0.5rem',
                                padding: '1rem',
                                marginBottom: '1rem'
                            }}>
                                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem', color: '#eab308' }}>
                                    <AlertTriangle size={18} />
                                    <span style={{ fontWeight: 'bold' }}>Warnings</span>
                                </div>
                                <ul style={{ margin: 0, paddingLeft: '1.5rem', color: '#fbbf24' }}>
                                    {dashboardData.warnings.map((warning, index) => (
                                        <li key={index} style={{ marginBottom: '0.25rem' }}>{warning}</li>
                                    ))}
                                </ul>
                            </div>
                        )}

                        {/* Stats Grid */}
                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '1rem', marginBottom: '1rem' }}>
                            <StatCard label="Total Items" value={dashboardData.total_items} icon={FileText} />
                            <StatCard label="Cleansed" value={dashboardData.cleansed_items} icon={CheckCircle} color="#22c55e" />
                            <StatCard
                                label="Uncommitted"
                                value={dashboardData.uncommitted_items}
                                icon={AlertTriangle}
                                warning={dashboardData.uncommitted_items > 0}
                            />
                            <StatCard
                                label="Deleted"
                                value={dashboardData.deleted_items}
                                icon={Trash2}
                                color="#ef4444"
                            />
                        </div>

                        {/* Breakdown Charts */}
                        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                            {/* By Rule Type */}
                            <div style={{ background: 'rgba(255,255,255,0.03)', borderRadius: '0.5rem', padding: '1rem' }}>
                                <h4 style={{ marginBottom: '0.75rem', color: '#94a3b8' }}>By Rule Type</h4>
                                {Object.entries(dashboardData.items_by_rule_type || {}).map(([ruleType, count]) => (
                                    <div key={ruleType} style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                                        <span style={{ textTransform: 'capitalize' }}>{ruleType}</span>
                                        <span style={{ fontWeight: 'bold' }}>{count}</span>
                                    </div>
                                ))}
                            </div>

                            {/* By Action Type */}
                            <div style={{ background: 'rgba(255,255,255,0.03)', borderRadius: '0.5rem', padding: '1rem' }}>
                                <h4 style={{ marginBottom: '0.75rem', color: '#94a3b8' }}>By Action Type</h4>
                                {Object.entries(dashboardData.items_by_action || {}).map(([actionType, count]) => (
                                    <div key={actionType} style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                                        <span style={{ textTransform: 'capitalize' }}>{actionType}</span>
                                        <span style={{ fontWeight: 'bold' }}>{count}</span>
                                    </div>
                                ))}
                            </div>
                        </div>

                        {/* Action Buttons */}
                        <div style={{ display: 'flex', gap: '1rem', marginTop: '1.5rem', flexWrap: 'wrap' }}>
                            {(!dashboardData.approval_period || dashboardData.approval_period.status === 'open') && (
                                <button
                                    onClick={() => setShowLockModal(true)}
                                    style={{
                                        display: 'flex',
                                        alignItems: 'center',
                                        gap: '0.5rem',
                                        padding: '0.75rem 1.5rem',
                                        background: '#eab308',
                                        border: 'none',
                                        borderRadius: '0.5rem',
                                        color: 'black',
                                        cursor: 'pointer',
                                        fontWeight: 'bold'
                                    }}
                                >
                                    <Lock size={18} />
                                    Lock Period
                                </button>
                            )}

                            {dashboardData.approval_period?.status === 'locked' && (
                                <>
                                    <button
                                        onClick={() => handleUnlockPeriod(dashboardData.approval_period.id)}
                                        disabled={actionLoading}
                                        style={{
                                            display: 'flex',
                                            alignItems: 'center',
                                            gap: '0.5rem',
                                            padding: '0.75rem 1.5rem',
                                            background: 'rgba(255,255,255,0.1)',
                                            border: '1px solid var(--glass-border)',
                                            borderRadius: '0.5rem',
                                            color: 'white',
                                            cursor: 'pointer'
                                        }}
                                    >
                                        <Unlock size={18} />
                                        Unlock Period
                                    </button>
                                    <button
                                        onClick={() => {
                                            setSelectedPeriod(dashboardData.approval_period);
                                            setShowSubmitModal(true);
                                        }}
                                        style={{
                                            display: 'flex',
                                            alignItems: 'center',
                                            gap: '0.5rem',
                                            padding: '0.75rem 1.5rem',
                                            background: '#3b82f6',
                                            border: 'none',
                                            borderRadius: '0.5rem',
                                            color: 'white',
                                            cursor: 'pointer',
                                            fontWeight: 'bold'
                                        }}
                                    >
                                        <Send size={18} />
                                        Submit to Client
                                    </button>
                                </>
                            )}

                            {dashboardData.approval_period?.status === 'submitted' && (
                                <button
                                    onClick={() => {
                                        setSelectedPeriod(dashboardData.approval_period);
                                        setShowApproveModal(true);
                                    }}
                                    style={{
                                        display: 'flex',
                                        alignItems: 'center',
                                        gap: '0.5rem',
                                        padding: '0.75rem 1.5rem',
                                        background: '#8b5cf6',
                                        border: 'none',
                                        borderRadius: '0.5rem',
                                        color: 'white',
                                        cursor: 'pointer',
                                        fontWeight: 'bold'
                                    }}
                                >
                                    <CheckCircle size={18} />
                                    Mark as Approved
                                </button>
                            )}

                            {dashboardData.approval_period?.status === 'approved' && (
                                <div style={{
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '0.5rem',
                                    padding: '0.75rem 1.5rem',
                                    background: 'rgba(139, 92, 246, 0.2)',
                                    border: '1px solid #8b5cf6',
                                    borderRadius: '0.5rem',
                                    color: '#a78bfa'
                                }}>
                                    <CheckCircle size={18} />
                                    Period Approved
                                </div>
                            )}
                        </div>
                    </>
                )}
            </div>

            {/* Approval Periods List */}
            <div className="glass-card">
                <div
                    style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        cursor: 'pointer',
                        marginBottom: expandedSection === 'periods' ? '1rem' : 0
                    }}
                    onClick={() => setExpandedSection(expandedSection === 'periods' ? '' : 'periods')}
                >
                    <h2 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <Calendar size={20} />
                        All Approval Periods
                        {loadingPeriods && <RefreshCw size={16} className="spin" style={{ marginLeft: '0.5rem' }} />}
                    </h2>
                    {expandedSection === 'periods' ? <ChevronUp size={20} /> : <ChevronDown size={20} />}
                </div>

                {expandedSection === 'periods' && (
                    <div style={{ overflowX: 'auto' }}>
                        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                            <thead>
                                <tr style={{ borderBottom: '1px solid var(--glass-border)' }}>
                                    <th style={{ textAlign: 'left', padding: '0.75rem', color: '#94a3b8' }}>Period</th>
                                    <th style={{ textAlign: 'left', padding: '0.75rem', color: '#94a3b8' }}>Type</th>
                                    <th style={{ textAlign: 'left', padding: '0.75rem', color: '#94a3b8' }}>Status</th>
                                    <th style={{ textAlign: 'left', padding: '0.75rem', color: '#94a3b8' }}>Locked By</th>
                                    <th style={{ textAlign: 'left', padding: '0.75rem', color: '#94a3b8' }}>Created</th>
                                    <th style={{ textAlign: 'center', padding: '0.75rem', color: '#94a3b8' }}>Actions</th>
                                </tr>
                            </thead>
                            <tbody>
                                {periods.length === 0 ? (
                                    <tr>
                                        <td colSpan={6} style={{ textAlign: 'center', padding: '2rem', color: '#94a3b8' }}>
                                            No approval periods found for this client
                                        </td>
                                    </tr>
                                ) : (
                                    periods.map(period => (
                                        <tr key={period.id} style={{ borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                                            <td style={{ padding: '0.75rem' }}>{period.period_display}</td>
                                            <td style={{ padding: '0.75rem', textTransform: 'capitalize' }}>{period.dataset_type}</td>
                                            <td style={{ padding: '0.75rem' }}>
                                                <span style={{
                                                    display: 'inline-flex',
                                                    alignItems: 'center',
                                                    gap: '0.25rem',
                                                    padding: '0.25rem 0.75rem',
                                                    background: `${getStatusColor(period.status)}20`,
                                                    color: getStatusColor(period.status),
                                                    borderRadius: '1rem',
                                                    fontSize: '0.875rem',
                                                    textTransform: 'capitalize'
                                                }}>
                                                    {getStatusIcon(period.status)}
                                                    {period.status}
                                                </span>
                                            </td>
                                            <td style={{ padding: '0.75rem', color: '#94a3b8' }}>
                                                {period.locked_by_name || '-'}
                                            </td>
                                            <td style={{ padding: '0.75rem', color: '#94a3b8' }}>
                                                {new Date(period.created_at).toLocaleDateString()}
                                            </td>
                                            <td style={{ padding: '0.75rem', textAlign: 'center' }}>
                                                <div style={{ display: 'flex', gap: '0.5rem', justifyContent: 'center' }}>
                                                    {period.status === 'locked' && (
                                                        <>
                                                            <button
                                                                onClick={() => handleUnlockPeriod(period.id)}
                                                                title="Unlock"
                                                                style={{
                                                                    background: 'transparent',
                                                                    border: 'none',
                                                                    color: '#eab308',
                                                                    cursor: 'pointer',
                                                                    padding: '0.5rem'
                                                                }}
                                                            >
                                                                <Unlock size={16} />
                                                            </button>
                                                            <button
                                                                onClick={() => {
                                                                    setSelectedPeriod(period);
                                                                    setShowSubmitModal(true);
                                                                }}
                                                                title="Submit"
                                                                style={{
                                                                    background: 'transparent',
                                                                    border: 'none',
                                                                    color: '#3b82f6',
                                                                    cursor: 'pointer',
                                                                    padding: '0.5rem'
                                                                }}
                                                            >
                                                                <Send size={16} />
                                                            </button>
                                                        </>
                                                    )}
                                                    {period.status === 'submitted' && (
                                                        <button
                                                            onClick={() => {
                                                                setSelectedPeriod(period);
                                                                setShowApproveModal(true);
                                                            }}
                                                            title="Approve"
                                                            style={{
                                                                background: 'transparent',
                                                                border: 'none',
                                                                color: '#8b5cf6',
                                                                cursor: 'pointer',
                                                                padding: '0.5rem'
                                                            }}
                                                        >
                                                            <CheckCircle size={16} />
                                                        </button>
                                                    )}
                                                    {period.status === 'open' && (
                                                        <button
                                                            onClick={() => handleDeletePeriod(period.id)}
                                                            title="Delete"
                                                            style={{
                                                                background: 'transparent',
                                                                border: 'none',
                                                                color: '#ef4444',
                                                                cursor: 'pointer',
                                                                padding: '0.5rem'
                                                            }}
                                                        >
                                                            <Trash2 size={16} />
                                                        </button>
                                                    )}
                                                </div>
                                            </td>
                                        </tr>
                                    ))
                                )}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>

            {/* Lock Period Modal */}
            {showLockModal && (
                <div style={{
                    position: 'fixed',
                    top: 0,
                    left: 0,
                    right: 0,
                    bottom: 0,
                    background: 'rgba(0,0,0,0.7)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    zIndex: 1000
                }}>
                    <div style={{
                        background: 'var(--glass-bg)',
                        border: '1px solid var(--glass-border)',
                        borderRadius: '1rem',
                        padding: '2rem',
                        width: '100%',
                        maxWidth: '500px'
                    }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
                            <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                <Lock size={20} />
                                Lock Period
                            </h3>
                            <button
                                onClick={() => setShowLockModal(false)}
                                style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
                            >
                                <X size={20} />
                            </button>
                        </div>

                        <div style={{ marginBottom: '1rem' }}>
                            <p style={{ color: '#94a3b8', marginBottom: '1rem' }}>
                                Locking this period will prevent any modifications to items within the date range.
                                This action can be undone by unlocking the period.
                            </p>

                            <div style={{ background: 'rgba(255,255,255,0.05)', padding: '1rem', borderRadius: '0.5rem', marginBottom: '1rem' }}>
                                <div style={{ marginBottom: '0.5rem' }}>
                                    <strong>Client:</strong> {clientList.find(c => c.id == selectedClient)?.name}
                                </div>
                                <div style={{ marginBottom: '0.5rem' }}>
                                    <strong>Type:</strong> {type}
                                </div>
                                <div>
                                    <strong>Period:</strong> {startDate} to {endDate}
                                </div>
                            </div>

                            <label style={{ display: 'block', marginBottom: '0.5rem', color: '#94a3b8' }}>
                                Reason (optional)
                            </label>
                            <textarea
                                value={lockReason}
                                onChange={(e) => setLockReason(e.target.value)}
                                placeholder="Enter reason for locking this period..."
                                style={{
                                    width: '100%',
                                    padding: '0.75rem',
                                    background: 'rgba(255,255,255,0.05)',
                                    border: '1px solid var(--glass-border)',
                                    borderRadius: '0.5rem',
                                    color: 'white',
                                    minHeight: '80px',
                                    resize: 'vertical'
                                }}
                            />
                        </div>

                        <div style={{ display: 'flex', gap: '1rem', justifyContent: 'flex-end' }}>
                            <button
                                onClick={() => setShowLockModal(false)}
                                style={{
                                    padding: '0.75rem 1.5rem',
                                    background: 'transparent',
                                    border: '1px solid var(--glass-border)',
                                    borderRadius: '0.5rem',
                                    color: 'white',
                                    cursor: 'pointer'
                                }}
                            >
                                Cancel
                            </button>
                            <button
                                onClick={handleLockPeriod}
                                disabled={actionLoading}
                                style={{
                                    padding: '0.75rem 1.5rem',
                                    background: '#eab308',
                                    border: 'none',
                                    borderRadius: '0.5rem',
                                    color: 'black',
                                    cursor: 'pointer',
                                    fontWeight: 'bold',
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '0.5rem'
                                }}
                            >
                                {actionLoading && <RefreshCw size={16} className="spin" />}
                                Lock Period
                            </button>
                        </div>
                    </div>
                </div>
            )}

            {/* Submit Period Modal */}
            {showSubmitModal && selectedPeriod && (
                <div style={{
                    position: 'fixed',
                    top: 0,
                    left: 0,
                    right: 0,
                    bottom: 0,
                    background: 'rgba(0,0,0,0.7)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    zIndex: 1000
                }}>
                    <div style={{
                        background: 'var(--glass-bg)',
                        border: '1px solid var(--glass-border)',
                        borderRadius: '1rem',
                        padding: '2rem',
                        width: '100%',
                        maxWidth: '500px'
                    }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
                            <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                <Send size={20} />
                                Submit to Client
                            </h3>
                            <button
                                onClick={() => { setShowSubmitModal(false); setSelectedPeriod(null); }}
                                style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
                            >
                                <X size={20} />
                            </button>
                        </div>

                        <div style={{ marginBottom: '1rem' }}>
                            <p style={{ color: '#94a3b8', marginBottom: '1rem' }}>
                                Submitting this period will mark it as sent to the client for review.
                                An export of the data can be generated automatically.
                            </p>

                            <div style={{ marginBottom: '1rem' }}>
                                <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer' }}>
                                    <input
                                        type="checkbox"
                                        checked={generateExport}
                                        onChange={(e) => setGenerateExport(e.target.checked)}
                                    />
                                    Generate export file
                                </label>
                            </div>

                            <label style={{ display: 'block', marginBottom: '0.5rem', color: '#94a3b8' }}>
                                Submission Notes (optional)
                            </label>
                            <textarea
                                value={submissionNotes}
                                onChange={(e) => setSubmissionNotes(e.target.value)}
                                placeholder="Enter any notes for this submission..."
                                style={{
                                    width: '100%',
                                    padding: '0.75rem',
                                    background: 'rgba(255,255,255,0.05)',
                                    border: '1px solid var(--glass-border)',
                                    borderRadius: '0.5rem',
                                    color: 'white',
                                    minHeight: '80px',
                                    resize: 'vertical'
                                }}
                            />
                        </div>

                        <div style={{ display: 'flex', gap: '1rem', justifyContent: 'flex-end' }}>
                            <button
                                onClick={() => { setShowSubmitModal(false); setSelectedPeriod(null); }}
                                style={{
                                    padding: '0.75rem 1.5rem',
                                    background: 'transparent',
                                    border: '1px solid var(--glass-border)',
                                    borderRadius: '0.5rem',
                                    color: 'white',
                                    cursor: 'pointer'
                                }}
                            >
                                Cancel
                            </button>
                            <button
                                onClick={handleSubmitPeriod}
                                disabled={actionLoading}
                                style={{
                                    padding: '0.75rem 1.5rem',
                                    background: '#3b82f6',
                                    border: 'none',
                                    borderRadius: '0.5rem',
                                    color: 'white',
                                    cursor: 'pointer',
                                    fontWeight: 'bold',
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '0.5rem'
                                }}
                            >
                                {actionLoading && <RefreshCw size={16} className="spin" />}
                                Submit
                            </button>
                        </div>
                    </div>
                </div>
            )}

            {/* Approve Period Modal */}
            {showApproveModal && selectedPeriod && (
                <div style={{
                    position: 'fixed',
                    top: 0,
                    left: 0,
                    right: 0,
                    bottom: 0,
                    background: 'rgba(0,0,0,0.7)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    zIndex: 1000
                }}>
                    <div style={{
                        background: 'var(--glass-bg)',
                        border: '1px solid var(--glass-border)',
                        borderRadius: '1rem',
                        padding: '2rem',
                        width: '100%',
                        maxWidth: '500px'
                    }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
                            <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                <CheckCircle size={20} />
                                Mark as Approved
                            </h3>
                            <button
                                onClick={() => { setShowApproveModal(false); setSelectedPeriod(null); }}
                                style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
                            >
                                <X size={20} />
                            </button>
                        </div>

                        <div style={{ marginBottom: '1rem' }}>
                            <p style={{ color: '#94a3b8', marginBottom: '1rem' }}>
                                Marking this period as approved indicates that the client has confirmed the data.
                                This is the final step in the approval process.
                            </p>

                            <label style={{ display: 'block', marginBottom: '0.5rem', color: '#94a3b8' }}>
                                Approval Notes (optional)
                            </label>
                            <textarea
                                value={approvalNotes}
                                onChange={(e) => setApprovalNotes(e.target.value)}
                                placeholder="Enter any notes about this approval..."
                                style={{
                                    width: '100%',
                                    padding: '0.75rem',
                                    background: 'rgba(255,255,255,0.05)',
                                    border: '1px solid var(--glass-border)',
                                    borderRadius: '0.5rem',
                                    color: 'white',
                                    minHeight: '80px',
                                    resize: 'vertical'
                                }}
                            />
                        </div>

                        <div style={{ display: 'flex', gap: '1rem', justifyContent: 'flex-end' }}>
                            <button
                                onClick={() => { setShowApproveModal(false); setSelectedPeriod(null); }}
                                style={{
                                    padding: '0.75rem 1.5rem',
                                    background: 'transparent',
                                    border: '1px solid var(--glass-border)',
                                    borderRadius: '0.5rem',
                                    color: 'white',
                                    cursor: 'pointer'
                                }}
                            >
                                Cancel
                            </button>
                            <button
                                onClick={handleApprovePeriod}
                                disabled={actionLoading}
                                style={{
                                    padding: '0.75rem 1.5rem',
                                    background: '#8b5cf6',
                                    border: 'none',
                                    borderRadius: '0.5rem',
                                    color: 'white',
                                    cursor: 'pointer',
                                    fontWeight: 'bold',
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '0.5rem'
                                }}
                            >
                                {actionLoading && <RefreshCw size={16} className="spin" />}
                                Approve
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
};

export default ApprovePage;
