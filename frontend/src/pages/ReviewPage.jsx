import React, { useState, useEffect, useCallback } from 'react';
import { review, clients, approvals } from '../api';
import { useAuth } from '../context/AuthContext';
import { useClient } from '../context/ClientContext';
import {
    RefreshCw, Check, X, Trash2, Edit3, Palette,
    Split, RotateCcw, ChevronDown, ChevronUp, Filter,
    CheckSquare, Square, AlertTriangle, CheckCircle, Info, Download, Lock, Unlock,
    LayoutGrid, List, PieChart, FileText, ArrowRight, Activity
} from 'lucide-react';

const ReviewPage = () => {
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

    // Alias for compatibility with existing code if needed, but we destrucured above
    const selectedClient = selectedClientId;

    // Tab state - 'summary' or 'detailed'
    const [activeTab, setActiveTab] = useState('summary');
    
    // Summary data
    const [summaryData, setSummaryData] = useState(null);
    const [loadingSummary, setLoadingSummary] = useState(false);

    // Runs selection
    const [availableRuns, setAvailableRuns] = useState([]);
    const [selectedRuns, setSelectedRuns] = useState([]);
    const [loadingRuns, setLoadingRuns] = useState(false);

    // Items
    const [items, setItems] = useState([]);
    const [loadingItems, setLoadingItems] = useState(false);
    const [filterOptions, setFilterOptions] = useState({ rule_types: [], rule_names: [] });

    // Filters (multi-select arrays)
    const [selectedRuleTypes, setSelectedRuleTypes] = useState([]);
    const [selectedRuleNames, setSelectedRuleNames] = useState([]);
    const [showRuleTypeDropdown, setShowRuleTypeDropdown] = useState(false);
    const [showRuleNameDropdown, setShowRuleNameDropdown] = useState(false);

    // Selection for bulk actions
    const [selectedItems, setSelectedItems] = useState(new Set());
    const [selectAll, setSelectAll] = useState(false);

    // UI State
    const [expandedItem, setExpandedItem] = useState(null);
    const [showBulkActionModal, setShowBulkActionModal] = useState(false);
    const [bulkAction, setBulkAction] = useState('');
    const [actionLoading, setActionLoading] = useState(false);

    // Rule detail modal
    const [showRuleModal, setShowRuleModal] = useState(false);
    const [selectedRule, setSelectedRule] = useState(null);
    const [loadingRule, setLoadingRule] = useState(false);

    // Fields for update/split
    const [availableFields, setAvailableFields] = useState([]);

    // Action config
    const [highlightColor, setHighlightColor] = useState('yellow');
    const [updateFields, setUpdateFields] = useState([{ field: '', value: '' }]);
    const [splitField, setSplitField] = useState('');
    const [splitDelimiter, setSplitDelimiter] = useState(',');
    const [actionReason, setActionReason] = useState('');
    const [applyMode, setApplyMode] = useState('stack');

    // Export
    const [exporting, setExporting] = useState(false);

    // Approval/Lock status
    const [periodLockStatus, setPeriodLockStatus] = useState(null);
    const [lockLoading, setLockLoading] = useState(false);

    // Initialize - Fetch clients only
    useEffect(() => {
        fetchClients();
    }, []);

    // Fetch runs when client/type/dates change
    useEffect(() => {
        if (selectedClient && startDate && endDate) {
            fetchRuns();
        }
    }, [selectedClient, type, startDate, endDate]);

    // Fetch summary data when runs are selected and on summary tab
    useEffect(() => {
        if (selectedClient && selectedRuns.length > 0) {
            fetchSummary();
        } else {
            setSummaryData(null);
        }
    }, [selectedClient, selectedRuns, startDate, endDate]);

    // Fetch items when runs selection changes and on detailed tab
    useEffect(() => {
        if (selectedClient && selectedRuns.length > 0 && activeTab === 'detailed') {
            fetchItems();
            fetchFields();
        } else if (activeTab === 'detailed') {
            setItems([]);
        }
    }, [selectedClient, selectedRuns, selectedRuleTypes, selectedRuleNames, activeTab]);

    const fetchClients = async () => {
        try {
            const response = await clients.list();
            setClientList(response.data);
            if (response.data.length > 0 && !selectedClientId) {
                updateClient(response.data[0].id);
            }
        } catch (error) {
            console.error("Error fetching clients", error);
        }
    };

    const fetchSummary = async () => {
        setLoadingSummary(true);
        try {
            const response = await review.getSummary({
                client_id: selectedClient,
                type,
                run_ids: selectedRuns.join(','),
                start_date: startDate,
                end_date: endDate
            });
            setSummaryData(response.data);
        } catch (error) {
            console.error("Error fetching summary", error);
        } finally {
            setLoadingSummary(false);
        }
    };

    // Navigate to detailed tab with filter applied
    const navigateToDetailed = (filterType, filterValue) => {
        if (filterType === 'rule_type' || filterType === 'action_type') {
            setSelectedRuleTypes([filterValue]);
            setSelectedRuleNames([]);
        } else if (filterType === 'rule_name') {
            setSelectedRuleNames([filterValue]);
            setSelectedRuleTypes([]);
        }
        setActiveTab('detailed');
    };

    const fetchRuns = async () => {
        setLoadingRuns(true);
        try {
            const response = await review.getRuns({
                client_id: selectedClient,
                type,
                start_date: startDate,
                end_date: endDate
            });
            setAvailableRuns(response.data);
            // Select all runs by default
            setSelectedRuns(response.data.map(r => r.id));
        } catch (error) {
            console.error("Error fetching runs", error);
        } finally {
            setLoadingRuns(false);
        }
    };

    const fetchItems = async () => {
        setLoadingItems(true);
        try {
            const response = await review.getItems({
                client_id: selectedClient,
                type,
                run_ids: selectedRuns.join(','),
                rule_types: selectedRuleTypes.join(','),
                rule_names: selectedRuleNames.join(','),
                start_date: startDate,
                end_date: endDate
            });
            setItems(response.data.items);
            setFilterOptions(response.data.filter_options);
            setSelectedItems(new Set());
            setSelectAll(false);
        } catch (error) {
            console.error("Error fetching items", error);
        } finally {
            setLoadingItems(false);
        }
    };

    const fetchFields = async () => {
        try {
            const response = await review.getFields({
                client_id: selectedClient,
                type
            });
            setAvailableFields(response.data.fields);
        } catch (error) {
            console.error("Error fetching fields", error);
        }
    };

    const toggleRunSelection = (runId) => {
        setSelectedRuns(prev => {
            if (prev.includes(runId)) {
                return prev.filter(id => id !== runId);
            } else {
                return [...prev, runId];
            }
        });
    };

    const toggleSelectAll = () => {
        if (selectAll) {
            setSelectedItems(new Set());
        } else {
            setSelectedItems(new Set(items.map(item => item.id)));
        }
        setSelectAll(!selectAll);
    };

    const toggleItemSelection = (itemId) => {
        setSelectedItems(prev => {
            const newSet = new Set(prev);
            if (newSet.has(itemId)) {
                newSet.delete(itemId);
            } else {
                newSet.add(itemId);
            }
            return newSet;
        });
    };

    const handleBulkAction = async () => {
        if (selectedItems.size === 0) {
            alert('Please select at least one item');
            return;
        }

        if (!actionReason.trim()) {
            alert('Please provide a reason for this action');
            return;
        }

        setActionLoading(true);
        try {
            let actionData = {
                item_ids: Array.from(selectedItems),
                item_type: type,
                action: bulkAction,
                reason: actionReason.trim(),
                apply_mode: applyMode
            };

            // Add action-specific config
            if (bulkAction === 'highlight') {
                actionData.highlight_color = highlightColor;
            } else if (bulkAction === 'update') {
                actionData.updates = updateFields.filter(f => f.field && f.value);
            } else if (bulkAction === 'split') {
                actionData.split_config = { field: splitField, delimiter: splitDelimiter };
            }

            const response = await review.bulkAction(actionData);

            if (response.data.failed > 0) {
                alert(`Action completed with ${response.data.failed} errors. ${response.data.success} items updated successfully.`);
            }

            setShowBulkActionModal(false);
            setActionReason('');
            setApplyMode('stack');
            fetchItems();
        } catch (error) {
            console.error("Bulk action failed", error);
            alert(error.response?.data?.error || 'Action failed');
        } finally {
            setActionLoading(false);
        }
    };

    const handleCommit = async () => {
        if (selectedItems.size === 0) {
            alert('Please select items');
            return;
        }

        // Check if all selected items are already committed
        const selectedItemObjects = items.filter(item => selectedItems.has(item.id));
        const allCommitted = selectedItemObjects.every(item => item.is_approved);
        const action = allCommitted ? 'uncommit' : 'commit';
        const actionText = allCommitted ? 'Uncommit' : 'Commit';

        if (!window.confirm(`${actionText} ${selectedItems.size} selected items?\n\nCommitted items are protected from being modified by replace mode cleanse runs.`)) return;

        try {
            await review.approve({
                item_ids: Array.from(selectedItems),
                item_type: type,
                approve: !allCommitted
            });
            alert(`Items ${action}ted successfully!`);
            fetchItems();
        } catch (error) {
            console.error(`${actionText} failed`, error);
            alert(`Failed to ${action} items`);
        }
    };

    const handleExport = async () => {
        if (items.length === 0) {
            alert('No items to export. Please select a client and runs first.');
            return;
        }

        setExporting(true);
        try {
            const response = await review.exportData({
                client_id: selectedClient,
                type: type,
                run_ids: selectedRuns.join(','),
                start_date: startDate,
                end_date: endDate
            });

            // Create download link
            const url = window.URL.createObjectURL(new Blob([response.data]));
            const link = document.createElement('a');
            link.href = url;

            // Get filename from content-disposition header or use default
            const contentDisposition = response.headers['content-disposition'];
            let filename = `review_export_${selectedClient}.zip`;
            if (contentDisposition) {
                const filenameMatch = contentDisposition.match(/filename="?(.+)"?/);
                if (filenameMatch) filename = filenameMatch[1];
            }

            link.setAttribute('download', filename);
            document.body.appendChild(link);
            link.click();
            link.remove();
            window.URL.revokeObjectURL(url);
        } catch (error) {
            console.error('Export failed', error);
            alert(error.response?.data?.error || 'Export failed');
        } finally {
            setExporting(false);
        }
    };

    // Check period lock status when client/type/dates change
    const checkPeriodLockStatus = useCallback(async () => {
        if (!selectedClient || !startDate || !endDate) {
            setPeriodLockStatus(null);
            return;
        }
        try {
            const response = await approvals.checkLocked({
                client_id: selectedClient,
                dataset_type: type,
                start_date: startDate,
                end_date: endDate
            });
            setPeriodLockStatus(response.data);
        } catch (error) {
            console.error('Failed to check lock status', error);
            setPeriodLockStatus(null);
        }
    }, [selectedClient, type, startDate, endDate]);

    useEffect(() => {
        checkPeriodLockStatus();
    }, [checkPeriodLockStatus]);

    // Handle lock/unlock period
    const handleLockPeriod = async () => {
        if (!user?.is_staff) {
            alert('Only administrators can lock/unlock periods.');
            return;
        }

        setLockLoading(true);
        try {
            if (periodLockStatus?.is_locked) {
                // Unlock
                await approvals.unlockPeriod({
                    client_id: selectedClient,
                    dataset_type: type,
                    start_date: startDate,
                    end_date: endDate
                });
                alert('Period unlocked successfully.');
            } else {
                // Lock (this also auto-commits all items in the period)
                await approvals.lockPeriod({
                    client_id: selectedClient,
                    dataset_type: type,
                    start_date: startDate,
                    end_date: endDate
                });
                alert('Period locked and all items committed successfully.');
            }
            // Refresh lock status and items
            await checkPeriodLockStatus();
            if (selectedRuns.length > 0) {
                fetchItems();
            }
        } catch (error) {
            console.error('Lock/unlock failed', error);
            alert(error.response?.data?.error || 'Failed to lock/unlock period');
        } finally {
            setLockLoading(false);
        }
    };

    const handleRuleClick = async (ruleId, ruleName, ruleDetails = null) => {
        if (!ruleId) {
            // Manual review actions don't have a rule_id
            setSelectedRule({
                name: ruleName || 'Manual Review',
                description: 'This was a manual action performed during review.',
                rule_type: 'MANUAL',
                action: { type: ruleDetails?.action_type || 'manual' },
                reason: ruleDetails?.reason || '',
                details: ruleDetails?.details || ''
            });
            setShowRuleModal(true);
            return;
        }

        setLoadingRule(true);
        setShowRuleModal(true);
        try {
            const response = await review.getRuleDetails(ruleId);
            setSelectedRule(response.data);
        } catch (error) {
            console.error("Failed to fetch rule details", error);
            setSelectedRule({
                name: ruleName,
                error: 'Failed to load rule details'
            });
        } finally {
            setLoadingRule(false);
        }
    };

    const openBulkActionModal = (action) => {
        // Check if any selected items are committed
        const selectedItemObjects = items.filter(item => selectedItems.has(item.id));
        const committedItems = selectedItemObjects.filter(item => item.is_approved);

        if (committedItems.length > 0) {
            alert(`Cannot apply manual rules to committed items.\n\n${committedItems.length} of ${selectedItemObjects.length} selected items are committed.\n\nPlease uncommit them first or deselect the committed items.`);
            return;
        }

        setBulkAction(action);
        setShowBulkActionModal(true);
        // Reset configs
        setHighlightColor('yellow');
        setUpdateFields([{ field: '', value: '' }]);
        setSplitField('');
        setSplitDelimiter(',');
    };

    const addUpdateField = () => {
        setUpdateFields([...updateFields, { field: '', value: '' }]);
    };

    const updateFieldChange = (index, key, value) => {
        const newFields = [...updateFields];
        newFields[index][key] = value;
        setUpdateFields(newFields);
    };

    const removeUpdateField = (index) => {
        setUpdateFields(updateFields.filter((_, i) => i !== index));
    };

    const getRuleTypeBadge = (ruleType) => {
        const colors = {
            delete: { bg: '#dc2626', text: 'white' },
            split: { bg: '#7c3aed', text: 'white' },
            update: { bg: '#2563eb', text: 'white' },
            highlight: { bg: '#f59e0b', text: 'black' },
            none: { bg: '#6b7280', text: 'white' }
        };
        const color = colors[ruleType] || colors.none;
        return (
            <span style={{
                padding: '0.25rem 0.5rem',
                borderRadius: '0.25rem',
                fontSize: '0.75rem',
                fontWeight: 'bold',
                backgroundColor: color.bg,
                color: color.text,
                textTransform: 'uppercase'
            }}>
                {ruleType}
            </span>
        );
    };

    const renderRunSelector = () => (
        <div className="glass-panel" style={{ marginBottom: '1rem' }}>
            <h3 style={{ marginTop: 0, marginBottom: '1rem' }}>Select Cleanse Runs</h3>
            {loadingRuns ? (
                <p>Loading runs...</p>
            ) : availableRuns.length === 0 ? (
                <p style={{ color: '#94a3b8' }}>No completed runs found for this period.</p>
            ) : (
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
                    {availableRuns.map(run => (
                        <label
                            key={run.id}
                            style={{
                                display: 'flex',
                                alignItems: 'center',
                                gap: '0.5rem',
                                padding: '0.5rem 1rem',
                                borderRadius: '0.25rem',
                                background: selectedRuns.includes(run.id) ? '#1e40af' : '#1e293b',
                                border: `1px solid ${selectedRuns.includes(run.id) ? '#3b82f6' : '#334155'}`,
                                cursor: 'pointer'
                            }}
                        >
                            <input
                                type="checkbox"
                                checked={selectedRuns.includes(run.id)}
                                onChange={() => toggleRunSelection(run.id)}
                            />
                            <div>
                                <div style={{ fontWeight: 'bold' }}>{run.period}</div>
                                <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
                                    {run.mode} | {run.stats?.processed || 0} processed
                                    {run.is_committed && <span style={{ color: '#10b981' }}> ✓ Committed</span>}
                                </div>
                            </div>
                        </label>
                    ))}
                </div>
            )}
        </div>
    );

    // Helper functions for multi-select filters
    const toggleRuleType = (ruleType) => {
        setSelectedRuleTypes(prev =>
            prev.includes(ruleType)
                ? prev.filter(rt => rt !== ruleType)
                : [...prev, ruleType]
        );
    };

    const toggleRuleName = (ruleName) => {
        setSelectedRuleNames(prev =>
            prev.includes(ruleName)
                ? prev.filter(rn => rn !== ruleName)
                : [...prev, ruleName]
        );
    };

    const renderFilters = () => (
        <div style={{ display: 'flex', gap: '1rem', marginBottom: '1rem', alignItems: 'center', flexWrap: 'wrap' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <Filter size={16} />
                <span>Filters:</span>
            </div>

            {/* Multi-select Rule Types Dropdown */}
            <div style={{ position: 'relative' }}>
                <button
                    onClick={() => {
                        setShowRuleTypeDropdown(!showRuleTypeDropdown);
                        setShowRuleNameDropdown(false);
                    }}
                    style={{
                        padding: '0.5rem 1rem',
                        borderRadius: '0.25rem',
                        background: '#1e293b',
                        color: 'white',
                        border: '1px solid #334155',
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.5rem',
                        minWidth: '150px',
                        justifyContent: 'space-between'
                    }}
                >
                    <span>
                        {selectedRuleTypes.length === 0
                            ? 'All Rule Types'
                            : `${selectedRuleTypes.length} selected`}
                    </span>
                    <ChevronDown size={14} />
                </button>
                {showRuleTypeDropdown && (
                    <div style={{
                        position: 'absolute',
                        top: '100%',
                        left: 0,
                        background: '#1e293b',
                        border: '1px solid #334155',
                        borderRadius: '0.25rem',
                        marginTop: '0.25rem',
                        zIndex: 100,
                        minWidth: '180px',
                        maxHeight: '200px',
                        overflowY: 'auto'
                    }}>
                        <div
                            onClick={() => setSelectedRuleTypes([])}
                            style={{
                                padding: '0.5rem',
                                cursor: 'pointer',
                                borderBottom: '1px solid #334155',
                                color: selectedRuleTypes.length === 0 ? '#3b82f6' : '#94a3b8',
                                fontSize: '0.875rem'
                            }}
                        >
                            Clear Selection
                        </div>
                        {filterOptions.rule_types.map(rt => (
                            <label
                                key={rt}
                                style={{
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '0.5rem',
                                    padding: '0.5rem',
                                    cursor: 'pointer',
                                    background: selectedRuleTypes.includes(rt) ? '#334155' : 'transparent'
                                }}
                            >
                                <input
                                    type="checkbox"
                                    checked={selectedRuleTypes.includes(rt)}
                                    onChange={() => toggleRuleType(rt)}
                                />
                                <span style={{ textTransform: 'uppercase' }}>{rt}</span>
                            </label>
                        ))}
                    </div>
                )}
            </div>

            {/* Multi-select Rule Names Dropdown */}
            <div style={{ position: 'relative' }}>
                <button
                    onClick={() => {
                        setShowRuleNameDropdown(!showRuleNameDropdown);
                        setShowRuleTypeDropdown(false);
                    }}
                    style={{
                        padding: '0.5rem 1rem',
                        borderRadius: '0.25rem',
                        background: '#1e293b',
                        color: 'white',
                        border: '1px solid #334155',
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.5rem',
                        minWidth: '150px',
                        justifyContent: 'space-between'
                    }}
                >
                    <span>
                        {selectedRuleNames.length === 0
                            ? 'All Rule Names'
                            : `${selectedRuleNames.length} selected`}
                    </span>
                    <ChevronDown size={14} />
                </button>
                {showRuleNameDropdown && (
                    <div style={{
                        position: 'absolute',
                        top: '100%',
                        left: 0,
                        background: '#1e293b',
                        border: '1px solid #334155',
                        borderRadius: '0.25rem',
                        marginTop: '0.25rem',
                        zIndex: 100,
                        minWidth: '200px',
                        maxHeight: '200px',
                        overflowY: 'auto'
                    }}>
                        <div
                            onClick={() => setSelectedRuleNames([])}
                            style={{
                                padding: '0.5rem',
                                cursor: 'pointer',
                                borderBottom: '1px solid #334155',
                                color: selectedRuleNames.length === 0 ? '#3b82f6' : '#94a3b8',
                                fontSize: '0.875rem'
                            }}
                        >
                            Clear Selection
                        </div>
                        {filterOptions.rule_names.map(rn => (
                            <label
                                key={rn}
                                style={{
                                    display: 'flex',
                                    alignItems: 'center',
                                    gap: '0.5rem',
                                    padding: '0.5rem',
                                    cursor: 'pointer',
                                    background: selectedRuleNames.includes(rn) ? '#334155' : 'transparent'
                                }}
                            >
                                <input
                                    type="checkbox"
                                    checked={selectedRuleNames.includes(rn)}
                                    onChange={() => toggleRuleName(rn)}
                                />
                                <span>{rn}</span>
                            </label>
                        ))}
                    </div>
                )}
            </div>

            <button
                onClick={fetchItems}
                style={{ padding: '0.5rem', borderRadius: '0.25rem', background: '#3b82f6', color: 'white', border: 'none', cursor: 'pointer' }}
            >
                <RefreshCw size={16} />
            </button>

            <span style={{ marginLeft: 'auto', color: '#94a3b8' }}>
                {items.length} items | {selectedItems.size} selected
                {selectedItems.size > 0 && items.filter(item => selectedItems.has(item.id)).some(item => item.is_approved) && (
                    <span style={{ color: '#f59e0b', marginLeft: '0.5rem' }}>
                        ⚠ Some selected items are committed
                    </span>
                )}
            </span>
        </div>
    );

    const renderBulkActions = () => {
        // Check if any selected items are committed
        const selectedItemObjects = items.filter(item => selectedItems.has(item.id));
        const hasCommittedItems = selectedItemObjects.some(item => item.is_approved);
        const allCommitted = selectedItemObjects.length > 0 && selectedItemObjects.every(item => item.is_approved);

        return (
            <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1rem', flexWrap: 'wrap' }}>
                <button
                    onClick={() => openBulkActionModal('remove_rule')}
                    disabled={selectedItems.size === 0 || hasCommittedItems}
                    title={hasCommittedItems ? "Cannot apply rules to committed items" : "Remove applied rules"}
                    style={{
                        padding: '0.5rem 1rem',
                        borderRadius: '0.25rem',
                        background: (selectedItems.size > 0 && !hasCommittedItems) ? '#64748b' : '#334155',
                        color: 'white',
                        border: 'none',
                        cursor: (selectedItems.size > 0 && !hasCommittedItems) ? 'pointer' : 'not-allowed',
                        opacity: hasCommittedItems ? 0.5 : 1,
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.5rem'
                    }}
                >
                    <RotateCcw size={16} /> Remove Rule
                </button>

                <button
                    onClick={() => openBulkActionModal('delete')}
                    disabled={selectedItems.size === 0 || hasCommittedItems}
                    title={hasCommittedItems ? "Cannot apply rules to committed items" : "Mark items as deleted"}
                    style={{
                        padding: '0.5rem 1rem',
                        borderRadius: '0.25rem',
                        background: (selectedItems.size > 0 && !hasCommittedItems) ? '#dc2626' : '#334155',
                        color: 'white',
                        border: 'none',
                        cursor: (selectedItems.size > 0 && !hasCommittedItems) ? 'pointer' : 'not-allowed',
                        opacity: hasCommittedItems ? 0.5 : 1,
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.5rem'
                    }}
                >
                    <Trash2 size={16} /> Delete
                </button>

                <button
                    onClick={() => openBulkActionModal('highlight')}
                    disabled={selectedItems.size === 0 || hasCommittedItems}
                    title={hasCommittedItems ? "Cannot apply rules to committed items" : "Highlight items"}
                    style={{
                        padding: '0.5rem 1rem',
                        borderRadius: '0.25rem',
                        background: (selectedItems.size > 0 && !hasCommittedItems) ? '#f59e0b' : '#334155',
                        color: (selectedItems.size > 0 && !hasCommittedItems) ? 'black' : 'white',
                        border: 'none',
                        cursor: (selectedItems.size > 0 && !hasCommittedItems) ? 'pointer' : 'not-allowed',
                        opacity: hasCommittedItems ? 0.5 : 1,
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.5rem'
                    }}
                >
                    <Palette size={16} /> Highlight
                </button>

                <button
                    onClick={() => openBulkActionModal('update')}
                    disabled={selectedItems.size === 0 || hasCommittedItems}
                    title={hasCommittedItems ? "Cannot apply rules to committed items" : "Update field values"}
                    style={{
                        padding: '0.5rem 1rem',
                        borderRadius: '0.25rem',
                        background: (selectedItems.size > 0 && !hasCommittedItems) ? '#2563eb' : '#334155',
                        color: 'white',
                        border: 'none',
                        cursor: (selectedItems.size > 0 && !hasCommittedItems) ? 'pointer' : 'not-allowed',
                        opacity: hasCommittedItems ? 0.5 : 1,
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.5rem'
                    }}
                >
                    <Edit3 size={16} /> Update
                </button>

                <button
                    onClick={() => openBulkActionModal('split')}
                    disabled={selectedItems.size === 0 || hasCommittedItems}
                    title={hasCommittedItems ? "Cannot apply rules to committed items" : "Split items"}
                    style={{
                        padding: '0.5rem 1rem',
                        borderRadius: '0.25rem',
                        background: (selectedItems.size > 0 && !hasCommittedItems) ? '#7c3aed' : '#334155',
                        color: 'white',
                        border: 'none',
                        cursor: (selectedItems.size > 0 && !hasCommittedItems) ? 'pointer' : 'not-allowed',
                        opacity: hasCommittedItems ? 0.5 : 1,
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.5rem'
                    }}
                >
                    <Split size={16} /> Split
                </button>

                <button
                    onClick={() => openBulkActionModal('restore')}
                    disabled={selectedItems.size === 0 || hasCommittedItems}
                    title={hasCommittedItems ? "Cannot apply rules to committed items" : "Restore to original data"}
                    style={{
                        padding: '0.5rem 1rem',
                        borderRadius: '0.25rem',
                        background: (selectedItems.size > 0 && !hasCommittedItems) ? '#10b981' : '#334155',
                        color: 'white',
                        border: 'none',
                        cursor: (selectedItems.size > 0 && !hasCommittedItems) ? 'pointer' : 'not-allowed',
                        opacity: hasCommittedItems ? 0.5 : 1,
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.5rem'
                    }}
                >
                    <RotateCcw size={16} /> Restore Original
                </button>

                <button
                    onClick={handleCommit}
                    disabled={selectedItems.size === 0}
                    title={allCommitted ? "Uncommit selected items" : "Commit selected items"}
                    style={{
                        padding: '0.5rem 1rem',
                        borderRadius: '0.25rem',
                        background: selectedItems.size > 0
                            ? (allCommitted ? '#f59e0b' : '#059669')
                            : '#334155',
                        color: 'white',
                        border: 'none',
                        cursor: selectedItems.size > 0 ? 'pointer' : 'not-allowed',
                        marginLeft: 'auto',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.5rem'
                    }}
                >
                    {selectedItems.size > 0 && items.filter(item => selectedItems.has(item.id)).every(item => item.is_approved)
                        ? <><X size={16} /> Uncommit Selected</>
                        : <><Check size={16} /> Commit Selected</>
                    }
                </button>

                <button
                    onClick={handleExport}
                    disabled={items.length === 0 || exporting}
                    style={{
                        padding: '0.5rem 1rem',
                        borderRadius: '0.25rem',
                        background: items.length > 0 && !exporting ? '#3b82f6' : '#334155',
                        color: 'white',
                        border: 'none',
                        cursor: items.length > 0 && !exporting ? 'pointer' : 'not-allowed',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.5rem'
                    }}
                    title="Export clean data, original data, and change log as a zip file"
                >
                    <Download size={16} />
                    {exporting ? 'Exporting...' : 'Export Data'}
                </button>

                {/* Lock/Unlock Period button - Admin only */}
                {user?.is_staff && (
                    <button
                        onClick={handleLockPeriod}
                        disabled={lockLoading || !selectedClient || !startDate || !endDate}
                        style={{
                            padding: '0.5rem 1rem',
                            borderRadius: '0.25rem',
                            background: periodLockStatus?.is_locked ? '#f59e0b' : '#059669',
                            color: 'white',
                            border: 'none',
                            cursor: lockLoading ? 'not-allowed' : 'pointer',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '0.5rem'
                        }}
                        title={periodLockStatus?.is_locked
                            ? `Unlock period (currently ${periodLockStatus.status})`
                            : 'Lock period and commit all items'
                        }
                    >
                        {periodLockStatus?.is_locked ? <Unlock size={16} /> : <Lock size={16} />}
                        {lockLoading
                            ? 'Processing...'
                            : (periodLockStatus?.is_locked ? 'Unlock Period' : 'Lock Period')
                        }
                    </button>
                )}
            </div>
        );
    };

    const renderItemsTable = () => {
        if (loadingItems) return <p>Loading items...</p>;
        if (items.length === 0) return <p style={{ color: '#94a3b8' }}>No items found. Select runs and adjust filters.</p>;

        // Helper to render data as a scrollable table
        const renderDataTable = (data) => {
            if (!data || typeof data !== 'object') return <span style={{ color: '#64748b' }}>No data</span>;

            // Handle split rows case
            if (data._split_rows) {
                return (
                    <div>
                        <div style={{ color: '#7c3aed', fontSize: '0.75rem', marginBottom: '0.25rem' }}>
                            Split into {data._split_rows.length} rows
                        </div>
                        {data._split_rows.map((row, idx) => (
                            <div key={idx} style={{ marginBottom: '0.5rem', paddingLeft: '0.5rem', borderLeft: '2px solid #7c3aed' }}>
                                <div style={{ fontSize: '0.7rem', color: '#94a3b8', marginBottom: '0.25rem' }}>Row {idx + 1}</div>
                                {renderDataTable(row)}
                            </div>
                        ))}
                    </div>
                );
            }

            // Filter out internal fields
            const entries = Object.entries(data).filter(([key]) =>
                !key.startsWith('_') && key !== '_highlights' && key !== '_split_rows' && key !== '_split_index'
            );

            if (entries.length === 0) return <span style={{ color: '#64748b' }}>No data</span>;

            return (
                <div style={{
                    maxHeight: '200px',
                    overflowY: 'auto',
                    overflowX: 'auto',
                    fontSize: '0.75rem'
                }}>
                    <table style={{
                        width: '100%',
                        borderCollapse: 'collapse',
                        background: '#0f172a',
                        borderRadius: '0.25rem'
                    }}>
                        <tbody>
                            {entries.map(([key, value], idx) => (
                                <tr key={key} style={{
                                    borderBottom: idx < entries.length - 1 ? '1px solid #1e293b' : 'none'
                                }}>
                                    <td style={{
                                        padding: '0.375rem 0.5rem',
                                        color: '#94a3b8',
                                        fontWeight: '500',
                                        whiteSpace: 'nowrap',
                                        width: '1%',
                                        verticalAlign: 'top',
                                        borderRight: '1px solid #1e293b'
                                    }}>
                                        {key}
                                    </td>
                                    <td style={{
                                        padding: '0.375rem 0.5rem',
                                        color: '#e2e8f0',
                                        wordBreak: 'break-word',
                                        maxWidth: '300px'
                                    }}>
                                        {value === null || value === undefined ? (
                                            <span style={{ color: '#64748b', fontStyle: 'italic' }}>null</span>
                                        ) : typeof value === 'object' ? (
                                            JSON.stringify(value)
                                        ) : (
                                            String(value)
                                        )}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            );
        };

        return (
            <div style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                    <thead>
                        <tr style={{ borderBottom: '1px solid #334155', textAlign: 'left' }}>
                            <th style={{ padding: '0.75rem', width: '40px' }}>
                                <input
                                    type="checkbox"
                                    checked={selectAll}
                                    onChange={toggleSelectAll}
                                />
                            </th>
                            <th style={{ padding: '0.75rem' }}>ID</th>
                            <th style={{ padding: '0.75rem' }}>Rule Types</th>
                            <th style={{ padding: '0.75rem' }}>Applied Rules</th>
                            <th style={{ padding: '0.75rem', minWidth: '350px' }}>Data</th>
                        </tr>
                    </thead>
                    <tbody>
                        {items.map(item => (
                            <tr
                                key={item.id}
                                style={{
                                    borderBottom: '1px solid #1e293b',
                                    background: item.is_approved
                                        ? 'rgba(16, 185, 129, 0.1)'
                                        : selectedItems.has(item.id)
                                            ? 'rgba(59, 130, 246, 0.1)'
                                            : 'transparent'
                                }}
                            >
                                <td style={{ padding: '0.75rem' }}>
                                    <div title={item.is_approved ? "This item is committed - uncommit to apply manual rules" : ""}>
                                        <input
                                            type="checkbox"
                                            checked={selectedItems.has(item.id)}
                                            onChange={() => toggleItemSelection(item.id)}
                                        />
                                    </div>
                                </td>
                                <td style={{ padding: '0.75rem', fontFamily: 'monospace' }}>
                                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                        {item.item_id}
                                        {item.is_approved && (
                                            <span style={{ color: '#10b981' }} title="Committed - manual rules cannot be applied">
                                                <CheckCircle size={14} />
                                            </span>
                                        )}
                                        {item.is_deleted && (
                                            <span style={{ color: '#dc2626' }} title="Marked for deletion">
                                                <AlertTriangle size={14} />
                                            </span>
                                        )}
                                    </div>
                                </td>
                                <td style={{ padding: '0.75rem' }}>
                                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.25rem' }}>
                                        {(item.rule_types || [item.rule_type]).map((rt, idx) => (
                                            <span key={idx}>{getRuleTypeBadge(rt)}</span>
                                        ))}
                                    </div>
                                </td>
                                <td style={{ padding: '0.75rem' }}>
                                    {item.applied_rules && item.applied_rules.length > 0 ? (
                                        <div style={{ fontSize: '0.85rem' }}>
                                            {item.applied_rules.map((rule, idx) => {
                                                const isManualAction = !rule.rule_id && !rule.run_id;
                                                return (
                                                    <div
                                                        key={idx}
                                                        style={{
                                                            marginBottom: idx < item.applied_rules.length - 1 ? '0.25rem' : 0,
                                                            padding: '0.25rem 0.5rem',
                                                            borderBottom: idx < item.applied_rules.length - 1 ? '1px solid #334155' : 'none',
                                                            cursor: 'pointer',
                                                            borderRadius: '0.25rem',
                                                            transition: 'background 0.15s',
                                                            background: isManualAction ? 'rgba(245, 158, 11, 0.1)' : 'transparent'
                                                        }}
                                                        onClick={() => handleRuleClick(rule.rule_id, rule.rule_name, rule)}
                                                        onMouseEnter={(e) => e.currentTarget.style.background = isManualAction ? 'rgba(245, 158, 11, 0.2)' : '#1e293b'}
                                                        onMouseLeave={(e) => e.currentTarget.style.background = isManualAction ? 'rgba(245, 158, 11, 0.1)' : 'transparent'}
                                                    >
                                                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                                            {isManualAction && (
                                                                <span style={{
                                                                    fontSize: '0.65rem',
                                                                    background: '#f59e0b',
                                                                    color: '#000',
                                                                    padding: '0.1rem 0.3rem',
                                                                    borderRadius: '0.25rem',
                                                                    fontWeight: 'bold'
                                                                }}>
                                                                    MANUAL
                                                                </span>
                                                            )}
                                                            <span style={{ fontWeight: 'bold', color: isManualAction ? '#f59e0b' : '#60a5fa' }}>
                                                                {rule.rule_name}
                                                            </span>
                                                            <span style={{ color: '#94a3b8', fontSize: '0.75rem' }}>
                                                                ({rule.action_type})
                                                            </span>
                                                            <Info size={12} style={{ color: '#64748b' }} />
                                                        </div>
                                                        {rule.details && (
                                                            <div style={{ color: '#64748b', fontSize: '0.75rem', marginTop: '0.125rem' }}>
                                                                {rule.details}
                                                            </div>
                                                        )}
                                                        {isManualAction && rule.reason && (
                                                            <div style={{
                                                                color: '#fbbf24',
                                                                fontSize: '0.75rem',
                                                                marginTop: '0.25rem',
                                                                fontStyle: 'italic',
                                                                borderLeft: '2px solid #f59e0b',
                                                                paddingLeft: '0.5rem'
                                                            }}>
                                                                Reason: {rule.reason}
                                                            </div>
                                                        )}
                                                    </div>
                                                );
                                            })}
                                        </div>
                                    ) : (
                                        <span style={{ color: '#64748b' }}>{item.rule_name || 'None'}</span>
                                    )}
                                </td>
                                <td style={{ padding: '0.75rem' }}>
                                    {renderDataTable(item.cleansed_data || item.raw_data)}
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        );
    };

    const renderRuleModal = () => {
        if (!showRuleModal) return null;

        const renderCondition = (condition, depth = 0) => {
            const indent = depth * 1.5;

            // Handle group conditions (AND/OR)
            if (condition.operator && condition.conditions) {
                return (
                    <div key={Math.random()} style={{ marginLeft: `${indent}rem`, marginBottom: '0.5rem' }}>
                        <div style={{
                            display: 'inline-block',
                            padding: '0.25rem 0.75rem',
                            background: condition.operator === 'AND' ? '#1e40af' : '#7c3aed',
                            color: 'white',
                            borderRadius: '0.25rem',
                            fontWeight: 'bold',
                            fontSize: '0.75rem',
                            marginBottom: '0.5rem'
                        }}>
                            {condition.operator}
                        </div>
                        <div style={{
                            borderLeft: '2px solid #334155',
                            paddingLeft: '1rem',
                            marginTop: '0.5rem'
                        }}>
                            {condition.conditions.map((cond, idx) => (
                                <div key={idx}>
                                    {renderCondition(cond, depth + 1)}
                                </div>
                            ))}
                        </div>
                    </div>
                );
            }

            // Handle leaf conditions (field comparisons)
            if (condition.field) {
                const operatorLabels = {
                    'equals': '=',
                    'not_equals': '≠',
                    'contains': 'contains',
                    'does_not_contain': 'does not contain',
                    'begins_with': 'starts with',
                    'ends_with': 'ends with',
                    'is_blank': 'is blank',
                    'is_not_blank': 'is not blank',
                    'regex': 'matches regex'
                };

                return (
                    <div key={Math.random()} style={{
                        marginLeft: `${indent}rem`,
                        padding: '0.5rem 0.75rem',
                        background: '#0f172a',
                        borderRadius: '0.25rem',
                        marginBottom: '0.5rem',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.5rem',
                        flexWrap: 'wrap',
                        fontSize: '0.85rem'
                    }}>
                        <span style={{
                            color: '#60a5fa',
                            fontWeight: '600',
                            fontFamily: 'monospace'
                        }}>
                            {condition.field}
                        </span>
                        <span style={{
                            color: '#94a3b8',
                            fontSize: '0.75rem',
                            padding: '0.125rem 0.5rem',
                            background: '#1e293b',
                            borderRadius: '0.25rem'
                        }}>
                            {operatorLabels[condition.operator] || condition.operator}
                        </span>
                        {condition.value && (
                            <span style={{
                                color: '#34d399',
                                fontWeight: '500',
                                fontFamily: 'monospace'
                            }}>
                                "{condition.value}"
                            </span>
                        )}
                    </div>
                );
            }

            return null;
        };

        const formatConditions = (conditions) => {
            if (!conditions) return <span style={{ color: '#64748b', fontStyle: 'italic' }}>No conditions defined</span>;
            if (typeof conditions === 'string') return <span>{conditions}</span>;

            try {
                return (
                    <div style={{ padding: '0.5rem' }}>
                        {renderCondition(conditions)}
                    </div>
                );
            } catch {
                return <span style={{ color: '#dc2626' }}>Unable to display conditions</span>;
            }
        };

        const formatAction = (action) => {
            if (!action) return 'No action defined';
            if (typeof action === 'string') return action;

            const actionType = action.type || 'unknown';
            let details = [`Type: ${actionType}`];

            if (action.color) details.push(`Color: ${action.color}`);
            if (action.updates) {
                action.updates.forEach(u => {
                    details.push(`Update ${u.field} → ${u.value}`);
                });
            }
            if (action.field) details.push(`Field: ${action.field}`);
            if (action.delimiter) details.push(`Delimiter: ${action.delimiter}`);

            return details.join('\n');
        };

        return (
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
                    background: '#1e293b',
                    borderRadius: '0.5rem',
                    padding: '1.5rem',
                    width: '700px',
                    maxWidth: '90vw',
                    maxHeight: '80vh',
                    overflow: 'auto'
                }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
                        <h3 style={{ margin: 0 }}>Rule Details</h3>
                        <button
                            onClick={() => { setShowRuleModal(false); setSelectedRule(null); }}
                            style={{
                                background: 'transparent',
                                border: 'none',
                                color: '#94a3b8',
                                cursor: 'pointer',
                                padding: '0.25rem'
                            }}
                        >
                            <X size={20} />
                        </button>
                    </div>

                    {loadingRule ? (
                        <p>Loading rule details...</p>
                    ) : selectedRule?.error ? (
                        <p style={{ color: '#dc2626' }}>{selectedRule.error}</p>
                    ) : selectedRule ? (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                            {/* Rule Name & Type */}
                            <div style={{
                                display: 'flex',
                                alignItems: 'center',
                                gap: '1rem',
                                padding: '1rem',
                                background: '#0f172a',
                                borderRadius: '0.5rem'
                            }}>
                                <div style={{ flex: 1 }}>
                                    <div style={{ fontSize: '1.25rem', fontWeight: 'bold' }}>{selectedRule.name}</div>
                                    {selectedRule.description && (
                                        <div style={{ color: '#94a3b8', marginTop: '0.25rem' }}>{selectedRule.description}</div>
                                    )}
                                </div>
                                <div style={{
                                    padding: '0.25rem 0.75rem',
                                    borderRadius: '0.25rem',
                                    background: selectedRule.rule_type === 'MANUAL' ? '#f59e0b' :
                                        selectedRule.rule_type === 'AI' ? '#7c3aed' : '#2563eb',
                                    color: selectedRule.rule_type === 'MANUAL' ? '#000' : 'white',
                                    fontWeight: 'bold',
                                    fontSize: '0.75rem'
                                }}>
                                    {selectedRule.rule_type}
                                </div>
                            </div>

                            {/* Manual Action Reason */}
                            {selectedRule.rule_type === 'MANUAL' && selectedRule.reason && (
                                <div style={{
                                    padding: '1rem',
                                    background: 'rgba(245, 158, 11, 0.15)',
                                    borderRadius: '0.5rem',
                                    border: '1px solid rgba(245, 158, 11, 0.3)'
                                }}>
                                    <div style={{ fontWeight: 'bold', marginBottom: '0.5rem', color: '#fbbf24' }}>
                                        Reason for Manual Action
                                    </div>
                                    <div style={{ color: '#fef3c7', fontStyle: 'italic' }}>
                                        "{selectedRule.reason}"
                                    </div>
                                    {selectedRule.details && (
                                        <div style={{ color: '#94a3b8', marginTop: '0.5rem', fontSize: '0.85rem' }}>
                                            Details: {selectedRule.details}
                                        </div>
                                    )}
                                </div>
                            )}

                            {/* Conditions (for Standard rules) */}
                            {selectedRule.rule_type === 'STANDARD' && selectedRule.conditions && (
                                <div>
                                    <div style={{ fontWeight: 'bold', marginBottom: '0.5rem', color: '#94a3b8' }}>Conditions</div>
                                    <div style={{
                                        background: '#0f172a',
                                        padding: '1rem',
                                        borderRadius: '0.5rem',
                                        border: '1px solid #1e293b'
                                    }}>
                                        {formatConditions(selectedRule.conditions)}
                                    </div>
                                </div>
                            )}

                            {/* AI Prompt (for AI rules) */}
                            {selectedRule.rule_type === 'AI' && selectedRule.ai_prompt && (
                                <div>
                                    <div style={{ fontWeight: 'bold', marginBottom: '0.5rem', color: '#94a3b8' }}>AI Prompt</div>
                                    <div style={{
                                        background: '#0f172a',
                                        padding: '1rem',
                                        borderRadius: '0.25rem',
                                        fontSize: '0.9rem',
                                        whiteSpace: 'pre-wrap'
                                    }}>
                                        {selectedRule.ai_prompt}
                                    </div>
                                </div>
                            )}

                            {/* Action */}
                            <div>
                                <div style={{ fontWeight: 'bold', marginBottom: '0.5rem', color: '#94a3b8' }}>Action</div>
                                <pre style={{
                                    background: '#0f172a',
                                    padding: '1rem',
                                    borderRadius: '0.25rem',
                                    margin: 0,
                                    fontSize: '0.8rem',
                                    overflow: 'auto'
                                }}>
                                    {formatAction(selectedRule.action)}
                                </pre>
                            </div>

                            {/* Metadata */}
                            <div style={{
                                display: 'grid',
                                gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))',
                                gap: '1rem',
                                padding: '1rem',
                                background: '#0f172a',
                                borderRadius: '0.25rem',
                                fontSize: '0.85rem'
                            }}>
                                {selectedRule.group && (
                                    <div>
                                        <div style={{ color: '#64748b' }}>Group</div>
                                        <div>{selectedRule.group.name}</div>
                                    </div>
                                )}
                                <div>
                                    <div style={{ color: '#64748b' }}>Order</div>
                                    <div>{selectedRule.order || 'N/A'}</div>
                                </div>
                                <div>
                                    <div style={{ color: '#64748b' }}>Status</div>
                                    <div style={{ color: selectedRule.is_active ? '#10b981' : '#dc2626' }}>
                                        {selectedRule.is_active ? 'Active' : 'Inactive'}
                                    </div>
                                </div>
                            </div>
                        </div>
                    ) : null}
                </div>
            </div>
        );
    };

    const renderBulkActionModal = () => {
        if (!showBulkActionModal) return null;

        const actionTitles = {
            remove_rule: 'Remove Rule Effect',
            delete: 'Mark as Deleted',
            highlight: 'Apply Highlight',
            update: 'Update Fields',
            split: 'Split Items',
            restore: 'Restore to Original'
        };

        return (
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
                    background: '#1e293b',
                    borderRadius: '0.5rem',
                    padding: '1.5rem',
                    width: '600px',
                    maxWidth: '90vw',
                    maxHeight: '80vh',
                    overflow: 'auto'
                }}>
                    <h3 style={{ marginTop: 0 }}>{actionTitles[bulkAction]}</h3>
                    <p style={{ color: '#94a3b8' }}>
                        This action will be applied to {selectedItems.size} selected item(s).
                    </p>

                    {bulkAction === 'highlight' && (
                        <div style={{ marginBottom: '1rem' }}>
                            <label>Highlight Color:</label>
                            <select
                                value={highlightColor}
                                onChange={(e) => setHighlightColor(e.target.value)}
                                style={{
                                    width: '100%',
                                    padding: '0.5rem',
                                    marginTop: '0.5rem',
                                    background: '#0f172a',
                                    color: 'white',
                                    border: '1px solid #334155',
                                    borderRadius: '0.25rem'
                                }}
                            >
                                <option value="yellow">Yellow</option>
                                <option value="red">Red</option>
                                <option value="green">Green</option>
                                <option value="blue">Blue</option>
                                <option value="orange">Orange</option>
                                <option value="purple">Purple</option>
                            </select>
                        </div>
                    )}

                    {bulkAction === 'update' && (
                        <div style={{ marginBottom: '1rem' }}>
                            <label>Fields to Update:</label>
                            {updateFields.map((uf, index) => (
                                <div key={index} style={{ display: 'flex', gap: '0.5rem', marginTop: '0.5rem', alignItems: 'center' }}>
                                    <select
                                        value={uf.field}
                                        onChange={(e) => updateFieldChange(index, 'field', e.target.value)}
                                        style={{
                                            flex: '1 1 45%',
                                            minWidth: '150px',
                                            maxWidth: '50%',
                                            padding: '0.5rem',
                                            background: '#0f172a',
                                            color: 'white',
                                            border: '1px solid #334155',
                                            borderRadius: '0.25rem',
                                            boxSizing: 'border-box'
                                        }}
                                    >
                                        <option value="">Select field...</option>
                                        {availableFields.map(f => (
                                            <option key={f} value={f}>{f}</option>
                                        ))}
                                    </select>
                                    <input
                                        type="text"
                                        placeholder="New value"
                                        value={uf.value}
                                        onChange={(e) => updateFieldChange(index, 'value', e.target.value)}
                                        style={{
                                            flex: '1 1 45%',
                                            minWidth: '100px',
                                            padding: '0.5rem',
                                            background: '#0f172a',
                                            color: 'white',
                                            border: '1px solid #334155',
                                            borderRadius: '0.25rem',
                                            boxSizing: 'border-box'
                                        }}
                                    />
                                    {updateFields.length > 1 && (
                                        <button
                                            onClick={() => removeUpdateField(index)}
                                            style={{
                                                padding: '0.5rem',
                                                background: '#dc2626',
                                                color: 'white',
                                                border: 'none',
                                                borderRadius: '0.25rem',
                                                cursor: 'pointer'
                                            }}
                                        >
                                            <X size={14} />
                                        </button>
                                    )}
                                </div>
                            ))}
                            <button
                                onClick={addUpdateField}
                                style={{
                                    marginTop: '0.5rem',
                                    padding: '0.5rem 1rem',
                                    background: '#3b82f6',
                                    color: 'white',
                                    border: 'none',
                                    borderRadius: '0.25rem',
                                    cursor: 'pointer'
                                }}
                            >
                                + Add Field
                            </button>
                        </div>
                    )}

                    {bulkAction === 'split' && (
                        <div style={{ marginBottom: '1rem' }}>
                            <label>Split Configuration:</label>
                            <div style={{ marginTop: '0.5rem' }}>
                                <select
                                    value={splitField}
                                    onChange={(e) => setSplitField(e.target.value)}
                                    style={{
                                        width: '100%',
                                        padding: '0.5rem',
                                        background: '#0f172a',
                                        color: 'white',
                                        border: '1px solid #334155',
                                        borderRadius: '0.25rem',
                                        marginBottom: '0.5rem'
                                    }}
                                >
                                    <option value="">Select field to split...</option>
                                    {availableFields.map(f => (
                                        <option key={f} value={f}>{f}</option>
                                    ))}
                                </select>
                                <input
                                    type="text"
                                    placeholder="Delimiter (e.g., , or ;)"
                                    value={splitDelimiter}
                                    onChange={(e) => setSplitDelimiter(e.target.value)}
                                    style={{
                                        width: '100%',
                                        padding: '0.5rem',
                                        background: '#0f172a',
                                        color: 'white',
                                        border: '1px solid #334155',
                                        borderRadius: '0.25rem'
                                    }}
                                />
                            </div>
                        </div>
                    )}

                    {(bulkAction === 'remove_rule' || bulkAction === 'delete' || bulkAction === 'restore') && (
                        <div style={{
                            padding: '1rem',
                            background: '#0f172a',
                            borderRadius: '0.25rem',
                            marginBottom: '1rem'
                        }}>
                            {bulkAction === 'remove_rule' && (
                                <p>This will reset the items to their original raw data and clear all rule effects.</p>
                            )}
                            {bulkAction === 'delete' && (
                                <p>This will mark the items as deleted. They will not appear in the final export.</p>
                            )}
                            {bulkAction === 'restore' && (
                                <p>This will restore items to their original state before any cleansing was applied.</p>
                            )}
                        </div>
                    )}

                    {/* Apply Mode - only show for actions that can stack */}
                    {(bulkAction === 'highlight' || bulkAction === 'update') && (
                        <div style={{ marginBottom: '1rem' }}>
                            <label style={{ display: 'block', marginBottom: '0.5rem' }}>Apply Mode:</label>
                            <div style={{ display: 'flex', gap: '1rem' }}>
                                <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer' }}>
                                    <input
                                        type="radio"
                                        name="applyMode"
                                        value="stack"
                                        checked={applyMode === 'stack'}
                                        onChange={(e) => setApplyMode(e.target.value)}
                                    />
                                    <span>Stack on existing rules</span>
                                </label>
                                <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer' }}>
                                    <input
                                        type="radio"
                                        name="applyMode"
                                        value="replace"
                                        checked={applyMode === 'replace'}
                                        onChange={(e) => setApplyMode(e.target.value)}
                                    />
                                    <span>Replace existing rules</span>
                                </label>
                            </div>
                            <p style={{ fontSize: '0.85rem', color: '#94a3b8', marginTop: '0.5rem' }}>
                                {applyMode === 'stack'
                                    ? 'New action will be added to any existing cleansing effects.'
                                    : 'This will reset items to original data before applying this action.'}
                            </p>
                        </div>
                    )}

                    {/* Reason for action - required */}
                    <div style={{ marginBottom: '1rem' }}>
                        <label style={{ display: 'block', marginBottom: '0.5rem' }}>
                            Reason for this action: <span style={{ color: '#ef4444' }}>*</span>
                        </label>
                        <textarea
                            value={actionReason}
                            onChange={(e) => setActionReason(e.target.value)}
                            placeholder="Explain why this manual action is needed..."
                            rows={3}
                            style={{
                                width: '100%',
                                padding: '0.5rem',
                                background: '#0f172a',
                                color: 'white',
                                border: actionReason.trim() ? '1px solid #334155' : '1px solid #ef4444',
                                borderRadius: '0.25rem',
                                resize: 'vertical',
                                fontFamily: 'inherit'
                            }}
                        />
                        {!actionReason.trim() && (
                            <p style={{ fontSize: '0.85rem', color: '#ef4444', marginTop: '0.25rem' }}>
                                A reason is required for manual actions
                            </p>
                        )}
                    </div>

                    <div style={{ display: 'flex', gap: '0.5rem', justifyContent: 'flex-end' }}>
                        <button
                            onClick={() => {
                                setShowBulkActionModal(false);
                                setActionReason('');
                                setApplyMode('stack');
                            }}
                            disabled={actionLoading}
                            style={{
                                padding: '0.5rem 1rem',
                                background: '#64748b',
                                color: 'white',
                                border: 'none',
                                borderRadius: '0.25rem',
                                cursor: 'pointer'
                            }}
                        >
                            Cancel
                        </button>
                        <button
                            onClick={handleBulkAction}
                            disabled={actionLoading || !actionReason.trim()}
                            style={{
                                padding: '0.5rem 1rem',
                                background: actionReason.trim() ? '#3b82f6' : '#475569',
                                color: 'white',
                                border: 'none',
                                borderRadius: '0.25rem',
                                cursor: actionReason.trim() ? 'pointer' : 'not-allowed'
                            }}
                        >
                            {actionLoading ? 'Processing...' : 'Apply'}
                        </button>
                    </div>
                </div>
            </div>
        );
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
            highlight: '#f59e0b',
            none: '#6b7280',
            manual_remove: '#64748b',
            restore: '#10b981'
        };
        return colors[actionType] || '#6b7280';
    };

    const renderTabSwitcher = () => (
        <div style={{
            display: 'flex',
            gap: '0',
            marginBottom: '1rem',
            borderBottom: '1px solid #334155'
        }}>
            <button
                onClick={() => setActiveTab('summary')}
                style={{
                    padding: '0.75rem 1.5rem',
                    background: activeTab === 'summary' ? '#1e40af' : 'transparent',
                    color: activeTab === 'summary' ? 'white' : '#94a3b8',
                    border: 'none',
                    borderBottom: activeTab === 'summary' ? '2px solid #3b82f6' : '2px solid transparent',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '0.5rem',
                    fontSize: '0.95rem',
                    fontWeight: activeTab === 'summary' ? 'bold' : 'normal',
                    transition: 'all 0.2s'
                }}
            >
                <LayoutGrid size={18} />
                Summary
            </button>
            <button
                onClick={() => setActiveTab('detailed')}
                style={{
                    padding: '0.75rem 1.5rem',
                    background: activeTab === 'detailed' ? '#1e40af' : 'transparent',
                    color: activeTab === 'detailed' ? 'white' : '#94a3b8',
                    border: 'none',
                    borderBottom: activeTab === 'detailed' ? '2px solid #3b82f6' : '2px solid transparent',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '0.5rem',
                    fontSize: '0.95rem',
                    fontWeight: activeTab === 'detailed' ? 'bold' : 'normal',
                    transition: 'all 0.2s'
                }}
            >
                <List size={18} />
                Detailed View
            </button>
        </div>
    );

    const renderSummaryTab = () => {
        if (loadingSummary) {
            return (
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '3rem' }}>
                    <RefreshCw size={24} className="spin" style={{ marginRight: '0.5rem' }} />
                    Loading summary...
                </div>
            );
        }

        if (!summaryData) {
            return (
                <div className="glass-panel" style={{ padding: '2rem', textAlign: 'center' }}>
                    <p style={{ color: '#94a3b8' }}>Select cleanse runs above to view summary statistics.</p>
                </div>
            );
        }

        return (
            <div>
                {/* Summary Stats Cards */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: '1rem', marginBottom: '1.5rem' }}>
                    <div className="glass-panel" style={{ padding: '1rem', display: 'flex', alignItems: 'center' }}>
                        <div style={{ background: 'rgba(59, 130, 246, 0.2)', padding: '0.75rem', borderRadius: '0.5rem', color: '#3b82f6', marginRight: '1rem' }}>
                            <FileText size={22} />
                        </div>
                        <div>
                            <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>Total Items</div>
                            <div style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{formatNumber(summaryData.summary.total_items)}</div>
                        </div>
                    </div>
                    <div className="glass-panel" style={{ padding: '1rem', display: 'flex', alignItems: 'center' }}>
                        <div style={{ background: 'rgba(16, 185, 129, 0.2)', padding: '0.75rem', borderRadius: '0.5rem', color: '#10b981', marginRight: '1rem' }}>
                            <CheckCircle size={22} />
                        </div>
                        <div>
                            <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>Committed</div>
                            <div style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{formatNumber(summaryData.summary.committed_items)}</div>
                            <div style={{ fontSize: '0.75rem', color: '#64748b' }}>
                                {summaryData.summary.total_items > 0 ? ((summaryData.summary.committed_items / summaryData.summary.total_items) * 100).toFixed(1) : 0}%
                            </div>
                        </div>
                    </div>
                    <div className="glass-panel" style={{ padding: '1rem', display: 'flex', alignItems: 'center', borderLeft: summaryData.summary.deleted_items > 0 ? '3px solid #ef4444' : 'none' }}>
                        <div style={{ background: 'rgba(239, 68, 68, 0.2)', padding: '0.75rem', borderRadius: '0.5rem', color: '#ef4444', marginRight: '1rem' }}>
                            <Trash2 size={22} />
                        </div>
                        <div>
                            <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>Deleted</div>
                            <div style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{formatNumber(summaryData.summary.deleted_items)}</div>
                            <div style={{ fontSize: '0.75rem', color: '#64748b' }}>
                                {summaryData.summary.total_items > 0 ? ((summaryData.summary.deleted_items / summaryData.summary.total_items) * 100).toFixed(1) : 0}%
                            </div>
                        </div>
                    </div>
                    <div className="glass-panel" style={{ padding: '1rem', display: 'flex', alignItems: 'center' }}>
                        <div style={{ background: 'rgba(245, 158, 11, 0.2)', padding: '0.75rem', borderRadius: '0.5rem', color: '#f59e0b', marginRight: '1rem' }}>
                            <Activity size={22} />
                        </div>
                        <div>
                            <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>Pending Review</div>
                            <div style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{formatNumber(summaryData.summary.pending_items)}</div>
                        </div>
                    </div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(350px, 1fr))', gap: '1.5rem', marginBottom: '1.5rem' }}>
                    {/* By Action Type */}
                    <div className="glass-panel">
                        <h3 style={{ marginTop: 0, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                            <PieChart size={20} />
                            By Action Type
                        </h3>
                        {Object.keys(summaryData.by_action_type).length > 0 ? (
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                                {Object.entries(summaryData.by_action_type)
                                    .sort((a, b) => b[1] - a[1])
                                    .map(([actionType, count]) => {
                                        const total = Object.values(summaryData.by_action_type).reduce((a, b) => a + b, 0);
                                        const percentage = total > 0 ? (count / total) * 100 : 0;
                                        return (
                                            <div
                                                key={actionType}
                                                onClick={() => navigateToDetailed('action_type', actionType)}
                                                style={{
                                                    padding: '0.75rem',
                                                    background: 'rgba(0,0,0,0.2)',
                                                    borderRadius: '0.5rem',
                                                    cursor: 'pointer',
                                                    transition: 'background 0.2s',
                                                    border: '1px solid transparent'
                                                }}
                                                onMouseEnter={(e) => {
                                                    e.currentTarget.style.background = 'rgba(59, 130, 246, 0.15)';
                                                    e.currentTarget.style.borderColor = '#3b82f6';
                                                }}
                                                onMouseLeave={(e) => {
                                                    e.currentTarget.style.background = 'rgba(0,0,0,0.2)';
                                                    e.currentTarget.style.borderColor = 'transparent';
                                                }}
                                            >
                                                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                                                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                                        <span style={{
                                                            width: '10px',
                                                            height: '10px',
                                                            borderRadius: '50%',
                                                            background: getActionColor(actionType)
                                                        }} />
                                                        <span style={{ textTransform: 'capitalize', fontWeight: '500' }}>{actionType.replace('_', ' ')}</span>
                                                    </div>
                                                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                                        <span style={{ color: '#94a3b8', fontSize: '0.9rem' }}>{count} ({percentage.toFixed(1)}%)</span>
                                                        <ArrowRight size={14} style={{ color: '#64748b' }} />
                                                    </div>
                                                </div>
                                                <div style={{ background: 'rgba(255,255,255,0.1)', height: '6px', borderRadius: '3px', overflow: 'hidden' }}>
                                                    <div style={{
                                                        width: `${percentage}%`,
                                                        background: getActionColor(actionType),
                                                        height: '100%',
                                                        transition: 'width 0.3s ease'
                                                    }} />
                                                </div>
                                            </div>
                                        );
                                    })}
                            </div>
                        ) : (
                            <div style={{ color: '#94a3b8', textAlign: 'center', padding: '2rem' }}>No actions recorded yet.</div>
                        )}
                    </div>

                    {/* No Rules Applied */}
                    {summaryData.by_rule_type.none > 0 && (
                        <div className="glass-panel" style={{ borderLeft: '3px solid #6b7280' }}>
                            <h3 style={{ marginTop: 0, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                <AlertTriangle size={20} style={{ color: '#f59e0b' }} />
                                Items Without Rules
                            </h3>
                            <p style={{ color: '#94a3b8', marginBottom: '1rem' }}>
                                These items have been cleansed but no rules matched. They may need manual review.
                            </p>
                            <div
                                onClick={() => navigateToDetailed('rule_type', 'none')}
                                style={{
                                    padding: '1rem',
                                    background: 'rgba(0,0,0,0.2)',
                                    borderRadius: '0.5rem',
                                    cursor: 'pointer',
                                    display: 'flex',
                                    justifyContent: 'space-between',
                                    alignItems: 'center',
                                    transition: 'background 0.2s'
                                }}
                                onMouseEnter={(e) => e.currentTarget.style.background = 'rgba(59, 130, 246, 0.15)'}
                                onMouseLeave={(e) => e.currentTarget.style.background = 'rgba(0,0,0,0.2)'}
                            >
                                <div>
                                    <div style={{ fontSize: '1.25rem', fontWeight: 'bold' }}>{summaryData.by_rule_type.none} items</div>
                                    <div style={{ fontSize: '0.85rem', color: '#94a3b8' }}>Click to view and apply manual rules</div>
                                </div>
                                <ArrowRight size={20} style={{ color: '#3b82f6' }} />
                            </div>
                        </div>
                    )}
                </div>

                {/* Rule Breakdown Table */}
                {summaryData.rule_breakdown && summaryData.rule_breakdown.length > 0 && (
                    <div className="glass-panel">
                        <h3 style={{ marginTop: 0, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                            <List size={20} />
                            Rule Breakdown
                        </h3>
                        <p style={{ color: '#94a3b8', marginBottom: '1rem', fontSize: '0.9rem' }}>
                            Click any row to view and modify items affected by that rule.
                        </p>
                        <div style={{ overflowX: 'auto' }}>
                            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                                <thead>
                                    <tr style={{ borderBottom: '1px solid #334155', textAlign: 'left' }}>
                                        <th style={{ padding: '0.75rem' }}>Rule Name</th>
                                        <th style={{ padding: '0.75rem' }}>Action Type</th>
                                        <th style={{ padding: '0.75rem', textAlign: 'right' }}>Items Affected</th>
                                        <th style={{ padding: '0.75rem', textAlign: 'right' }}>Deleted</th>
                                        <th style={{ padding: '0.75rem', width: '50px' }}></th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {summaryData.rule_breakdown.map((rule, idx) => (
                                        <tr
                                            key={idx}
                                            onClick={() => navigateToDetailed('rule_name', rule.rule_name)}
                                            style={{
                                                borderBottom: '1px solid #1e293b',
                                                cursor: 'pointer',
                                                transition: 'background 0.2s'
                                            }}
                                            onMouseEnter={(e) => e.currentTarget.style.background = 'rgba(59, 130, 246, 0.1)'}
                                            onMouseLeave={(e) => e.currentTarget.style.background = 'transparent'}
                                        >
                                            <td style={{ padding: '0.75rem', fontWeight: '500' }}>{rule.rule_name}</td>
                                            <td style={{ padding: '0.75rem' }}>
                                                <span style={{
                                                    padding: '0.25rem 0.5rem',
                                                    borderRadius: '0.25rem',
                                                    fontSize: '0.75rem',
                                                    fontWeight: 'bold',
                                                    backgroundColor: getActionColor(rule.action_type),
                                                    color: rule.action_type === 'highlight' ? 'black' : 'white',
                                                    textTransform: 'uppercase'
                                                }}>
                                                    {rule.action_type}
                                                </span>
                                            </td>
                                            <td style={{ padding: '0.75rem', textAlign: 'right' }}>{rule.item_count}</td>
                                            <td style={{ padding: '0.75rem', textAlign: 'right', color: rule.deleted_count > 0 ? '#ef4444' : '#64748b' }}>
                                                {rule.deleted_count}
                                            </td>
                                            <td style={{ padding: '0.75rem', textAlign: 'center' }}>
                                                <ArrowRight size={16} style={{ color: '#64748b' }} />
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </div>
                )}
            </div>
        );
    };

    const renderDetailedTab = () => (
        <div className="glass-panel">
            {renderFilters()}
            {renderBulkActions()}
            {renderItemsTable()}
        </div>
    );

    return (
        <div>
            <h1 style={{ fontSize: '1.5rem', fontWeight: 'bold', marginBottom: '1.5rem' }}>Review & Approve</h1>

            {/* Selection Controls */}
            <div className="glass-panel" style={{ marginBottom: '1rem' }}>
                <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', alignItems: 'center' }}>
                    <select
                        value={selectedClientId}
                        onChange={(e) => updateClient(e.target.value)}
                        style={{ padding: '0.5rem', borderRadius: '0.25rem', background: '#1e293b', color: 'white', border: '1px solid #334155' }}
                    >
                        {clientList.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
                    </select>

                    <select
                        value={type}
                        onChange={(e) => setType(e.target.value)}
                        style={{ padding: '0.5rem', borderRadius: '0.25rem', background: '#1e293b', color: 'white', border: '1px solid #334155' }}
                    >
                        <option value="job">Jobs</option>
                        <option value="concierge">Concierge Items</option>
                    </select>

                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <label>Period:</label>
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
                </div>
            </div>

            {/* Run Selector */}
            {renderRunSelector()}

            {/* Locked Period Warning */}
            {periodLockStatus?.is_locked && (
                <div style={{
                    background: 'rgba(234, 179, 8, 0.15)',
                    border: '1px solid #eab308',
                    borderRadius: '0.5rem',
                    padding: '1rem',
                    marginBottom: '1rem',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '0.75rem'
                }}>
                    <Lock size={20} style={{ color: '#eab308' }} />
                    <div>
                        <strong style={{ color: '#eab308' }}>Period Locked</strong>
                        <p style={{ margin: '0.25rem 0 0 0', color: '#94a3b8', fontSize: '0.875rem' }}>
                            This period is currently <strong>{periodLockStatus.status}</strong>.
                            Modifications to items are disabled.
                            {user?.is_staff && ' Use the Unlock button to enable editing.'}
                        </p>
                    </div>
                </div>
            )}

            {/* Tab Switcher */}
            {selectedRuns.length > 0 && renderTabSwitcher()}

            {/* Tab Content */}
            {selectedRuns.length > 0 && (
                activeTab === 'summary' ? renderSummaryTab() : renderDetailedTab()
            )}

            {/* Bulk Action Modal */}
            {renderBulkActionModal()}

            {/* Rule Details Modal */}
            {renderRuleModal()}
        </div>
    );
};

export default ReviewPage;
