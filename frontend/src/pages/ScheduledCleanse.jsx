import React, { useState, useEffect, useCallback } from 'react';
import { useClient } from '../context/ClientContext';
import api from '../api';
import { 
    Clock, 
    Play, 
    Pause, 
    Settings, 
    ChevronDown, 
    ChevronUp, 
    Check, 
    X, 
    ArrowUp, 
    ArrowDown, 
    Eye, 
    RefreshCw,
    AlertCircle,
    CheckCircle,
    Loader,
    History,
    Globe,
    Users
} from 'lucide-react';

const ScheduledCleanse = () => {
    const { selectedClientId } = useClient();
    
    // State
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [clients, setClients] = useState([]);
    const [scheduledCleanses, setScheduledCleanses] = useState([]);
    const [availableGroups, setAvailableGroups] = useState([]);
    const [activeTab, setActiveTab] = useState('job'); // 'job' or 'concierge'
    const [runs, setRuns] = useState([]);
    const [showHistory, setShowHistory] = useState(false);
    const [message, setMessage] = useState({ type: '', text: '' });
    
    // Current schedule being edited
    const [currentSchedule, setCurrentSchedule] = useState(null);
    const [selectedGroups, setSelectedGroups] = useState([]);
    const [disabledRuleIds, setDisabledRuleIds] = useState({});
    const [expandedGroups, setExpandedGroups] = useState({});

    useEffect(() => {
        fetchClients();
    }, []);

    useEffect(() => {
        if (selectedClientId) {
            fetchScheduledCleanses();
            fetchAvailableGroups();
        }
    }, [selectedClientId, activeTab]);

    const fetchClients = async () => {
        try {
            const response = await api.get('/clients/');
            setClients(response.data);
        } catch (error) {
            console.error("Failed to fetch clients", error);
        }
    };

    const fetchScheduledCleanses = async () => {
        setLoading(true);
        try {
            const response = await api.get(`/rules/scheduled_cleanses/for_client/`, {
                params: { 
                    client_id: selectedClientId,
                    dataset_type: activeTab
                }
            });
            setScheduledCleanses(response.data);
            
            // Load current schedule for the active tab
            const schedule = response.data.find(s => s.dataset_type === activeTab);
            if (schedule) {
                loadScheduleIntoState(schedule);
            } else {
                resetScheduleState();
            }
        } catch (error) {
            console.error("Failed to fetch scheduled cleanses", error);
            setMessage({ type: 'error', text: 'Failed to load scheduled cleanses' });
        } finally {
            setLoading(false);
        }
    };

    const fetchAvailableGroups = async () => {
        try {
            const response = await api.get(`/rules/rule_groups/`, {
                params: { client: selectedClientId }
            });
            // Fetch rules for each group
            const groupsWithRules = await Promise.all(
                response.data.map(async (group) => {
                    try {
                        const rulesResponse = await api.get(`/rules/rule_groups/${group.id}/with_rules/`);
                        return rulesResponse.data;
                    } catch {
                        return { ...group, rules: [] };
                    }
                })
            );
            setAvailableGroups(groupsWithRules);
        } catch (error) {
            console.error("Failed to fetch rule groups", error);
        }
    };

    const fetchRunHistory = async () => {
        try {
            const response = await api.get('/rules/scheduled_cleanse_runs/', {
                params: { client_id: selectedClientId }
            });
            setRuns(response.data);
        } catch (error) {
            console.error("Failed to fetch run history", error);
        }
    };

    const loadScheduleIntoState = (schedule) => {
        setCurrentSchedule(schedule);
        
        // Extract selected groups in order
        const groups = schedule.rule_group_configs
            .sort((a, b) => a.order - b.order)
            .map(config => config.rule_group);
        setSelectedGroups(groups);
        
        // Extract disabled rules per group
        const disabled = {};
        schedule.rule_group_configs.forEach(config => {
            const disabledIds = config.disabled_rules.map(dr => dr.rule);
            if (disabledIds.length > 0) {
                disabled[config.rule_group] = disabledIds;
            }
        });
        setDisabledRuleIds(disabled);
    };

    const resetScheduleState = () => {
        setCurrentSchedule(null);
        setSelectedGroups([]);
        setDisabledRuleIds({});
        setExpandedGroups({});
    };

    const handleSave = async () => {
        setSaving(true);
        setMessage({ type: '', text: '' });
        
        try {
            const ruleGroups = selectedGroups.map((groupId, idx) => ({
                rule_group_id: groupId,
                order: idx,
                is_enabled: true,
                disabled_rule_ids: disabledRuleIds[groupId] || []
            }));
            
            const payload = {
                client: parseInt(selectedClientId),
                name: `${activeTab === 'job' ? 'Jobs' : 'Concierge'} Auto-Cleanse`,
                dataset_type: activeTab,
                is_enabled: currentSchedule?.is_enabled ?? false,
                rule_groups: ruleGroups
            };
            
            if (currentSchedule) {
                await api.put(`/rules/scheduled_cleanses/${currentSchedule.id}/`, payload);
            } else {
                await api.post('/rules/scheduled_cleanses/', payload);
            }
            
            setMessage({ type: 'success', text: 'Schedule saved successfully!' });
            fetchScheduledCleanses();
        } catch (error) {
            console.error("Failed to save schedule", error);
            setMessage({ type: 'error', text: error.response?.data?.error || 'Failed to save schedule' });
        } finally {
            setSaving(false);
        }
    };

    const handleToggleEnabled = async () => {
        if (!currentSchedule) {
            setMessage({ type: 'error', text: 'Please save the schedule first' });
            return;
        }
        
        try {
            await api.post(`/rules/scheduled_cleanses/${currentSchedule.id}/toggle/`);
            fetchScheduledCleanses();
            setMessage({ 
                type: 'success', 
                text: `Schedule ${currentSchedule.is_enabled ? 'disabled' : 'enabled'} successfully!` 
            });
        } catch (error) {
            setMessage({ type: 'error', text: 'Failed to toggle schedule' });
        }
    };

    const toggleGroupSelection = (groupId) => {
        if (selectedGroups.includes(groupId)) {
            setSelectedGroups(selectedGroups.filter(id => id !== groupId));
            // Clean up disabled rules for this group
            const newDisabled = { ...disabledRuleIds };
            delete newDisabled[groupId];
            setDisabledRuleIds(newDisabled);
        } else {
            setSelectedGroups([...selectedGroups, groupId]);
        }
    };

    const toggleRuleEnabled = (groupId, ruleId) => {
        const currentDisabled = disabledRuleIds[groupId] || [];
        if (currentDisabled.includes(ruleId)) {
            setDisabledRuleIds({
                ...disabledRuleIds,
                [groupId]: currentDisabled.filter(id => id !== ruleId)
            });
        } else {
            setDisabledRuleIds({
                ...disabledRuleIds,
                [groupId]: [...currentDisabled, ruleId]
            });
        }
    };

    const moveGroup = (index, direction) => {
        const newGroups = [...selectedGroups];
        const targetIndex = direction === 'up' ? index - 1 : index + 1;
        
        if (targetIndex >= 0 && targetIndex < newGroups.length) {
            [newGroups[index], newGroups[targetIndex]] = [newGroups[targetIndex], newGroups[index]];
            setSelectedGroups(newGroups);
        }
    };

    const toggleGroupExpanded = (groupId) => {
        setExpandedGroups({
            ...expandedGroups,
            [groupId]: !expandedGroups[groupId]
        });
    };

    const getGroupById = (groupId) => {
        return availableGroups.find(g => g.id === groupId);
    };

    const formatDateTime = (dateStr) => {
        if (!dateStr) return '-';
        return new Date(dateStr).toLocaleString('en-US', {
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    };

    const getStatusIcon = (status) => {
        switch (status) {
            case 'completed':
                return <CheckCircle size={16} style={{ color: '#22c55e' }} />;
            case 'running':
                return <Loader size={16} style={{ color: '#3b82f6' }} className="spin" />;
            case 'failed':
                return <AlertCircle size={16} style={{ color: '#ef4444' }} />;
            default:
                return <Clock size={16} style={{ color: '#94a3b8' }} />;
        }
    };

    const getActiveRulesCount = (groupId) => {
        const group = getGroupById(groupId);
        if (!group) return 0;
        const totalRules = group.rules?.filter(r => r.is_active).length || 0;
        const disabledCount = (disabledRuleIds[groupId] || []).length;
        return totalRules - disabledCount;
    };

    if (!selectedClientId) {
        return (
            <div>
                <h1 style={{ fontSize: '2rem', marginBottom: '1.5rem' }}>
                    <Clock size={28} style={{ marginRight: '0.5rem', verticalAlign: 'middle' }} />
                    Scheduled Cleansing
                </h1>
                <div className="glass-panel" style={{ textAlign: 'center', padding: '3rem' }}>
                    <AlertCircle size={48} style={{ color: '#94a3b8', marginBottom: '1rem' }} />
                    <p style={{ color: '#94a3b8', marginBottom: 0 }}>
                        Please select a client from the Dashboard to configure scheduled cleansing.
                    </p>
                </div>
            </div>
        );
    }

    return (
        <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
                <h1 style={{ fontSize: '2rem', margin: 0 }}>
                    <Clock size={28} style={{ marginRight: '0.5rem', verticalAlign: 'middle' }} />
                    Scheduled Cleansing
                </h1>
                <button
                    className="btn btn-secondary"
                    onClick={() => {
                        setShowHistory(!showHistory);
                        if (!showHistory) fetchRunHistory();
                    }}
                >
                    <History size={16} style={{ marginRight: '0.5rem' }} />
                    {showHistory ? 'Hide' : 'Show'} History
                </button>
            </div>

            {/* Info Banner */}
            <div className="glass-panel" style={{ 
                marginBottom: '1.5rem', 
                background: 'rgba(59, 130, 246, 0.1)',
                borderColor: 'rgba(59, 130, 246, 0.3)'
            }}>
                <div style={{ display: 'flex', alignItems: 'flex-start', gap: '1rem' }}>
                    <AlertCircle size={20} style={{ color: '#60a5fa', flexShrink: 0, marginTop: '2px' }} />
                    <div>
                        <strong style={{ color: '#60a5fa' }}>What is Scheduled Cleansing?</strong>
                        <p style={{ margin: '0.5rem 0 0', color: '#94a3b8', fontSize: '0.875rem' }}>
                            Configure rule groups to automatically cleanse data when new jobs or concierge items are 
                            ingested - either through manual file uploads or Snowflake synchronization. This ensures 
                            your data is always cleansed according to your rules without manual intervention.
                        </p>
                    </div>
                </div>
            </div>

            {message.text && (
                <div className={`glass-panel ${message.type === 'error' ? 'error' : 'success'}`} style={{ 
                    marginBottom: '1rem',
                    background: message.type === 'error' ? 'rgba(239, 68, 68, 0.1)' : 'rgba(34, 197, 94, 0.1)',
                    borderColor: message.type === 'error' ? 'rgba(239, 68, 68, 0.3)' : 'rgba(34, 197, 94, 0.3)'
                }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        {message.type === 'error' ? 
                            <AlertCircle size={16} style={{ color: '#ef4444' }} /> : 
                            <CheckCircle size={16} style={{ color: '#22c55e' }} />
                        }
                        <span style={{ color: message.type === 'error' ? '#ef4444' : '#22c55e' }}>
                            {message.text}
                        </span>
                    </div>
                </div>
            )}

            {/* Dataset Type Tabs */}
            <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1.5rem' }}>
                <button
                    className={`btn ${activeTab === 'job' ? 'btn-primary' : 'btn-secondary'}`}
                    onClick={() => setActiveTab('job')}
                    style={{ flex: 1 }}
                >
                    Jobs (v1)
                </button>
                <button
                    className={`btn ${activeTab === 'concierge' ? 'btn-primary' : 'btn-secondary'}`}
                    onClick={() => setActiveTab('concierge')}
                    style={{ flex: 1 }}
                >
                    Concierge (v2)
                </button>
            </div>

            {/* Main Configuration Panel */}
            <div style={{ display: 'grid', gridTemplateColumns: showHistory ? '2fr 1fr' : '1fr', gap: '1.5rem' }}>
                <div className="glass-panel">
                    {/* Header with Status */}
                    <div style={{ 
                        display: 'flex', 
                        justifyContent: 'space-between', 
                        alignItems: 'center', 
                        marginBottom: '1.5rem',
                        paddingBottom: '1rem',
                        borderBottom: '1px solid var(--glass-border)'
                    }}>
                        <div>
                            <h3 style={{ margin: 0, marginBottom: '0.25rem' }}>
                                {activeTab === 'job' ? 'Jobs' : 'Concierge'} Schedule
                            </h3>
                            <span style={{ 
                                fontSize: '0.875rem', 
                                color: currentSchedule?.is_enabled ? '#22c55e' : '#94a3b8' 
                            }}>
                                {currentSchedule?.is_enabled ? '● Active' : '○ Inactive'}
                            </span>
                        </div>
                        <div style={{ display: 'flex', gap: '0.5rem' }}>
                            <button
                                className={`btn ${currentSchedule?.is_enabled ? 'btn-secondary' : 'btn-primary'}`}
                                onClick={handleToggleEnabled}
                                disabled={!currentSchedule}
                                title={currentSchedule ? 'Toggle schedule' : 'Save schedule first'}
                            >
                                {currentSchedule?.is_enabled ? (
                                    <><Pause size={16} style={{ marginRight: '0.5rem' }} /> Disable</>
                                ) : (
                                    <><Play size={16} style={{ marginRight: '0.5rem' }} /> Enable</>
                                )}
                            </button>
                            <button
                                className="btn btn-primary"
                                onClick={handleSave}
                                disabled={saving}
                            >
                                {saving ? (
                                    <><Loader size={16} className="spin" style={{ marginRight: '0.5rem' }} /> Saving...</>
                                ) : (
                                    <><Check size={16} style={{ marginRight: '0.5rem' }} /> Save</>
                                )}
                            </button>
                        </div>
                    </div>

                    {loading ? (
                        <div style={{ textAlign: 'center', padding: '2rem' }}>
                            <Loader size={32} className="spin" style={{ color: '#60a5fa' }} />
                            <p style={{ color: '#94a3b8', marginTop: '1rem' }}>Loading configuration...</p>
                        </div>
                    ) : (
                        <>
                            {/* Selected Rule Groups */}
                            <div style={{ marginBottom: '1.5rem' }}>
                                <h4 style={{ margin: '0 0 1rem', color: '#e2e8f0' }}>
                                    Selected Rule Groups ({selectedGroups.length})
                                </h4>
                                
                                {selectedGroups.length === 0 ? (
                                    <div style={{ 
                                        textAlign: 'center', 
                                        padding: '2rem', 
                                        border: '2px dashed var(--glass-border)',
                                        borderRadius: '0.5rem',
                                        color: '#94a3b8'
                                    }}>
                                        No rule groups selected. Add groups from the available list below.
                                    </div>
                                ) : (
                                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                                        {selectedGroups.map((groupId, index) => {
                                            const group = getGroupById(groupId);
                                            if (!group) return null;
                                            
                                            const activeRules = getActiveRulesCount(groupId);
                                            const totalRules = group.rules?.filter(r => r.is_active).length || 0;
                                            const isExpanded = expandedGroups[groupId];
                                            
                                            return (
                                                <div key={groupId} style={{ 
                                                    border: '1px solid var(--glass-border)',
                                                    borderRadius: '0.5rem',
                                                    overflow: 'hidden'
                                                }}>
                                                    {/* Group Header */}
                                                    <div style={{ 
                                                        display: 'flex', 
                                                        alignItems: 'center', 
                                                        padding: '0.75rem 1rem',
                                                        background: 'rgba(255, 255, 255, 0.02)'
                                                    }}>
                                                        <span style={{ 
                                                            background: 'rgba(59, 130, 246, 0.2)',
                                                            color: '#60a5fa',
                                                            padding: '0.25rem 0.5rem',
                                                            borderRadius: '0.25rem',
                                                            fontSize: '0.75rem',
                                                            fontWeight: 'bold',
                                                            marginRight: '0.75rem'
                                                        }}>
                                                            {index + 1}
                                                        </span>
                                                        <div style={{ flex: 1 }}>
                                                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                                                <span style={{ fontWeight: 500 }}>{group.name}</span>
                                                                {group.is_global && (
                                                                    <Globe size={14} style={{ color: '#60a5fa' }} title="Global rule group" />
                                                                )}
                                                            </div>
                                                            <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
                                                                {activeRules}/{totalRules} rules active
                                                            </span>
                                                        </div>
                                                        <div style={{ display: 'flex', gap: '0.25rem' }}>
                                                            <button
                                                                className="btn btn-icon"
                                                                onClick={() => moveGroup(index, 'up')}
                                                                disabled={index === 0}
                                                                title="Move up"
                                                                style={{ padding: '0.375rem' }}
                                                            >
                                                                <ArrowUp size={16} />
                                                            </button>
                                                            <button
                                                                className="btn btn-icon"
                                                                onClick={() => moveGroup(index, 'down')}
                                                                disabled={index === selectedGroups.length - 1}
                                                                title="Move down"
                                                                style={{ padding: '0.375rem' }}
                                                            >
                                                                <ArrowDown size={16} />
                                                            </button>
                                                            <button
                                                                className="btn btn-icon"
                                                                onClick={() => toggleGroupExpanded(groupId)}
                                                                title={isExpanded ? 'Collapse' : 'Expand rules'}
                                                                style={{ padding: '0.375rem' }}
                                                            >
                                                                {isExpanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
                                                            </button>
                                                            <button
                                                                className="btn btn-icon btn-danger"
                                                                onClick={() => toggleGroupSelection(groupId)}
                                                                title="Remove from schedule"
                                                                style={{ padding: '0.375rem' }}
                                                            >
                                                                <X size={16} />
                                                            </button>
                                                        </div>
                                                    </div>
                                                    
                                                    {/* Rules List (Expanded) */}
                                                    {isExpanded && group.rules && (
                                                        <div style={{ 
                                                            borderTop: '1px solid var(--glass-border)',
                                                            padding: '0.5rem 1rem',
                                                            background: 'rgba(0, 0, 0, 0.2)'
                                                        }}>
                                                            {group.rules.filter(r => r.is_active).map(rule => {
                                                                const isDisabled = (disabledRuleIds[groupId] || []).includes(rule.id);
                                                                return (
                                                                    <div 
                                                                        key={rule.id}
                                                                        style={{ 
                                                                            display: 'flex', 
                                                                            alignItems: 'center', 
                                                                            padding: '0.5rem 0',
                                                                            opacity: isDisabled ? 0.5 : 1
                                                                        }}
                                                                    >
                                                                        <button
                                                                            className={`btn btn-icon ${isDisabled ? '' : 'btn-success'}`}
                                                                            onClick={() => toggleRuleEnabled(groupId, rule.id)}
                                                                            style={{ 
                                                                                padding: '0.25rem',
                                                                                marginRight: '0.75rem',
                                                                                background: isDisabled ? 'rgba(239, 68, 68, 0.2)' : 'rgba(34, 197, 94, 0.2)',
                                                                                border: 'none'
                                                                            }}
                                                                            title={isDisabled ? 'Enable rule' : 'Disable rule'}
                                                                        >
                                                                            {isDisabled ? 
                                                                                <X size={14} style={{ color: '#ef4444' }} /> : 
                                                                                <Check size={14} style={{ color: '#22c55e' }} />
                                                                            }
                                                                        </button>
                                                                        <div style={{ flex: 1 }}>
                                                                            <span style={{ 
                                                                                fontSize: '0.875rem',
                                                                                textDecoration: isDisabled ? 'line-through' : 'none'
                                                                            }}>
                                                                                {rule.name}
                                                                            </span>
                                                                            <span style={{ 
                                                                                fontSize: '0.75rem', 
                                                                                color: '#94a3b8',
                                                                                marginLeft: '0.5rem'
                                                                            }}>
                                                                                ({rule.rule_type})
                                                                            </span>
                                                                        </div>
                                                                    </div>
                                                                );
                                                            })}
                                                        </div>
                                                    )}
                                                </div>
                                            );
                                        })}
                                    </div>
                                )}
                            </div>

                            {/* Available Rule Groups */}
                            <div>
                                <h4 style={{ margin: '0 0 1rem', color: '#e2e8f0' }}>
                                    Available Rule Groups
                                </h4>
                                <div style={{ 
                                    display: 'grid', 
                                    gridTemplateColumns: 'repeat(auto-fill, minmax(250px, 1fr))',
                                    gap: '0.75rem'
                                }}>
                                    {availableGroups.filter(g => g.is_active && !selectedGroups.includes(g.id)).map(group => (
                                        <div 
                                            key={group.id}
                                            className="glass-panel hoverable"
                                            style={{ 
                                                padding: '0.75rem 1rem',
                                                cursor: 'pointer',
                                                transition: 'all 0.2s'
                                            }}
                                            onClick={() => toggleGroupSelection(group.id)}
                                        >
                                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                                <span style={{ fontWeight: 500 }}>{group.name}</span>
                                                {group.is_global && (
                                                    <Globe size={14} style={{ color: '#60a5fa' }} title="Global rule group" />
                                                )}
                                            </div>
                                            <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '0.25rem' }}>
                                                {group.rules?.filter(r => r.is_active).length || 0} rules
                                            </div>
                                        </div>
                                    ))}
                                    {availableGroups.filter(g => g.is_active && !selectedGroups.includes(g.id)).length === 0 && (
                                        <div style={{ color: '#94a3b8', padding: '1rem', textAlign: 'center' }}>
                                            {availableGroups.length === 0 
                                                ? 'No rule groups available. Create rules in the Rules page first.'
                                                : 'All available groups have been added.'}
                                        </div>
                                    )}
                                </div>
                            </div>
                        </>
                    )}
                </div>

                {/* Run History Panel */}
                {showHistory && (
                    <div className="glass-panel">
                        <h3 style={{ margin: '0 0 1rem' }}>Recent Runs</h3>
                        {runs.length === 0 ? (
                            <div style={{ textAlign: 'center', padding: '2rem', color: '#94a3b8' }}>
                                No scheduled cleanse runs yet
                            </div>
                        ) : (
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', maxHeight: '500px', overflowY: 'auto' }}>
                                {runs.map(run => (
                                    <div 
                                        key={run.id}
                                        style={{ 
                                            padding: '0.75rem',
                                            border: '1px solid var(--glass-border)',
                                            borderRadius: '0.5rem',
                                            fontSize: '0.875rem'
                                        }}
                                    >
                                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.25rem' }}>
                                            {getStatusIcon(run.status)}
                                            <span style={{ fontWeight: 500 }}>{run.status}</span>
                                            <span style={{ color: '#94a3b8', fontSize: '0.75rem' }}>
                                                {run.trigger_type === 'manual_upload' ? 'Upload' : 'Snowflake'}
                                            </span>
                                        </div>
                                        <div style={{ color: '#94a3b8', fontSize: '0.75rem' }}>
                                            {formatDateTime(run.started_at)}
                                        </div>
                                        {run.items_processed > 0 && (
                                            <div style={{ color: '#94a3b8', fontSize: '0.75rem', marginTop: '0.25rem' }}>
                                                {run.items_processed} processed, {run.items_modified} modified
                                            </div>
                                        )}
                                    </div>
                                ))}
                            </div>
                        )}
                        <button 
                            className="btn btn-secondary"
                            onClick={fetchRunHistory}
                            style={{ width: '100%', marginTop: '1rem' }}
                        >
                            <RefreshCw size={16} style={{ marginRight: '0.5rem' }} />
                            Refresh
                        </button>
                    </div>
                )}
            </div>
        </div>
    );
};

export default ScheduledCleanse;
