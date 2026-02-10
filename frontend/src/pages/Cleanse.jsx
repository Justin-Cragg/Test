import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useClient } from '../context/ClientContext';
import api from '../api';
import { Play, Download, Loader, ArrowUp, ArrowDown, Trash2, RefreshCw, Lock, Unlock, AlertTriangle, Info, Eye, Globe, Users, Filter, X, Check } from 'lucide-react';
import RuleGroupDetailsModal from '../components/RuleGroupDetailsModal';

const Cleanse = () => {
    const [status, setStatus] = useState('idle'); // idle, cleansing, cleansed, error
    const [message, setMessage] = useState('');
    const [stats, setStats] = useState(null);

    // Rule Groups
    const [groups, setGroups] = useState([]);
    const [selectedGroups, setSelectedGroups] = useState([]);
    const [disabledRuleIds, setDisabledRuleIds] = useState({});  // Map of groupId -> Array of disabled rule IDs
    const [showRuleDetailsModal, setShowRuleDetailsModal] = useState(false);
    const [selectedGroupForDetails, setSelectedGroupForDetails] = useState(null);
    const [taskId, setTaskId] = useState(null);

    // Scheme filtering
    const [availableSchemes, setAvailableSchemes] = useState([]);
    const [selectedSchemeIds, setSelectedSchemeIds] = useState([]);
    const [schemeDropdownOpen, setSchemeDropdownOpen] = useState(false);
    const schemeDropdownRef = useRef(null);

    const [clients, setClients] = useState([]);

    // Context State
    const {
        selectedClientId,
        updateClient,
        datasetType,
        updateDatasetType,
        startDate,
        endDate,
        updateDateRange
    } = useClient();

    // Mode selection
    const [cleanseMode, setCleanseMode] = useState('continue'); // 'replace' or 'continue'

    // Preview data
    const [preview, setPreview] = useState(null);
    const [loadingPreview, setLoadingPreview] = useState(false);

    // Cleanse runs
    const [runs, setRuns] = useState([]);
    const [loadingRuns, setLoadingRuns] = useState(false);

    useEffect(() => {
        fetchClients();
        // Initial defaults are now handled by ClientContext
    }, []);

    useEffect(() => {
        if (selectedClientId) {
            fetchGroups();
            fetchRuns();
            // Reset state when client changes
            setStatus('idle');
            setMessage('');
            setStats(null);
            setTaskId(null);
            setPreview(null);
            setAvailableSchemes([]);
            setSelectedSchemeIds([]);
        } else {
            setGroups([]);
            setSelectedGroups([]);
            setRuns([]);
            setAvailableSchemes([]);
            setSelectedSchemeIds([]);
        }
    }, [selectedClientId]);

    // Fetch preview when date range or type changes
    useEffect(() => {
        if (selectedClientId && startDate && endDate) {
            fetchPreview();
            fetchRuns(); // Also refresh runs when period changes
        }
    }, [selectedClientId, datasetType, startDate, endDate, selectedSchemeIds]);

    // Poll for status
    useEffect(() => {
        let interval;
        if (status === 'cleansing' && taskId) {
            interval = setInterval(checkStatus, 2000);
        }
        return () => clearInterval(interval);
    }, [status, taskId]);

    // Close scheme dropdown when clicking outside
    useEffect(() => {
        const handleClickOutside = (event) => {
            if (schemeDropdownRef.current && !schemeDropdownRef.current.contains(event.target)) {
                setSchemeDropdownOpen(false);
            }
        };
        
        if (schemeDropdownOpen) {
            document.addEventListener('mousedown', handleClickOutside);
        }
        
        return () => {
            document.removeEventListener('mousedown', handleClickOutside);
        };
    }, [schemeDropdownOpen]);

    const fetchClients = async () => {
        try {
            const response = await api.get('/clients/');
            setClients(response.data);
        } catch (error) {
            console.error("Failed to fetch clients", error);
        }
    };

    const fetchGroups = async () => {
        try {
            const res = await api.get(`/rules/rule_groups/?client=${selectedClientId}`);
            setGroups(res.data);
            // Select all active by default
            setSelectedGroups(res.data.filter(g => g.is_active).map(g => g.id));
        } catch (error) {
            console.error("Failed to fetch groups", error);
        }
    };

    const fetchRuns = async () => {
        if (!selectedClientId) return;
        setLoadingRuns(true);
        try {
            const res = await api.get(`/cleanser/runs/?client_id=${selectedClientId}&type=${datasetType}`);

            // Filter runs to only show those overlapping with the selected period
            let filteredRuns = res.data;
            if (startDate && endDate) {
                const periodStart = new Date(startDate);
                const periodEnd = new Date(endDate);
                filteredRuns = res.data.filter(run => {
                    const runStart = new Date(run.start_date);
                    const runEnd = new Date(run.end_date);
                    // Check if runs overlap: run_start <= period_end AND run_end >= period_start
                    return runStart <= periodEnd && runEnd >= periodStart;
                });
            }

            setRuns(filteredRuns);
        } catch (error) {
            console.error("Failed to fetch runs", error);
        } finally {
            setLoadingRuns(false);
        }
    };

    const fetchPreview = useCallback(async () => {
        if (!selectedClientId || !startDate || !endDate) return;
        setLoadingPreview(true);
        try {
            const res = await api.post('/cleanser/preview/', {
                client_id: selectedClientId,
                type: datasetType,
                start_date: startDate,
                end_date: endDate,
                scheme_ids: selectedSchemeIds
            });
            setPreview(res.data);
            // Update available schemes from preview response
            if (res.data.available_schemes) {
                setAvailableSchemes(res.data.available_schemes);
            }
        } catch (error) {
            console.error("Failed to fetch preview", error);
            setPreview(null);
        } finally {
            setLoadingPreview(false);
        }
    }, [selectedClientId, datasetType, startDate, endDate, selectedSchemeIds]);

    const checkStatus = async () => {
        try {
            const res = await api.get(`/cleanser/status/${taskId}/`);
            const { status: taskStatus, result } = res.data;

            if (taskStatus === 'SUCCESS') {
                setStatus('cleansed');
                setStats(result);
                setMessage('Cleansing complete!');
                fetchRuns(); // Refresh runs list
                fetchPreview(); // Refresh preview
            } else if (taskStatus === 'FAILURE') {
                setStatus('error');
                setMessage('Cleansing task failed.');
            }
        } catch (error) {
            console.error("Failed to check status", error);
        }
    };

    const handleClientChange = (e) => {
        const newClientId = e.target.value;
        updateClient(newClientId);
    };

    const handleCleanse = async () => {
        if (!selectedClientId) return;
        if (selectedGroups.length === 0) {
            alert("Please select at least one rule group.");
            return;
        }
        if (!startDate || !endDate) {
            alert("Please select a date range.");
            return;
        }

        // Collect all disabled rule IDs from all selected groups
        const allDisabledRuleIds = selectedGroups.reduce((acc, groupId) => {
            const disabled = disabledRuleIds[groupId] || [];
            return [...acc, ...disabled];
        }, []);

        setStatus('cleansing');
        try {
            const response = await api.post('/cleanser/trigger/', {
                client_id: selectedClientId,
                rule_group_ids: selectedGroups,
                disabled_rule_ids: allDisabledRuleIds,
                scheme_ids: selectedSchemeIds,
                type: datasetType,
                start_date: startDate,
                end_date: endDate,
                mode: cleanseMode
            });
            setTaskId(response.data.task_id);

            let statusMessage = 'Processing started...';
            if (response.data.deleted_previous_runs > 0) {
                statusMessage += ` (${response.data.deleted_previous_runs} previous run(s) replaced)`;
            }
            if (response.data.has_committed_overlap) {
                statusMessage += ` (${response.data.committed_runs_count} committed runs will be skipped)`;
            }
            setMessage(statusMessage);
        } catch (error) {
            setStatus('error');
            setMessage(error.response?.data?.error || error.response?.data?.start_date?.[0] || 'Cleansing trigger failed');
        }
    };

    const handleDownload = async () => {
        if (!selectedClientId) return;

        try {
            // Build URL with date range parameters for period-based download
            let url = `/cleanser/download/${selectedClientId}/`;
            const params = new URLSearchParams();

            // Pass the current date range and dataset type to get all runs in the period
            if (startDate) params.append('start_date', startDate);
            if (endDate) params.append('end_date', endDate);
            if (datasetType) params.append('type', datasetType);

            if (params.toString()) {
                url += `?${params.toString()}`;
            }

            const response = await api.get(url, {
                responseType: 'blob'
            });

            const url_blob = window.URL.createObjectURL(new Blob([response.data]));
            const link = document.createElement('a');
            link.href = url_blob;
            link.setAttribute('download', `cleansing_report_${selectedClientId}_${startDate}_to_${endDate}.xlsx`);
            document.body.appendChild(link);
            link.click();
            link.parentNode.removeChild(link);
        } catch (error) {
            console.error("Download failed", error);
            alert(error.response?.data?.error || 'Download failed');
        }
    };

    const handleDownloadRun = async (runId) => {
        try {
            const response = await api.get(`/cleanser/runs/${runId}/download/`, {
                responseType: 'blob'
            });

            const url = window.URL.createObjectURL(new Blob([response.data]));
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', `cleansing_report_run${runId}.xlsx`);
            document.body.appendChild(link);
            link.click();
            link.parentNode.removeChild(link);
        } catch (error) {
            console.error("Download failed", error);
            alert(error.response?.data?.error || 'Download failed');
        }
    };

    const handleDeleteRun = async (runId) => {
        if (!window.confirm('Are you sure you want to delete this run? This will restore affected items to their previous state.')) {
            return;
        }
        try {
            await api.delete(`/cleanser/runs/${runId}/`);
            fetchRuns();
            fetchPreview();
        } catch (error) {
            alert(error.response?.data?.error || 'Failed to delete run');
        }
    };

    const handleCommitRun = async (runId) => {
        if (!window.confirm('Are you sure you want to commit this run? Committed runs cannot be modified without admin access.')) {
            return;
        }
        try {
            await api.post(`/cleanser/runs/${runId}/commit/`);
            fetchRuns();
            fetchPreview();
        } catch (error) {
            alert(error.response?.data?.error || 'Failed to commit run');
        }
    };

    const handleUncommitRun = async (runId) => {
        if (!window.confirm('Are you sure you want to uncommit this run?')) {
            return;
        }
        try {
            await api.post(`/cleanser/runs/${runId}/uncommit/`);
            fetchRuns();
            fetchPreview();
        } catch (error) {
            alert(error.response?.data?.error || 'Failed to uncommit run');
        }
    };

    const toggleGroup = (id) => {
        if (selectedGroups.includes(id)) {
            setSelectedGroups(selectedGroups.filter(g => g !== id));
            // Clean up disabled rules for this group
            const newDisabledRules = { ...disabledRuleIds };
            delete newDisabledRules[id];
            setDisabledRuleIds(newDisabledRules);
        } else {
            setSelectedGroups([...selectedGroups, id]);
        }
    };

    const openRuleDetails = (groupId) => {
        setSelectedGroupForDetails(groupId);
        setShowRuleDetailsModal(true);
    };

    const handleSaveRuleSelection = (groupId, disabled) => {
        setDisabledRuleIds({
            ...disabledRuleIds,
            [groupId]: disabled
        });
    };

    const moveGroup = (index, direction) => {
        const newGroups = [...selectedGroups];
        const targetIndex = direction === 'up' ? index - 1 : index + 1;

        if (targetIndex >= 0 && targetIndex < newGroups.length) {
            [newGroups[index], newGroups[targetIndex]] = [newGroups[targetIndex], newGroups[index]];
            setSelectedGroups(newGroups);
        }
    };

    const formatDate = (dateStr) => {
        if (!dateStr) return '-';
        return new Date(dateStr).toLocaleDateString();
    };

    const formatDateTime = (dateStr) => {
        if (!dateStr) return '-';
        const date = new Date(dateStr);
        return date.toLocaleString('en-US', {
            month: 'short',
            day: 'numeric',
            year: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    };

    // Scheme selection helpers
    const toggleScheme = (schemeId) => {
        if (selectedSchemeIds.includes(schemeId)) {
            setSelectedSchemeIds(selectedSchemeIds.filter(id => id !== schemeId));
        } else {
            setSelectedSchemeIds([...selectedSchemeIds, schemeId]);
        }
    };

    const selectAllSchemes = () => {
        setSelectedSchemeIds(availableSchemes.map(s => s.scheme_id));
    };

    const clearSchemeSelection = () => {
        setSelectedSchemeIds([]);
    };

    const getSchemeDisplayText = () => {
        if (selectedSchemeIds.length === 0) {
            return 'All Schemes';
        }
        if (selectedSchemeIds.length === 1) {
            const scheme = availableSchemes.find(s => s.scheme_id === selectedSchemeIds[0]);
            return scheme?.scheme_name || selectedSchemeIds[0];
        }
        return `${selectedSchemeIds.length} schemes selected`;
    };

    return (
        <div>
            <h1 style={{ fontSize: '2rem', marginBottom: '1.5rem' }}>Data Cleansing</h1>

            {/* Configuration Panel - All controls in one box */}
            <div className="glass-panel" style={{ marginBottom: '1.5rem', position: 'relative', zIndex: 10 }}>
                <h3 style={{ marginTop: 0, marginBottom: '1rem' }}>Configuration</h3>
                <div style={{ display: 'grid', gridTemplateColumns: selectedClientId ? 'repeat(4, 1fr)' : 'repeat(3, 1fr)', gap: '1.5rem' }}>
                    {/* Column 1: Client & Data Type */}
                    <div>
                        <div style={{ marginBottom: '1.5rem' }}>
                            <label style={{ display: 'block', marginBottom: '0.4rem', color: '#94a3b8', fontSize: '0.875rem', fontWeight: 500 }}>Client</label>
                            <select
                                className="input-field"
                                value={selectedClientId}
                                onChange={handleClientChange}
                                style={{ width: '100%' }}
                            >
                                <option value="">-- Select Client --</option>
                                {clients.map(client => (
                                    <option key={client.id} value={client.id}>{client.name}</option>
                                ))}
                            </select>
                        </div>
                        <div>
                            <label style={{ display: 'block', marginBottom: '0.4rem', color: '#94a3b8', fontSize: '0.875rem', fontWeight: 500 }}>Data Type</label>
                            <select
                                className="input-field"
                                value={datasetType}
                                onChange={(e) => updateDatasetType(e.target.value)}
                                style={{ width: '100%' }}
                            >
                                <option value="job">Job (v1)</option>
                                <option value="concierge">Concierge (v2)</option>
                            </select>
                        </div>
                    </div>

                    {/* Column 2: Date Range (only shown when client selected) */}
                    {selectedClientId && (
                        <div>
                            <div style={{ marginBottom: '1.5rem' }}>
                                <label style={{ display: 'block', marginBottom: '0.4rem', color: '#94a3b8', fontSize: '0.875rem', fontWeight: 500 }}>Start Date</label>
                                <input
                                    type="date"
                                    className="input-field"
                                    value={startDate}
                                    onChange={(e) => updateDateRange(e.target.value, endDate)}
                                    style={{ width: '100%' }}
                                />
                            </div>
                            <div style={{ marginBottom: '0.75rem' }}>
                                <label style={{ display: 'block', marginBottom: '0.4rem', color: '#94a3b8', fontSize: '0.875rem', fontWeight: 500 }}>End Date</label>
                                <input
                                    type="date"
                                    className="input-field"
                                    value={endDate}
                                    onChange={(e) => updateDateRange(startDate, e.target.value)}
                                    style={{ width: '100%' }}
                                />
                            </div>
                            <button
                                className="btn"
                                onClick={fetchPreview}
                                disabled={loadingPreview}
                                style={{ padding: '0.5rem 1rem', width: '100%' }}
                            >
                                <RefreshCw size={16} className={loadingPreview ? 'spin' : ''} style={{ marginRight: '0.5rem' }} />
                                Preview
                            </button>
                        </div>
                    )}

                    {/* Column 3: Scheme Filter (only shown when client selected) */}
                    {selectedClientId && (
                        <div style={{ position: 'relative', zIndex: 100 }}>
                            <label style={{ display: 'block', marginBottom: '0.4rem', color: '#94a3b8', fontSize: '0.875rem', fontWeight: 500 }}>
                                <Filter size={14} style={{ marginRight: '0.3rem', verticalAlign: 'middle' }} />
                                Scheme Filter
                            </label>
                            <div style={{ position: 'relative' }} ref={schemeDropdownRef}>
                                <button
                                    type="button"
                                    onClick={() => setSchemeDropdownOpen(!schemeDropdownOpen)}
                                    className="input-field"
                                    style={{
                                        width: '100%',
                                        textAlign: 'left',
                                        display: 'flex',
                                        justifyContent: 'space-between',
                                        alignItems: 'center',
                                        cursor: 'pointer',
                                        background: selectedSchemeIds.length > 0 ? 'rgba(59, 130, 246, 0.1)' : 'transparent',
                                        borderColor: selectedSchemeIds.length > 0 ? '#3b82f6' : undefined
                                    }}
                                >
                                    <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                        {getSchemeDisplayText()}
                                    </span>
                                    <span style={{ color: '#64748b', marginLeft: '0.5rem' }}>▾</span>
                                </button>
                                
                                {schemeDropdownOpen && (
                                    <div style={{
                                        position: 'absolute',
                                        top: '100%',
                                        left: 0,
                                        right: 0,
                                        background: '#1e293b',
                                        border: '1px solid #334155',
                                        borderRadius: '0.5rem',
                                        marginTop: '0.25rem',
                                        zIndex: 1000,
                                        maxHeight: '280px',
                                        overflow: 'hidden',
                                        display: 'flex',
                                        flexDirection: 'column',
                                        boxShadow: '0 10px 25px rgba(0,0,0,0.5)'
                                    }}>
                                        {/* Header with actions */}
                                        <div style={{
                                            display: 'flex',
                                            justifyContent: 'space-between',
                                            alignItems: 'center',
                                            padding: '0.5rem 0.75rem',
                                            borderBottom: '1px solid #334155',
                                            background: '#0f172a'
                                        }}>
                                            <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
                                                {availableSchemes.length} scheme{availableSchemes.length !== 1 ? 's' : ''} available
                                            </span>
                                            <div style={{ display: 'flex', gap: '0.5rem' }}>
                                                <button
                                                    type="button"
                                                    onClick={selectAllSchemes}
                                                    style={{
                                                        fontSize: '0.7rem',
                                                        padding: '0.2rem 0.5rem',
                                                        background: 'rgba(59, 130, 246, 0.2)',
                                                        border: '1px solid #3b82f6',
                                                        borderRadius: '0.25rem',
                                                        color: '#60a5fa',
                                                        cursor: 'pointer'
                                                    }}
                                                >
                                                    Select All
                                                </button>
                                                <button
                                                    type="button"
                                                    onClick={clearSchemeSelection}
                                                    style={{
                                                        fontSize: '0.7rem',
                                                        padding: '0.2rem 0.5rem',
                                                        background: 'rgba(100, 116, 139, 0.2)',
                                                        border: '1px solid #64748b',
                                                        borderRadius: '0.25rem',
                                                        color: '#94a3b8',
                                                        cursor: 'pointer'
                                                    }}
                                                >
                                                    Clear
                                                </button>
                                            </div>
                                        </div>
                                        
                                        {/* Scheme list */}
                                        <div style={{ overflowY: 'auto', maxHeight: '200px' }}>
                                            {availableSchemes.length === 0 ? (
                                                <div style={{ padding: '1rem', color: '#64748b', textAlign: 'center', fontSize: '0.875rem' }}>
                                                    No schemes found for selected period
                                                </div>
                                            ) : (
                                                availableSchemes.map(scheme => (
                                                    <button
                                                        key={scheme.scheme_id}
                                                        type="button"
                                                        onClick={() => toggleScheme(scheme.scheme_id)}
                                                        onKeyDown={(e) => {
                                                            if (e.key === 'Enter' || e.key === ' ') {
                                                                e.preventDefault();
                                                                toggleScheme(scheme.scheme_id);
                                                            }
                                                        }}
                                                        style={{
                                                            width: '100%',
                                                            display: 'flex',
                                                            alignItems: 'center',
                                                            padding: '0.5rem 0.75rem',
                                                            cursor: 'pointer',
                                                            background: selectedSchemeIds.includes(scheme.scheme_id) ? 'rgba(59, 130, 246, 0.15)' : 'transparent',
                                                            border: 'none',
                                                            borderLeft: selectedSchemeIds.includes(scheme.scheme_id) ? '3px solid #3b82f6' : '3px solid transparent',
                                                            textAlign: 'left'
                                                        }}
                                                        onMouseEnter={(e) => e.currentTarget.style.background = selectedSchemeIds.includes(scheme.scheme_id) ? 'rgba(59, 130, 246, 0.25)' : 'rgba(255,255,255,0.05)'}
                                                        onMouseLeave={(e) => e.currentTarget.style.background = selectedSchemeIds.includes(scheme.scheme_id) ? 'rgba(59, 130, 246, 0.15)' : 'transparent'}
                                                    >
                                                        <div style={{
                                                            width: '18px',
                                                            height: '18px',
                                                            borderRadius: '4px',
                                                            border: selectedSchemeIds.includes(scheme.scheme_id) ? '2px solid #3b82f6' : '2px solid #64748b',
                                                            background: selectedSchemeIds.includes(scheme.scheme_id) ? '#3b82f6' : 'transparent',
                                                            marginRight: '0.75rem',
                                                            display: 'flex',
                                                            alignItems: 'center',
                                                            justifyContent: 'center',
                                                            flexShrink: 0
                                                        }}>
                                                            {selectedSchemeIds.includes(scheme.scheme_id) && (
                                                                <Check size={12} color="white" />
                                                            )}
                                                        </div>
                                                        <div style={{ flex: 1, minWidth: 0 }}>
                                                            <div style={{ fontSize: '0.875rem', fontWeight: 500, color: '#e2e8f0', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                                                {scheme.scheme_name}
                                                            </div>
                                                            <div style={{ fontSize: '0.7rem', color: '#64748b' }}>
                                                                {scheme.scheme_id} • {scheme.count} item{scheme.count !== 1 ? 's' : ''}
                                                            </div>
                                                        </div>
                                                    </button>
                                                ))
                                            )}
                                        </div>
                                    </div>
                                )}
                            </div>
                            
                            {/* Selected schemes summary */}
                            {selectedSchemeIds.length > 0 && (
                                <div style={{ marginTop: '0.5rem' }}>
                                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.25rem' }}>
                                        {selectedSchemeIds.slice(0, 3).map(schemeId => {
                                            const scheme = availableSchemes.find(s => s.scheme_id === schemeId);
                                            return (
                                                <span
                                                    key={schemeId}
                                                    style={{
                                                        display: 'inline-flex',
                                                        alignItems: 'center',
                                                        gap: '0.25rem',
                                                        padding: '0.15rem 0.4rem',
                                                        background: 'rgba(59, 130, 246, 0.2)',
                                                        border: '1px solid #3b82f6',
                                                        borderRadius: '999px',
                                                        fontSize: '0.7rem',
                                                        color: '#60a5fa'
                                                    }}
                                                >
                                                    {scheme?.scheme_name || schemeId}
                                                    <X
                                                        size={10}
                                                        style={{ cursor: 'pointer' }}
                                                        onClick={(e) => {
                                                            e.stopPropagation();
                                                            toggleScheme(schemeId);
                                                        }}
                                                    />
                                                </span>
                                            );
                                        })}
                                        {selectedSchemeIds.length > 3 && (
                                            <span style={{ fontSize: '0.7rem', color: '#64748b', alignSelf: 'center' }}>
                                                +{selectedSchemeIds.length - 3} more
                                            </span>
                                        )}
                                    </div>
                                </div>
                            )}
                        </div>
                    )}

                    {/* Column 4: Cleansing Mode (only shown when client selected) */}
                    {selectedClientId && (
                        <div>
                            <label style={{ display: 'block', marginBottom: '0.6rem', color: '#94a3b8', fontSize: '0.875rem', fontWeight: 500 }}>Cleansing Mode</label>
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                                <label style={{
                                    padding: '0.6rem',
                                    border: cleanseMode === 'continue' ? '2px solid #3b82f6' : '1px solid #64748b',
                                    borderRadius: '0.4rem',
                                    cursor: 'pointer',
                                    background: cleanseMode === 'continue' ? 'rgba(59, 130, 246, 0.1)' : 'transparent',
                                    fontSize: '0.875rem'
                                }}>
                                    <input
                                        type="radio"
                                        name="cleanseMode"
                                        value="continue"
                                        checked={cleanseMode === 'continue'}
                                        onChange={(e) => setCleanseMode(e.target.value)}
                                        style={{ marginRight: '0.4rem' }}
                                    />
                                    <strong>Continue</strong>
                                </label>
                                <label style={{
                                    padding: '0.6rem',
                                    border: cleanseMode === 'replace' ? '2px solid #3b82f6' : '1px solid #64748b',
                                    borderRadius: '0.4rem',
                                    cursor: 'pointer',
                                    background: cleanseMode === 'replace' ? 'rgba(59, 130, 246, 0.1)' : 'transparent',
                                    fontSize: '0.875rem'
                                }}>
                                    <input
                                        type="radio"
                                        name="cleanseMode"
                                        value="replace"
                                        checked={cleanseMode === 'replace'}
                                        onChange={(e) => setCleanseMode(e.target.value)}
                                        style={{ marginRight: '0.4rem' }}
                                    />
                                    <strong>Replace</strong>
                                </label>
                            </div>
                        </div>
                    )}
                </div>
            </div>

            {selectedClientId && (
                <>
                    {/* Preview Panel */}
                    {preview && (
                        <div className="glass-panel" style={{ marginBottom: '1rem' }}>
                            <h3 style={{ marginTop: 0, marginBottom: '0.5rem', fontSize: '0.95rem', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                                <span>
                                    <Info size={16} style={{ marginRight: '0.4rem', verticalAlign: 'middle' }} />
                                    Preview Summary
                                </span>
                                {selectedSchemeIds.length > 0 && (
                                    <span style={{ 
                                        fontSize: '0.75rem', 
                                        color: '#60a5fa', 
                                        fontWeight: 'normal',
                                        display: 'flex',
                                        alignItems: 'center',
                                        gap: '0.25rem'
                                    }}>
                                        <Filter size={12} />
                                        Filtered by {selectedSchemeIds.length} scheme{selectedSchemeIds.length !== 1 ? 's' : ''}
                                    </span>
                                )}
                            </h3>
                            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: '0.5rem', textAlign: 'center', marginBottom: '0.5rem' }}>
                                <div style={{ background: 'rgba(255,255,255,0.05)', padding: '0.6rem', borderRadius: '0.5rem' }}>
                                    <div style={{ fontSize: '1.1rem', fontWeight: 'bold' }}>{preview.items_in_range}</div>
                                    <div style={{ fontSize: '0.7rem', color: '#94a3b8', marginTop: '0.2rem' }}>Items in Period</div>
                                </div>
                                <div style={{ background: 'rgba(255,255,255,0.05)', padding: '0.6rem', borderRadius: '0.5rem' }}>
                                    <div style={{ fontSize: '1.1rem', fontWeight: 'bold', color: '#22c55e' }}>{preview.available_for_cleansing}</div>
                                    <div style={{ fontSize: '0.7rem', color: '#94a3b8', marginTop: '0.2rem' }}>Available to Cleanse</div>
                                </div>
                                <div style={{ background: 'rgba(255,255,255,0.05)', padding: '0.6rem', borderRadius: '0.5rem' }}>
                                    <div style={{ fontSize: '1.1rem', fontWeight: 'bold', color: '#fbbf24' }}>{preview.previously_cleansed}</div>
                                    <div style={{ fontSize: '0.7rem', color: '#94a3b8', marginTop: '0.2rem' }}>Previously Cleansed</div>
                                </div>
                                <div style={{ background: 'rgba(255,255,255,0.05)', padding: '0.6rem', borderRadius: '0.5rem' }}>
                                    <div style={{ fontSize: '1.1rem', fontWeight: 'bold', color: '#ef4444' }}>{preview.in_committed_runs}</div>
                                    <div style={{ fontSize: '0.7rem', color: '#94a3b8', marginTop: '0.2rem' }}>In Committed Runs</div>
                                </div>
                            </div>

                            {preview.committed_runs?.length > 0 && (
                                <div style={{ background: 'rgba(239, 68, 68, 0.1)', border: '1px solid #ef4444', borderRadius: '0.5rem', padding: '0.6rem', marginBottom: '0.5rem' }}>
                                    <div style={{ display: 'flex', alignItems: 'center', marginBottom: '0.3rem' }}>
                                        <AlertTriangle size={14} style={{ color: '#ef4444', marginRight: '0.4rem' }} />
                                        <strong style={{ color: '#ef4444' }}>Committed Runs in Period</strong>
                                    </div>
                                    <p style={{ color: '#94a3b8', margin: 0, fontSize: '0.85rem' }}>
                                        {preview.committed_runs.length} committed run(s) overlap with this period.
                                        Items in these runs will be skipped.
                                    </p>
                                </div>
                            )}

                            {preview.uncommitted_runs?.length > 0 && (
                                <div style={{ background: 'rgba(251, 191, 36, 0.1)', border: '1px solid #fbbf24', borderRadius: '0.5rem', padding: '0.6rem' }}>
                                    <div style={{ display: 'flex', alignItems: 'center', marginBottom: '0.3rem' }}>
                                        <Info size={14} style={{ color: '#fbbf24', marginRight: '0.4rem' }} />
                                        <strong style={{ color: '#fbbf24' }}>Uncommitted Runs in Period</strong>
                                    </div>
                                    <p style={{ color: '#94a3b8', margin: 0, fontSize: '0.85rem' }}>
                                        {preview.uncommitted_runs.length} uncommitted run(s) exist.
                                        Use "Continue" mode to add to existing cleanses, or "Replace" to start fresh.
                                    </p>
                                </div>
                            )}
                        </div>
                    )}

                    {/* Rule Groups Selection */}
                    <div className="glass-panel" style={{ marginBottom: '1.5rem' }}>
                        <h3 style={{ marginTop: 0, marginBottom: '0.75rem' }}>Run Cleansing Rules</h3>

                        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem', marginBottom: '1.5rem' }}>
                            <div>
                                <h4 style={{ marginTop: 0, marginBottom: '0.75rem', fontSize: '0.95rem' }}>Available Groups</h4>
                                <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
                                    {groups.filter(g => !selectedGroups.includes(g.id)).map(group => (
                                        <div
                                            key={group.id}
                                            onClick={() => toggleGroup(group.id)}
                                            style={{
                                                padding: '0.5rem 1rem',
                                                borderRadius: '20px',
                                                border: '1px solid #64748b',
                                                color: '#94a3b8',
                                                cursor: 'pointer',
                                                userSelect: 'none',
                                                display: 'flex',
                                                alignItems: 'center',
                                                gap: '0.5rem'
                                            }}
                                        >
                                            {group.is_global && <Globe size={12} color="#a78bfa" />}
                                            {!group.is_global && group.shared_with?.length > 0 && <Users size={12} color="#60a5fa" />}
                                            {group.name}
                                        </div>
                                    ))}
                                    {groups.length === 0 && <div style={{ color: '#94a3b8', fontStyle: 'italic' }}>No rule groups found.</div>}
                                </div>
                            </div>

                            <div style={{ flex: 1 }}>
                                <h4 style={{ marginTop: 0, marginBottom: '0.75rem', fontSize: '0.95rem' }}>Selected Groups (Execution Order)</h4>
                                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                                    {selectedGroups.map((groupId, index) => {
                                        const group = groups.find(g => g.id === groupId);
                                        if (!group) return null;
                                        return (
                                            <div
                                                key={groupId}
                                                style={{
                                                    padding: '0.5rem 1rem',
                                                    borderRadius: '8px',
                                                    border: '1px solid #3b82f6',
                                                    background: 'rgba(59, 130, 246, 0.1)',
                                                    color: '#fff',
                                                    display: 'flex',
                                                    justifyContent: 'space-between',
                                                    alignItems: 'center'
                                                }}
                                            >
                                                <span>
                                                    {index + 1}.
                                                    {group.is_global && <Globe size={12} color="#a78bfa" style={{ marginRight: '4px' }} />}
                                                    {!group.is_global && group.shared_with?.length > 0 && <Users size={12} color="#60a5fa" style={{ marginRight: '4px' }} />}
                                                    {group.name}
                                                </span>
                                                <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                                                    <button
                                                        onClick={(e) => {
                                                            e.stopPropagation();
                                                            openRuleDetails(groupId);
                                                        }}
                                                        title="View and configure rules"
                                                        style={{
                                                            background: 'none',
                                                            border: 'none',
                                                            color: '#60a5fa',
                                                            cursor: 'pointer',
                                                            padding: '4px',
                                                            display: 'flex',
                                                            alignItems: 'center'
                                                        }}
                                                    >
                                                        <Eye size={16} />
                                                    </button>
                                                    <button
                                                        onClick={() => moveGroup(index, 'up')}
                                                        disabled={index === 0}
                                                        style={{ background: 'none', border: 'none', color: index === 0 ? '#475569' : '#94a3b8', cursor: index === 0 ? 'default' : 'pointer', padding: 0 }}
                                                    >
                                                        <ArrowUp size={14} />
                                                    </button>
                                                    <button
                                                        onClick={() => moveGroup(index, 'down')}
                                                        disabled={index === selectedGroups.length - 1}
                                                        style={{ background: 'none', border: 'none', color: index === selectedGroups.length - 1 ? '#475569' : '#94a3b8', cursor: index === selectedGroups.length - 1 ? 'default' : 'pointer', padding: 0 }}
                                                    >
                                                        <ArrowDown size={14} />
                                                    </button>
                                                    <button
                                                        onClick={() => toggleGroup(groupId)}
                                                        style={{ background: 'none', border: 'none', color: '#ef4444', cursor: 'pointer', padding: 0, marginLeft: '0.5rem' }}
                                                    >
                                                        <Trash2 size={14} />
                                                    </button>
                                                </div>
                                            </div>
                                        );
                                    })}
                                    {selectedGroups.length === 0 && <div style={{ color: '#94a3b8', fontStyle: 'italic' }}>No groups selected.</div>}
                                </div>
                            </div>
                        </div>

                        <div style={{ marginTop: '2rem' }}>
                            <button
                                className="btn"
                                onClick={handleCleanse}
                                disabled={status === 'cleansing' || selectedGroups.length === 0 || !startDate || !endDate || (preview?.available_for_cleansing === 0)}
                            >
                                {status === 'cleansing' ? <><Loader size={18} className="spin" style={{ marginRight: '0.5rem' }} /> Processing...</> : <><Play size={18} style={{ marginRight: '0.5rem' }} /> Run Cleanse</>}
                            </button>
                            {preview?.available_for_cleansing === 0 && (
                                <span style={{ marginLeft: '1rem', color: '#ef4444' }}>No items available to cleanse in this period.</span>
                            )}
                        </div>

                        {status === 'cleansed' && stats && (
                            <div style={{ marginTop: '1rem', padding: '0.75rem', background: 'rgba(255,255,255,0.05)', borderRadius: '0.5rem' }}>
                                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '0.75rem', textAlign: 'center' }}>
                                    <div>
                                        <div style={{ fontSize: '1.25rem', fontWeight: 'bold' }}>{stats.processed || 0}</div>
                                        <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '0.25rem' }}>Processed</div>
                                    </div>
                                    <div>
                                        <div style={{ fontSize: '1.25rem', fontWeight: 'bold', color: '#fbbf24' }}>{stats.changes || 0}</div>
                                        <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '0.25rem' }}>Changes</div>
                                    </div>
                                    <div>
                                        <div style={{ fontSize: '1.25rem', fontWeight: 'bold', color: '#ef4444' }}>{stats.deleted || 0}</div>
                                        <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '0.25rem' }}>Deleted</div>
                                    </div>
                                    <div>
                                        <div style={{ fontSize: '1.25rem', fontWeight: 'bold', color: '#3b82f6' }}>{stats.split || 0}</div>
                                        <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '0.25rem' }}>Split</div>
                                    </div>
                                    <div>
                                        <div style={{ fontSize: '1.25rem', fontWeight: 'bold', color: '#64748b' }}>{stats.skipped || 0}</div>
                                        <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '0.25rem' }}>Skipped</div>
                                    </div>
                                </div>
                            </div>
                        )}
                    </div>

                    {/* Previous Runs */}
                    <div className="glass-panel" style={{ marginBottom: '1.5rem' }}>
                        <h3 style={{ marginTop: 0, marginBottom: '0.75rem', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                            <span>Previous Cleansing Runs</span>
                            {runs.length > 0 && (
                                <span style={{ fontSize: '0.875rem', color: '#64748b', fontWeight: 'normal' }}>
                                    {runs.length} run{runs.length !== 1 ? 's' : ''}
                                </span>
                            )}
                        </h3>
                        {runs.length === 0 ? (
                            <p style={{ color: '#64748b', textAlign: 'center', padding: '1.5rem' }}>No cleansing runs for this period</p>
                        ) : (
                            <div style={{ overflowX: 'auto' }}>
                                <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                                    <thead>
                                        <tr style={{ borderBottom: '1px solid #334155' }}>
                                            <th style={{ textAlign: 'left', padding: '0.75rem', color: '#94a3b8' }}>Period</th>
                                            <th style={{ textAlign: 'left', padding: '0.75rem', color: '#94a3b8' }}>Mode</th>
                                            <th style={{ textAlign: 'left', padding: '0.75rem', color: '#94a3b8' }}>Status</th>
                                            <th style={{ textAlign: 'center', padding: '0.75rem', color: '#94a3b8' }}>Processed</th>
                                            <th style={{ textAlign: 'center', padding: '0.75rem', color: '#94a3b8' }}>Changes</th>
                                            <th style={{ textAlign: 'center', padding: '0.75rem', color: '#94a3b8' }}>Deleted</th>
                                            <th style={{ textAlign: 'center', padding: '0.75rem', color: '#94a3b8' }}>Split</th>
                                            <th style={{ textAlign: 'center', padding: '0.75rem', color: '#94a3b8' }}>Skipped</th>
                                            <th style={{ textAlign: 'left', padding: '0.75rem', color: '#94a3b8' }}>Completed</th>
                                            <th style={{ textAlign: 'center', padding: '0.75rem', color: '#94a3b8' }}>Actions</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {runs.map(run => (
                                            <tr key={run.id} style={{ borderBottom: '1px solid #1e293b' }}>
                                                <td style={{ padding: '0.75rem' }}>
                                                    {formatDate(run.start_date)} - {formatDate(run.end_date)}
                                                </td>
                                                <td style={{ padding: '0.75rem', textTransform: 'capitalize' }}>{run.mode}</td>
                                                <td style={{ padding: '0.75rem' }}>
                                                    <span style={{
                                                        padding: '0.25rem 0.5rem',
                                                        borderRadius: '4px',
                                                        fontSize: '0.75rem',
                                                        background: run.status === 'completed' ? 'rgba(34, 197, 94, 0.2)' :
                                                            run.status === 'running' ? 'rgba(59, 130, 246, 0.2)' :
                                                                run.status === 'failed' ? 'rgba(239, 68, 68, 0.2)' : 'rgba(100, 116, 139, 0.2)',
                                                        color: run.status === 'completed' ? '#22c55e' :
                                                            run.status === 'running' ? '#3b82f6' :
                                                                run.status === 'failed' ? '#ef4444' : '#64748b'
                                                    }}>
                                                        {run.status}
                                                    </span>
                                                    {run.is_committed && (
                                                        <span style={{ marginLeft: '0.5rem', color: '#fbbf24' }}>
                                                            <Lock size={12} />
                                                        </span>
                                                    )}
                                                </td>
                                                <td style={{ textAlign: 'center', padding: '0.75rem' }}>{run.stats?.processed || '-'}</td>
                                                <td style={{ textAlign: 'center', padding: '0.75rem', color: '#fbbf24' }}>{run.stats?.changes || '-'}</td>
                                                <td style={{ textAlign: 'center', padding: '0.75rem', color: '#ef4444' }}>{run.stats?.deleted || '-'}</td>
                                                <td style={{ textAlign: 'center', padding: '0.75rem', color: '#3b82f6' }}>{run.stats?.split || '-'}</td>
                                                <td style={{ textAlign: 'center', padding: '0.75rem', color: '#64748b' }}>{run.stats?.skipped || '-'}</td>
                                                <td style={{ padding: '0.75rem', color: '#94a3b8', fontSize: '0.875rem' }}>
                                                    {run.status === 'completed' ? formatDateTime(run.updated_at) : '-'}
                                                </td>
                                                <td style={{ textAlign: 'center', padding: '0.75rem' }}>
                                                    <div style={{ display: 'flex', gap: '0.5rem', justifyContent: 'center' }}>
                                                        {run.status === 'completed' && (
                                                            <button
                                                                onClick={() => handleDownloadRun(run.id)}
                                                                title="Download report"
                                                                style={{ background: 'none', border: 'none', color: '#3b82f6', cursor: 'pointer', padding: '0.25rem' }}
                                                            >
                                                                <Download size={16} />
                                                            </button>
                                                        )}
                                                        {run.is_committed ? (
                                                            <button
                                                                onClick={() => handleUncommitRun(run.id)}
                                                                title="Uncommit (Admin only)"
                                                                style={{ background: 'none', border: 'none', color: '#fbbf24', cursor: 'pointer', padding: '0.25rem' }}
                                                            >
                                                                <Unlock size={16} />
                                                            </button>
                                                        ) : (
                                                            <>
                                                                <button
                                                                    onClick={() => handleCommitRun(run.id)}
                                                                    title="Commit run"
                                                                    disabled={run.status !== 'completed'}
                                                                    style={{
                                                                        background: 'none',
                                                                        border: 'none',
                                                                        color: run.status === 'completed' ? '#22c55e' : '#475569',
                                                                        cursor: run.status === 'completed' ? 'pointer' : 'default',
                                                                        padding: '0.25rem'
                                                                    }}
                                                                >
                                                                    <Lock size={16} />
                                                                </button>
                                                                <button
                                                                    onClick={() => handleDeleteRun(run.id)}
                                                                    title="Delete run"
                                                                    style={{ background: 'none', border: 'none', color: '#ef4444', cursor: 'pointer', padding: '0.25rem' }}
                                                                >
                                                                    <Trash2 size={16} />
                                                                </button>
                                                            </>
                                                        )}
                                                    </div>
                                                </td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        )}
                    </div>

                    {/* Download Section */}
                    <div className="glass-panel" style={{ opacity: status === 'cleansed' || runs.length > 0 ? 1 : 0.5, pointerEvents: status === 'cleansed' || runs.length > 0 ? 'auto' : 'none' }}>
                        <h3 style={{ marginTop: 0, marginBottom: '0.75rem' }}>Download Results</h3>
                        <p style={{ color: '#94a3b8', marginBottom: '1rem' }}>Download the full cleansing report including cleansed data, change logs, and summary metrics.</p>
                        <button className="btn" onClick={handleDownload}>
                            <Download size={18} style={{ marginRight: '0.5rem' }} /> Download Full Cleanse Report
                        </button>
                    </div>
                </>
            )}

            {/* Rule Group Details Modal */}
            {showRuleDetailsModal && selectedGroupForDetails && (
                <RuleGroupDetailsModal
                    groupId={selectedGroupForDetails}
                    onClose={() => setShowRuleDetailsModal(false)}
                    onSave={(disabled) => handleSaveRuleSelection(selectedGroupForDetails, disabled)}
                    initialDisabledRuleIds={disabledRuleIds[selectedGroupForDetails] || []}
                />
            )}
        </div>
    );
};

export default Cleanse;