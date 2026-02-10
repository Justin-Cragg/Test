import React, { useEffect, useState, useCallback } from 'react';
import { useClient } from '../context/ClientContext';
import api, { clients, analytics } from '../api';
import {
    PieChart, BarChart, Activity, CheckCircle, Trash2,
    TrendingDown, Filter, RefreshCw, AlertTriangle,
    FileText, Users, Calendar, ArrowRight, Download, Loader
} from 'lucide-react';

const Analytics = () => {
    const [stats, setStats] = useState(null);
    const [loading, setLoading] = useState(true);
    const [clientList, setClientList] = useState([]);

    // Filters from Context
    const {
        selectedClientId,
        updateClient,
        datasetType,
        updateDatasetType,
        startDate,
        endDate,
        updateDateRange
    } = useClient();

    // Alias for compatibility with existing code if needed, but better to update usages
    const selectedClient = selectedClientId;

    // Export state
    const [exporting, setExporting] = useState(false);
    const [exportTaskId, setExportTaskId] = useState(null);
    const [exportProgress, setExportProgress] = useState(null);

    // Initialize with current month
    // Initialize with current month
    useEffect(() => {
        fetchClients();
    }, []);

    // Fetch analytics when filters change
    useEffect(() => {
        if (selectedClient && startDate && endDate) {
            fetchAnalytics();
        }
    }, [selectedClient, datasetType, startDate, endDate]);

    const fetchClients = async () => {
        try {
            const response = await clients.list();
            setClientList(response.data);
        } catch (error) {
            console.error("Failed to fetch clients", error);
        }
    };

    const fetchAnalytics = async () => {
        setLoading(true);
        try {
            const params = new URLSearchParams({
                client_id: selectedClient,
                type: datasetType,
                start_date: startDate,
                end_date: endDate
            });
            const response = await api.get(`/analytics/?${params}`);
            setStats(response.data);
        } catch (error) {
            console.error("Failed to fetch analytics", error);
        } finally {
            setLoading(false);
        }
    };

    const handleExport = async () => {
        // For single client, do direct download
        if (selectedClient !== 'all') {
            setExporting(true);
            setExportProgress('Generating export...');
            try {
                const response = await analytics.exportData({
                    client_id: selectedClient,
                    type: datasetType,
                    start_date: startDate,
                    end_date: endDate
                });

                // Create download link
                const url = window.URL.createObjectURL(new Blob([response.data]));
                const link = document.createElement('a');
                link.href = url;

                const contentDisposition = response.headers['content-disposition'];
                let filename = `analytics_export.zip`;
                if (contentDisposition) {
                    const filenameMatch = contentDisposition.match(/filename="?(.+)"?/);
                    if (filenameMatch) filename = filenameMatch[1];
                }

                link.setAttribute('download', filename);
                document.body.appendChild(link);
                link.click();
                link.remove();
                window.URL.revokeObjectURL(url);
                setExportProgress(null);
            } catch (error) {
                console.error('Export failed', error);
                alert(error.response?.data?.error || 'Export failed');
            } finally {
                setExporting(false);
            }
            return;
        }

        // For all clients, use background task
        setExporting(true);
        setExportProgress('Starting export task...');

        try {
            // Trigger background export
            const response = await analytics.triggerExport({
                client_id: selectedClient,
                type: datasetType,
                start_date: startDate,
                end_date: endDate
            });

            const taskId = response.data.task_id;
            setExportTaskId(taskId);
            setExportProgress(`Export task started. Processing ${response.data.message}...`);

            // Poll for status
            pollExportStatus(taskId);
        } catch (error) {
            console.error('Export trigger failed', error);
            alert(error.response?.data?.error || 'Failed to start export');
            setExporting(false);
            setExportProgress(null);
        }
    };

    const pollExportStatus = async (taskId) => {
        const pollInterval = setInterval(async () => {
            try {
                const response = await analytics.getExportStatus(taskId);
                const status = response.data.status;

                if (status === 'completed') {
                    clearInterval(pollInterval);
                    setExportProgress('Export complete! Downloading...');

                    // Download the file
                    const downloadResponse = await analytics.downloadExport(taskId);

                    const url = window.URL.createObjectURL(new Blob([downloadResponse.data]));
                    const link = document.createElement('a');
                    link.href = url;

                    const contentDisposition = downloadResponse.headers['content-disposition'];
                    let filename = `analytics_export.zip`;
                    if (contentDisposition) {
                        const filenameMatch = contentDisposition.match(/filename="?(.+)"?/);
                        if (filenameMatch) filename = filenameMatch[1];
                    }

                    link.setAttribute('download', filename);
                    document.body.appendChild(link);
                    link.click();
                    link.remove();
                    window.URL.revokeObjectURL(url);

                    setExporting(false);
                    setExportProgress(null);
                    setExportTaskId(null);
                } else if (status === 'failed') {
                    clearInterval(pollInterval);
                    alert(response.data.error || 'Export failed');
                    setExporting(false);
                    setExportProgress(null);
                    setExportTaskId(null);
                } else {
                    setExportProgress(`Export in progress (${status})...`);
                }
            } catch (error) {
                console.error('Status poll failed', error);
                clearInterval(pollInterval);
                setExporting(false);
                setExportProgress(null);
                setExportTaskId(null);
            }
        }, 2000); // Poll every 2 seconds
    };

    const formatNumber = (num) => {
        if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M';
        if (num >= 1000) return (num / 1000).toFixed(1) + 'K';
        return num?.toString() || '0';
    };

    const getActionColor = (actionType) => {
        const colors = {
            delete: '#ef4444',
            split: '#8b5cf6',
            update: '#3b82f6',
            highlight: '#f59e0b'
        };
        return colors[actionType] || '#6b7280';
    };

    if (loading && !stats) {
        return (
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '50vh' }}>
                <RefreshCw size={32} className="spin" style={{ marginRight: '1rem' }} />
                Loading analytics...
            </div>
        );
    }

    if (!selectedClient) {
        return (
            <div>
                <h1 style={{ fontSize: '1.75rem', marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <BarChart size={28} />
                    Analytics Dashboard
                </h1>
                <div className="glass-panel" style={{ padding: '3rem', textAlign: 'center' }}>
                    <div style={{
                        background: 'rgba(59, 130, 246, 0.1)',
                        padding: '1.5rem',
                        borderRadius: '50%',
                        display: 'inline-flex',
                        marginBottom: '1.5rem'
                    }}>
                        <Filter size={48} color="#3b82f6" />
                    </div>
                    <h2 style={{ marginBottom: '1rem' }}>Select a Client</h2>
                    <p style={{ color: '#94a3b8', marginBottom: '2rem', maxWidth: '500px', margin: '0 auto 2rem' }}>
                        Please select a specific client from the dropdown menu to view their analytics data.
                        Selecting "All Clients" may take longer to load.
                    </p>

                    <div style={{ display: 'flex', justifyContent: 'center' }}>
                        <select
                            value={selectedClient}
                            onChange={(e) => updateClient(e.target.value)}
                            style={{
                                padding: '0.75rem 1rem',
                                borderRadius: '0.5rem',
                                background: '#1e293b',
                                color: 'white',
                                border: '1px solid #3b82f6',
                                fontSize: '1rem',
                                minWidth: '300px'
                            }}
                        >
                            <option value="" disabled>Select a Client...</option>
                            <option value="all">All Clients</option>
                            {clientList.map(c => (
                                <option key={c.id} value={c.id}>{c.name}</option>
                            ))}
                        </select>
                    </div>
                </div>
            </div>
        );
    }

    return (
        <div>
            <h1 style={{ fontSize: '1.75rem', marginBottom: '1.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <BarChart size={28} />
                Analytics Dashboard
            </h1>

            {/* Filters */}
            <div className="glass-panel" style={{ marginBottom: '1.5rem' }}>
                <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', alignItems: 'center' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <Filter size={16} />
                        <span style={{ fontWeight: 'bold' }}>Filters:</span>
                    </div>

                    <select
                        value={selectedClient}
                        onChange={(e) => updateClient(e.target.value)}
                        style={{ padding: '0.5rem', borderRadius: '0.25rem', background: '#1e293b', color: 'white', border: '1px solid #334155' }}
                    >
                        <option value="" disabled>Select a Client...</option>
                        <option value="all">All Clients</option>
                        {clientList.map(c => (
                            <option key={c.id} value={c.id}>{c.name}</option>
                        ))}
                    </select>

                    <select
                        value={datasetType}
                        onChange={(e) => updateDatasetType(e.target.value)}
                        style={{ padding: '0.5rem', borderRadius: '0.25rem', background: '#1e293b', color: 'white', border: '1px solid #334155' }}
                    >
                        <option value="all">All Data Types</option>
                        <option value="job">Jobs Only</option>
                        <option value="concierge">Concierge Items Only</option>
                    </select>

                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <Calendar size={16} />
                        <input
                            type="date"
                            value={startDate}
                            onChange={(e) => updateDateRange(e.target.value, endDate)}
                            style={{ padding: '0.5rem', borderRadius: '0.25rem', background: '#1e293b', color: 'white', border: '1px solid #334155' }}
                        />
                        <span>to</span>
                        <input
                            type="date"
                            value={endDate}
                            onChange={(e) => updateDateRange(startDate, e.target.value)}
                            style={{ padding: '0.5rem', borderRadius: '0.25rem', background: '#1e293b', color: 'white', border: '1px solid #334155' }}
                        />
                    </div>

                    <button
                        onClick={fetchAnalytics}
                        disabled={loading}
                        style={{
                            padding: '0.5rem 1rem',
                            borderRadius: '0.25rem',
                            background: '#3b82f6',
                            color: 'white',
                            border: 'none',
                            cursor: 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '0.5rem'
                        }}
                    >
                        <RefreshCw size={16} className={loading ? 'spin' : ''} />
                        Refresh
                    </button>

                    <button
                        onClick={handleExport}
                        disabled={exporting || !stats}
                        style={{
                            padding: '0.5rem 1rem',
                            borderRadius: '0.25rem',
                            background: exporting ? '#475569' : '#059669',
                            color: 'white',
                            border: 'none',
                            cursor: exporting ? 'not-allowed' : 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '0.5rem'
                        }}
                        title={selectedClient === 'all'
                            ? 'Export all clients (runs as background task)'
                            : 'Export selected client data'}
                    >
                        {exporting ? <Loader size={16} className="spin" /> : <Download size={16} />}
                        {exporting ? 'Exporting...' : 'Export Data'}
                    </button>
                </div>

                {/* Export Progress Indicator */}
                {exportProgress && (
                    <div style={{
                        marginTop: '1rem',
                        padding: '0.75rem 1rem',
                        background: 'rgba(59, 130, 246, 0.2)',
                        borderRadius: '0.25rem',
                        border: '1px solid rgba(59, 130, 246, 0.4)',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.75rem'
                    }}>
                        <Loader size={18} className="spin" style={{ color: '#3b82f6' }} />
                        <span style={{ color: '#93c5fd' }}>{exportProgress}</span>
                        {selectedClient === 'all' && (
                            <span style={{ color: '#94a3b8', fontSize: '0.85rem', marginLeft: 'auto' }}>
                                Large exports run in the background
                            </span>
                        )}
                    </div>
                )}
            </div>

            {stats && (
                <>
                    {/* Summary Cards */}
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '1rem', marginBottom: '1.5rem' }}>
                        <StatCard
                            title="Total Items"
                            value={formatNumber(stats.summary.total_items)}
                            icon={FileText}
                            color="#3b82f6"
                        />
                        <StatCard
                            title="Cleansed"
                            value={formatNumber(stats.summary.cleansed_items)}
                            subtitle={stats.summary.total_items > 0 ? `${((stats.summary.cleansed_items / stats.summary.total_items) * 100).toFixed(1)}%` : '0%'}
                            icon={CheckCircle}
                            color="#10b981"
                        />
                        <StatCard
                            title="Deleted"
                            value={formatNumber(stats.summary.deleted_items)}
                            subtitle={stats.summary.total_items > 0 ? `${((stats.summary.deleted_items / stats.summary.total_items) * 100).toFixed(1)}%` : '0%'}
                            icon={Trash2}
                            color="#ef4444"
                            highlight={stats.summary.deleted_items > 0}
                        />
                        <StatCard
                            title="Rules Applied"
                            value={formatNumber(stats.summary.total_rules_applied)}
                            icon={Activity}
                            color="#f59e0b"
                        />
                    </div>

                    {/* Two Column Layout */}
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))', gap: '1.5rem', marginBottom: '1.5rem' }}>

                        {/* Action Types Distribution */}
                        <div className="glass-panel">
                            <h3 style={{ marginTop: 0, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                <PieChart size={20} />
                                Action Types Distribution
                            </h3>
                            {Object.keys(stats.action_types).length > 0 ? (
                                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                                    {Object.entries(stats.action_types)
                                        .sort((a, b) => b[1] - a[1])
                                        .map(([type, count]) => (
                                            <div key={type}>
                                                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.25rem' }}>
                                                    <span style={{ textTransform: 'capitalize', fontWeight: '500' }}>{type}</span>
                                                    <span style={{ color: '#94a3b8' }}>{count} ({((count / stats.summary.total_rules_applied) * 100).toFixed(1)}%)</span>
                                                </div>
                                                <div style={{ background: 'rgba(255,255,255,0.1)', height: '8px', borderRadius: '4px', overflow: 'hidden' }}>
                                                    <div style={{
                                                        width: `${(count / stats.summary.total_rules_applied) * 100}%`,
                                                        background: getActionColor(type),
                                                        height: '100%',
                                                        transition: 'width 0.3s ease'
                                                    }} />
                                                </div>
                                            </div>
                                        ))}
                                </div>
                            ) : (
                                <div style={{ color: '#94a3b8', textAlign: 'center', padding: '2rem' }}>No actions recorded yet.</div>
                            )}
                        </div>

                        {/* By Data Type */}
                        <div className="glass-panel">
                            <h3 style={{ marginTop: 0, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                <FileText size={20} />
                                By Data Type
                            </h3>
                            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                                <TypeCard
                                    title="Jobs"
                                    data={stats.by_type.jobs}
                                    color="#3b82f6"
                                />
                                <TypeCard
                                    title="Concierge Items"
                                    data={stats.by_type.concierge}
                                    color="#8b5cf6"
                                />
                            </div>
                        </div>
                    </div>

                    {/* Deletion Impact - Revenue Warning */}
                    {stats.deletion_rules.length > 0 && (
                        <div className="glass-panel" style={{ marginBottom: '1.5rem', borderLeft: '4px solid #ef4444' }}>
                            <h3 style={{ marginTop: 0, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem', color: '#ef4444' }}>
                                <AlertTriangle size={20} />
                                Deletion Impact (Revenue Risk)
                            </h3>
                            <p style={{ color: '#94a3b8', marginBottom: '1rem' }}>
                                These rules are removing items from reports. Review to ensure legitimate deletions.
                            </p>
                            <div style={{ overflowX: 'auto' }}>
                                <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                                    <thead>
                                        <tr style={{ borderBottom: '1px solid #334155', textAlign: 'left' }}>
                                            <th style={{ padding: '0.75rem' }}>Rule Name</th>
                                            <th style={{ padding: '0.75rem', textAlign: 'right' }}>Items Deleted</th>
                                            <th style={{ padding: '0.75rem', textAlign: 'right' }}>Total Applications</th>
                                            <th style={{ padding: '0.75rem', textAlign: 'right' }}>Deletion Rate</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {stats.deletion_rules.map((rule, idx) => (
                                            <tr key={idx} style={{ borderBottom: '1px solid #1e293b' }}>
                                                <td style={{ padding: '0.75rem', fontWeight: '500' }}>{rule.rule_name}</td>
                                                <td style={{ padding: '0.75rem', textAlign: 'right', color: '#ef4444', fontWeight: 'bold' }}>
                                                    {rule.deletion_count}
                                                </td>
                                                <td style={{ padding: '0.75rem', textAlign: 'right', color: '#94a3b8' }}>
                                                    {rule.total_applications}
                                                </td>
                                                <td style={{ padding: '0.75rem', textAlign: 'right' }}>
                                                    <span style={{
                                                        background: '#ef444420',
                                                        color: '#ef4444',
                                                        padding: '0.25rem 0.5rem',
                                                        borderRadius: '0.25rem',
                                                        fontSize: '0.875rem'
                                                    }}>
                                                        {((rule.deletion_count / rule.total_applications) * 100).toFixed(0)}%
                                                    </span>
                                                </td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    )}

                    {/* Top Rules Applied */}
                    <div className="glass-panel" style={{ marginBottom: '1.5rem' }}>
                        <h3 style={{ marginTop: 0, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                            <TrendingDown size={20} />
                            Top Rules Applied
                        </h3>
                        {stats.top_rules.length > 0 ? (
                            <div style={{ overflowX: 'auto' }}>
                                <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                                    <thead>
                                        <tr style={{ borderBottom: '1px solid #334155', textAlign: 'left' }}>
                                            <th style={{ padding: '0.75rem' }}>#</th>
                                            <th style={{ padding: '0.75rem' }}>Rule Name</th>
                                            <th style={{ padding: '0.75rem' }}>Action Types</th>
                                            <th style={{ padding: '0.75rem', textAlign: 'right' }}>Applications</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {stats.top_rules.slice(0, 10).map((rule, idx) => (
                                            <tr key={idx} style={{ borderBottom: '1px solid #1e293b' }}>
                                                <td style={{ padding: '0.75rem', color: '#64748b' }}>{idx + 1}</td>
                                                <td style={{ padding: '0.75rem', fontWeight: '500' }}>{rule.rule_name}</td>
                                                <td style={{ padding: '0.75rem' }}>
                                                    <div style={{ display: 'flex', gap: '0.25rem', flexWrap: 'wrap' }}>
                                                        {Object.entries(rule.action_types).map(([type, count]) => (
                                                            <span key={type} style={{
                                                                background: `${getActionColor(type)}30`,
                                                                color: getActionColor(type),
                                                                padding: '0.125rem 0.5rem',
                                                                borderRadius: '0.25rem',
                                                                fontSize: '0.75rem',
                                                                textTransform: 'capitalize'
                                                            }}>
                                                                {type}: {count}
                                                            </span>
                                                        ))}
                                                    </div>
                                                </td>
                                                <td style={{ padding: '0.75rem', textAlign: 'right', fontWeight: 'bold' }}>
                                                    {rule.count}
                                                </td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        ) : (
                            <div style={{ color: '#94a3b8', textAlign: 'center', padding: '2rem' }}>No rules applied yet.</div>
                        )}
                    </div>

                    {/* Recent Cleanse Runs */}
                    {stats.cleanse_runs.length > 0 && (
                        <div className="glass-panel">
                            <h3 style={{ marginTop: 0, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                <Activity size={20} />
                                Recent Cleanse Runs
                            </h3>
                            <div style={{ overflowX: 'auto' }}>
                                <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                                    <thead>
                                        <tr style={{ borderBottom: '1px solid #334155', textAlign: 'left' }}>
                                            <th style={{ padding: '0.75rem' }}>Client</th>
                                            <th style={{ padding: '0.75rem' }}>Type</th>
                                            <th style={{ padding: '0.75rem' }}>Period</th>
                                            <th style={{ padding: '0.75rem' }}>Mode</th>
                                            <th style={{ padding: '0.75rem' }}>Status</th>
                                            <th style={{ padding: '0.75rem', textAlign: 'right' }}>Processed</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {stats.cleanse_runs.map((run) => (
                                            <tr key={run.id} style={{ borderBottom: '1px solid #1e293b' }}>
                                                <td style={{ padding: '0.75rem' }}>{run.client}</td>
                                                <td style={{ padding: '0.75rem', textTransform: 'capitalize' }}>{run.dataset_type}</td>
                                                <td style={{ padding: '0.75rem', color: '#94a3b8' }}>
                                                    {new Date(run.start_date).toLocaleDateString()} - {new Date(run.end_date).toLocaleDateString()}
                                                </td>
                                                <td style={{ padding: '0.75rem', textTransform: 'capitalize' }}>{run.mode}</td>
                                                <td style={{ padding: '0.75rem' }}>
                                                    {run.is_committed ? (
                                                        <span style={{ color: '#10b981' }}>✓ Committed</span>
                                                    ) : (
                                                        <span style={{ color: '#f59e0b' }}>Pending</span>
                                                    )}
                                                </td>
                                                <td style={{ padding: '0.75rem', textAlign: 'right' }}>
                                                    {run.stats?.processed || 0}
                                                </td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    )}
                </>
            )}
        </div>
    );
};

const StatCard = ({ title, value, subtitle, icon: Icon, color, highlight }) => (
    <div className="glass-panel" style={{
        padding: '1.25rem',
        display: 'flex',
        alignItems: 'center',
        borderLeft: highlight ? `3px solid ${color}` : 'none'
    }}>
        <div style={{
            background: `${color}20`,
            padding: '0.75rem',
            borderRadius: '0.5rem',
            color: color,
            marginRight: '1rem'
        }}>
            <Icon size={22} />
        </div>
        <div>
            <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>{title}</div>
            <div style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{value}</div>
            {subtitle && <div style={{ fontSize: '0.75rem', color: '#64748b' }}>{subtitle}</div>}
        </div>
    </div>
);

const TypeCard = ({ title, data, color }) => (
    <div style={{
        background: 'rgba(0,0,0,0.2)',
        borderRadius: '0.5rem',
        padding: '1rem',
        borderTop: `3px solid ${color}`
    }}>
        <div style={{ fontWeight: 'bold', marginBottom: '0.75rem' }}>{title}</div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: '#94a3b8' }}>Total</span>
                <span style={{ fontWeight: 'bold' }}>{data.total}</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: '#10b981' }}>Cleansed</span>
                <span>{data.cleansed}</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: '#ef4444' }}>Deleted</span>
                <span>{data.deleted}</span>
            </div>
        </div>
    </div>
);

export default Analytics;
