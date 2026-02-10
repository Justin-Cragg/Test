import React, { useEffect, useState } from 'react';
import api from '../api';
import { Plus, Trash2, Edit2, Layers, Brain, Zap, ArrowUp, ArrowDown, Power, Share2, Globe, Building2, Users } from 'lucide-react';
import RuleBuilder from '../components/RuleBuilder';
import ActionBuilder from '../components/ActionBuilder';
import { useAuth } from '../context/AuthContext';

const RuleConfig = () => {
    const [rules, setRules] = useState([]);
    const [groups, setGroups] = useState([]);
    const [selectedGroup, setSelectedGroup] = useState(null);
    const [loading, setLoading] = useState(true);
    const [showModal, setShowModal] = useState(false);
    const [showGroupModal, setShowGroupModal] = useState(false);

    // Rule State
    const [editingRule, setEditingRule] = useState(null);
    const [ruleForm, setRuleForm] = useState({
        name: '',
        description: '',
        rule_type: 'STANDARD',
        action: { type: 'highlight', color: 'yellow' },
        conditions: { operator: 'AND', conditions: [] },
        ai_prompt: '',
        order: 0,
        is_active: true
    });

    const [clients, setClients] = useState([]);
    const [allClientsForSharing, setAllClientsForSharing] = useState([]);

    // Group State - now supports multi-client creation
    const [newGroup, setNewGroup] = useState({ name: '', description: '', is_global: false, shareClientId: '', selectedClients: [] });
    const [editingGroup, setEditingGroup] = useState(null);
    const [pendingInvites, setPendingInvites] = useState([]);
    const [pendingGlobalRequests, setPendingGlobalRequests] = useState([]);
    const [currentClient, setCurrentClient] = useState(null);
    const [ruleFormError, setRuleFormError] = useState('');
    const [groupFormError, setGroupFormError] = useState('');

    const clientId = localStorage.getItem('selectedClientId');
    const { user } = useAuth();
    const isAdmin = user?.is_staff || false;

    useEffect(() => {
        if (clientId) {
            fetchGroups();
            fetchClients();
            fetchAllClientsForSharing();
            fetchPendingInvites();
            if (isAdmin) {
                fetchPendingGlobalRequests();
            }
        }
    }, [clientId, isAdmin]);

    useEffect(() => {
        if (selectedGroup) {
            fetchRules(selectedGroup);
        } else {
            setRules([]);
        }
    }, [selectedGroup]);

    const fetchClients = async () => {
        try {
            const response = await api.get('/clients/');
            setClients(response.data);
            // Set current client from the list
            if (clientId) {
                const current = response.data.find(c => c.id === parseInt(clientId));
                setCurrentClient(current || null);
            }
        } catch (error) {
            console.error("Failed to fetch clients", error);
        }
    };

    const fetchAllClientsForSharing = async () => {
        try {
            const response = await api.get('/clients/for_sharing/');
            setAllClientsForSharing(response.data);
        } catch (error) {
            console.error("Failed to fetch all clients for sharing", error);
        }
    };

    const fetchGroups = async () => {
        try {
            const response = await api.get(`/rules/rule_groups/?client=${clientId}`);
            setGroups(response.data);
            if (response.data.length > 0 && !selectedGroup) {
                setSelectedGroup(response.data[0].id);
            }
            setLoading(false);
        } catch (error) {
            console.error("Failed to fetch groups", error);
            setLoading(false);
        }
    };

    const fetchPendingInvites = async () => {
        try {
            const response = await api.get('/rules/share_invites/pending/');
            setPendingInvites(response.data);
        } catch (error) {
            console.error("Failed to fetch pending invites", error);
        }
    };

    const fetchPendingGlobalRequests = async () => {
        try {
            const response = await api.get('/rules/global_requests/pending/');
            setPendingGlobalRequests(response.data);
        } catch (error) {
            console.error("Failed to fetch pending global requests", error);
        }
    };

    const fetchRules = async (groupId) => {
        setLoading(true);
        try {
            const response = await api.get(`/rules/rules/?group=${groupId}&ordering=order`);
            setRules(response.data);
        } catch (error) {
            console.error("Failed to fetch rules", error);
        } finally {
            setLoading(false);
        }
    };

    const handleSaveRule = async (e) => {
        e.preventDefault();
        setRuleFormError('');
        
        if (!ruleForm.description || ruleForm.description.trim() === '') {
            setRuleFormError('Description is required. Please provide a description for this rule.');
            return;
        }
        
        if (!clientId || !selectedGroup) return;

        const payload = {
            ...ruleForm,
            client: clientId,
            group: selectedGroup
        };

        try {
            if (editingRule) {
                await api.patch(`/rules/rules/${editingRule.id}/`, payload);
            } else {
                await api.post('/rules/rules/', payload);
            }
            setShowModal(false);
            setEditingRule(null);
            resetRuleForm();
            fetchRules(selectedGroup);
        } catch (error) {
            console.error("Failed to save rule", error);
            if (error.response?.data?.description) {
                setRuleFormError(`Description: ${error.response.data.description.join(' ')}`);
            } else if (error.response?.data) {
                setRuleFormError(typeof error.response.data === 'string' ? error.response.data : JSON.stringify(error.response.data));
            } else {
                setRuleFormError('Failed to save rule. Please try again.');
            }
        }
    };

    const handleSaveGroup = async (e) => {
        e.preventDefault();
        setGroupFormError('');
        
        if (!newGroup.description || newGroup.description.trim() === '') {
            setGroupFormError('Description is required. Please provide a description for this rule group.');
            return;
        }

        try {
            if (editingGroup) {
                // Editing: update single group
                const payload = {
                    name: newGroup.name,
                    description: newGroup.description,
                    is_global: newGroup.is_global,
                    client: editingGroup.client
                };
                const res = await api.patch(`/rules/rule_groups/${editingGroup.id}/`, payload);
                setGroups(groups.map(g => g.id === editingGroup.id ? res.data : g));
            } else {
                // Creating: create a group for each selected client
                const clientsToCreate = newGroup.selectedClients.length > 0
                    ? newGroup.selectedClients
                    : (clientId ? [parseInt(clientId)] : []);

                if (clientsToCreate.length === 0) {
                    alert("Please select at least one client.");
                    return;
                }

                const createdGroups = [];
                for (const cId of clientsToCreate) {
                    const payload = {
                        name: newGroup.name,
                        description: newGroup.description,
                        is_global: newGroup.is_global,
                        client: cId
                    };
                    const res = await api.post('/rules/rule_groups/', payload);
                    createdGroups.push(res.data);
                }

                // Refresh groups to show newly created ones
                await fetchGroups();

                if (createdGroups.length > 0) {
                    setSelectedGroup(createdGroups[0].id);
                }

                if (createdGroups.length > 1) {
                    alert(`Created ${createdGroups.length} rule groups (one for each selected client).`);
                }
            }
            setShowGroupModal(false);
            setEditingGroup(null);
            setNewGroup({ name: '', description: '', is_global: false, share_email: '', selectedClients: [] });
        } catch (error) {
            console.error("Failed to save group", error);
            if (error.response?.data?.description) {
                setGroupFormError(`Description: ${error.response.data.description.join(' ')}`);
            } else if (error.response?.data?.detail) {
                setGroupFormError(error.response.data.detail);
            } else if (error.response?.data) {
                const errorData = error.response.data;
                const errorMessages = Object.entries(errorData)
                    .map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(' ') : value}`)
                    .join('; ');
                setGroupFormError(errorMessages || 'Failed to save group. Please try again.');
            } else {
                setGroupFormError(error.message || 'Failed to save group. Please try again.');
            }
        }
    };

    const handleShareInvite = async (groupId, targetClientId) => {
        if (!targetClientId) return;
        try {
            await api.post('/rules/share_invites/', {
                rule_group: groupId,
                to_client: parseInt(targetClientId)
            });
            alert('Share invite sent! Users of that client can now accept it.');
            setNewGroup({ ...newGroup, shareClientId: '' });
        } catch (error) {
            console.error("Failed to send share invite", error);
            alert(error.response?.data?.detail || "Failed to send share invite.");
        }
    };

    const handleAcceptInvite = async (inviteId) => {
        try {
            await api.post(`/rules/share_invites/${inviteId}/accept/`);
            fetchPendingInvites();
            fetchGroups();
            alert('Invite accepted!');
        } catch (error) {
            console.error("Failed to accept invite", error);
        }
    };

    const handleRejectInvite = async (inviteId) => {
        try {
            await api.post(`/rules/share_invites/${inviteId}/reject/`);
            fetchPendingInvites();
            alert('Invite rejected.');
        } catch (error) {
            console.error("Failed to reject invite", error);
        }
    };

    const handleRequestGlobal = async (groupId) => {
        try {
            await api.post('/rules/global_requests/', {
                rule_group: groupId,
                request_notes: 'User requested to make this rule group global.'
            });
            alert('Global request submitted for admin approval.');
        } catch (error) {
            console.error("Failed to submit global request", error);
            if (error.response?.data?.detail) {
                alert(error.response.data.detail);
            } else {
                alert("Failed to submit global request.");
            }
        }
    };

    const handleApproveGlobalRequest = async (requestId) => {
        try {
            await api.post(`/rules/global_requests/${requestId}/approve/`);
            fetchPendingGlobalRequests();
            fetchGroups();
            alert('Request approved! Rule group is now global.');
        } catch (error) {
            console.error("Failed to approve request", error);
        }
    };

    const handleRejectGlobalRequest = async (requestId) => {
        try {
            await api.post(`/rules/global_requests/${requestId}/reject/`);
            fetchPendingGlobalRequests();
            alert('Request rejected.');
        } catch (error) {
            console.error("Failed to reject request", error);
        }
    };

    const handleDeleteGroup = async (e, groupId) => {
        e.stopPropagation();
        if (!window.confirm("Are you sure you want to delete this group? All rules within it will be deleted.")) return;

        try {
            await api.delete(`/rules/rule_groups/${groupId}/`);
            const newGroups = groups.filter(g => g.id !== groupId);
            setGroups(newGroups);
            if (selectedGroup === groupId) {
                setSelectedGroup(newGroups.length > 0 ? newGroups[0].id : null);
            }
        } catch (error) {
            console.error("Failed to delete group", error);
            if (error.response && error.response.status === 403) {
                alert("You do not have permission to delete this group. You can only delete groups owned by your client.");
            } else {
                alert("Failed to delete group. Please try again.");
            }
        }
    };

    const openGroupModal = (group = null) => {
        setGroupFormError('');
        if (group) {
            setEditingGroup(group);
            setNewGroup({
                name: group.name,
                description: group.description || '',
                is_global: group.is_global || false,
                shareClientId: '',
                selectedClients: [] // Not used when editing
            });
        } else {
            setEditingGroup(null);
            // For new groups, pre-select current client
            setNewGroup({
                name: '',
                description: '',
                is_global: false,
                shareClientId: '',
                selectedClients: clientId ? [parseInt(clientId)] : []
            });
        }
        setShowGroupModal(true);
    };

    const handleDeleteRule = async (id) => {
        if (!window.confirm("Are you sure?")) return;
        try {
            await api.delete(`/rules/rules/${id}/`);
            fetchRules(selectedGroup);
        } catch (error) {
            console.error("Failed to delete rule", error);
        }
    };

    const handleToggleStatus = async (rule) => {
        try {
            await api.patch(`/rules/rules/${rule.id}/`, { is_active: !rule.is_active });
            fetchRules(selectedGroup);
        } catch (error) {
            console.error("Failed to toggle status", error);
        }
    };

    const handleReorder = async (rule, direction) => {
        const currentIndex = rules.findIndex(r => r.id === rule.id);
        if (currentIndex === -1) return;

        const newIndex = direction === 'up' ? currentIndex - 1 : currentIndex + 1;
        if (newIndex < 0 || newIndex >= rules.length) return;

        const otherRule = rules[newIndex];

        //Optimistic update
        const newRules = [...rules];
        newRules[currentIndex] = { ...otherRule, order: rule.order };
        newRules[newIndex] = { ...rule, order: otherRule.order };
        newRules.sort((a, b) => a.order - b.order);
        setRules(newRules);

        try {
            // Swap orders in backend
            await Promise.all([
                api.patch(`/rules/rules/${rule.id}/`, { order: otherRule.order }),
                api.patch(`/rules/rules/${otherRule.id}/`, { order: rule.order })
            ]);
            fetchRules(selectedGroup);
        } catch (error) {
            console.error("Failed to reorder", error);
            fetchRules(selectedGroup); // Revert on error
        }
    };

    const openEditModal = (rule) => {
        setRuleFormError('');
        setEditingRule(rule);
        setRuleForm({
            name: rule.name,
            description: rule.description || '',
            rule_type: rule.rule_type,
            action: rule.action,
            conditions: rule.conditions || { operator: 'AND', conditions: [] },
            ai_prompt: rule.ai_prompt || '',
            order: rule.order,
            is_active: rule.is_active
        });
        setShowModal(true);
    };

    const resetRuleForm = () => {
        setRuleForm({
            name: '',
            description: '',
            rule_type: 'STANDARD',
            action: { type: 'highlight', color: 'yellow' },
            conditions: { operator: 'AND', conditions: [] },
            ai_prompt: '',
            order: rules.length > 0 ? Math.max(...rules.map(r => r.order)) + 1 : 1,
            is_active: true
        });
    };

    if (!clientId) return <div>Please select a client.</div>;

    return (
        <div>
            {/* Header with Client Selector */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
                <h1 style={{ fontSize: '2rem', margin: 0 }}>Rule Configuration</h1>
                <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', padding: '0.5rem 1rem', background: 'rgba(59, 130, 246, 0.1)', borderRadius: '8px', border: '1px solid rgba(59, 130, 246, 0.3)' }}>
                        <Building2 size={20} color="#3b82f6" />
                        <select
                            value={clientId || ''}
                            onChange={(e) => {
                                localStorage.setItem('selectedClientId', e.target.value);
                                window.location.reload();
                            }}
                            style={{
                                background: 'transparent',
                                border: 'none',
                                color: '#fff',
                                fontSize: '1rem',
                                fontWeight: 'bold',
                                cursor: 'pointer',
                                outline: 'none',
                                minWidth: '150px'
                            }}
                        >
                            {clients.map(client => (
                                <option key={client.id} value={client.id} style={{ background: '#1e293b', color: '#fff' }}>
                                    {client.name}
                                </option>
                            ))}
                        </select>
                    </div>
                </div>
            </div>

            {/* Pending Share Invites */}
            {pendingInvites.filter(invite => invite.to_client === parseInt(clientId)).length > 0 && (
                <div className="glass-panel" style={{ marginBottom: '1rem', padding: '1rem', border: '1px solid #60a5fa' }}>
                    <h3 style={{ margin: '0 0 0.5rem 0', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <Share2 size={18} color="#60a5fa" /> Pending Share Invites
                    </h3>
                    {pendingInvites
                        .filter(invite => invite.to_client === parseInt(clientId))
                        .map(invite => (
                        <div key={invite.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '0.5rem', background: 'rgba(96, 165, 250, 0.1)', borderRadius: '4px', marginBottom: '0.5rem' }}>
                            <div>
                                <strong>{invite.rule_group_name}</strong>
                                <div style={{ color: '#94a3b8', fontSize: '0.85rem' }}>
                                    from <span style={{ color: '#fff' }}>{invite.rule_group_client_name}</span> (shared by {invite.from_user_email})
                                </div>
                                <div style={{ fontSize: '0.8rem', color: '#60a5fa', marginTop: '2px' }}>
                                    For client: <strong>{invite.to_client_name}</strong>
                                </div>
                            </div>
                            <div style={{ display: 'flex', gap: '0.5rem' }}>
                                <button className="btn" style={{ background: '#22c55e', padding: '0.25rem 0.75rem' }} onClick={() => handleAcceptInvite(invite.id)}>Accept (Clone)</button>
                                <button className="btn" style={{ background: '#ef4444', padding: '0.25rem 0.75rem' }} onClick={() => handleRejectInvite(invite.id)}>Reject</button>
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {/* Admin: Pending Global Requests */}
            {isAdmin && pendingGlobalRequests.length > 0 && (
                <div className="glass-panel" style={{ marginBottom: '1rem', padding: '1rem', border: '1px solid #a78bfa' }}>
                    <h3 style={{ margin: '0 0 0.5rem 0', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <Globe size={18} color="#a78bfa" /> Pending Global Requests
                    </h3>
                    {pendingGlobalRequests.map(req => (
                        <div key={req.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '0.5rem', background: 'rgba(167, 139, 250, 0.1)', borderRadius: '4px', marginBottom: '0.5rem' }}>
                            <div>
                                <strong>{req.rule_group_name}</strong>
                                <span style={{ color: '#94a3b8', fontSize: '0.85rem' }}> ({req.rule_group_client}) - Requested by {req.requested_by_email}</span>
                            </div>
                            <div style={{ display: 'flex', gap: '0.5rem' }}>
                                <button className="btn" style={{ background: '#22c55e', padding: '0.25rem 0.75rem' }} onClick={() => handleApproveGlobalRequest(req.id)}>Approve</button>
                                <button className="btn" style={{ background: '#ef4444', padding: '0.25rem 0.75rem' }} onClick={() => handleRejectGlobalRequest(req.id)}>Reject</button>
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {/* Create New Group Button - Fixed Section */}
            <div style={{ marginBottom: '1.5rem' }}>
                <button
                    className="btn"
                    style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}
                    onClick={() => openGroupModal(null)}
                    aria-label="Create New Rule Group"
                >
                    <Plus size={18} /> Create New Rule Group
                </button>
            </div>

            {/* Group Selection */}
            <div style={{ marginBottom: '2rem', display: 'flex', gap: '1rem', overflowX: 'auto', paddingBottom: '10px' }}>
                {groups.map(group => (
                    <div
                        key={group.id}
                        onClick={() => setSelectedGroup(group.id)}
                        className="glass-panel"
                        style={{
                            padding: '1rem',
                            cursor: 'pointer',
                            border: selectedGroup === group.id ? '1px solid #3b82f6' : '1px solid transparent',
                            background: selectedGroup === group.id ? 'rgba(59, 130, 246, 0.1)' : undefined,
                            minWidth: '250px',
                            maxWidth: '250px',
                            position: 'relative',
                            overflow: 'hidden'
                        }}
                    >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                            <div style={{ fontWeight: 'bold', marginBottom: '0.5rem' }}>{group.name}</div>
                            <div style={{ display: 'flex', gap: '5px' }}>
                                <button
                                    onClick={(e) => { e.stopPropagation(); openGroupModal(group); }}
                                    style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer', padding: 0 }}
                                    title="Edit Group"
                                >
                                    <Edit2 size={14} />
                                </button>
                                <button
                                    onClick={(e) => handleDeleteGroup(e, group.id)}
                                    style={{
                                        background: 'rgba(239, 68, 68, 0.1)',
                                        border: 'none',
                                        color: '#ef4444',
                                        cursor: 'pointer',
                                        padding: '5px',
                                        borderRadius: '4px',
                                        display: 'flex',
                                        alignItems: 'center',
                                        justifyContent: 'center',
                                        zIndex: 10
                                    }}
                                    title="Delete Group"
                                >
                                    <Trash2 size={14} />
                                </button>
                            </div>
                        </div>
                        <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>{group.description || 'No description'}</div>
                        {/* Type Badges - Only Global and Client types */}
                        <div style={{ display: 'flex', gap: '0.5rem', marginTop: '8px', flexWrap: 'wrap' }}>
                            {group.is_global && (
                                <span style={{
                                    display: 'inline-flex', alignItems: 'center', gap: '4px',
                                    padding: '2px 8px', borderRadius: '12px', fontSize: '0.7rem', fontWeight: 'bold',
                                    background: 'rgba(167, 139, 250, 0.2)', color: '#a78bfa', border: '1px solid rgba(167, 139, 250, 0.4)'
                                }}>
                                    <Globe size={10} /> Global
                                </span>
                            )}
                            {!group.is_global && (
                                <span style={{
                                    display: 'inline-flex', alignItems: 'center', gap: '4px',
                                    padding: '2px 8px', borderRadius: '12px', fontSize: '0.7rem', fontWeight: 'bold',
                                    background: 'rgba(100, 116, 139, 0.2)', color: '#94a3b8', border: '1px solid rgba(100, 116, 139, 0.4)'
                                }}>
                                    <Building2 size={10} /> Client
                                </span>
                            )}
                        </div>
                    </div>
                ))}
            </div>

            {selectedGroup && (
                <div className="glass-panel">
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
                        <h3>Rules in Group</h3>
                        <button className="btn" onClick={() => { resetRuleForm(); setRuleFormError(''); setShowModal(true); }}>
                            <Plus size={18} style={{ marginRight: '0.5rem' }} /> Add Rule
                        </button>
                    </div>

                    {loading ? (
                        <div>Loading rules...</div>
                    ) : rules.length > 0 ? (
                        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                            <thead>
                                <tr style={{ borderBottom: '1px solid var(--glass-border)', textAlign: 'left' }}>
                                    <th style={{ padding: '1rem' }}>Order</th>
                                    <th style={{ padding: '1rem' }}>Name</th>
                                    <th style={{ padding: '1rem' }}>Type</th>
                                    <th style={{ padding: '1rem' }}>Action</th>
                                    <th style={{ padding: '1rem' }}>Status</th>
                                    <th style={{ padding: '1rem' }}>Actions</th>
                                </tr>
                            </thead>
                            <tbody>
                                {rules.map((rule, index) => (
                                    <tr key={rule.id} style={{ borderBottom: '1px solid rgba(255,255,255,0.05)', opacity: rule.is_active ? 1 : 0.5 }}>
                                        <td style={{ padding: '1rem' }}>
                                            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '2px' }}>
                                                <button
                                                    onClick={() => handleReorder(rule, 'up')}
                                                    disabled={index === 0}
                                                    style={{ background: 'none', border: 'none', color: index === 0 ? '#475569' : '#94a3b8', cursor: index === 0 ? 'default' : 'pointer', padding: 0 }}
                                                >
                                                    <ArrowUp size={14} />
                                                </button>
                                                <span style={{ fontSize: '0.9rem', fontWeight: 'bold' }}>{rule.order}</span>
                                                <button
                                                    onClick={() => handleReorder(rule, 'down')}
                                                    disabled={index === rules.length - 1}
                                                    style={{ background: 'none', border: 'none', color: index === rules.length - 1 ? '#475569' : '#94a3b8', cursor: index === rules.length - 1 ? 'default' : 'pointer', padding: 0 }}
                                                >
                                                    <ArrowDown size={14} />
                                                </button>
                                            </div>
                                        </td>
                                        <td style={{ padding: '1rem' }}>
                                            <div style={{ fontWeight: 'bold' }}>{rule.name}</div>
                                            <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>{rule.description}</div>
                                        </td>
                                        <td style={{ padding: '1rem' }}>
                                            <span style={{
                                                padding: '0.25rem 0.5rem',
                                                borderRadius: '0.25rem',
                                                background: rule.rule_type === 'AI' ? 'rgba(139, 92, 246, 0.2)' : 'rgba(59, 130, 246, 0.2)',
                                                color: rule.rule_type === 'AI' ? '#a78bfa' : '#60a5fa',
                                                fontSize: '0.75rem',
                                                display: 'inline-flex', alignItems: 'center', gap: '5px'
                                            }}>
                                                {rule.rule_type === 'AI' ? <Brain size={12} /> : <Layers size={12} />}
                                                {rule.rule_type}
                                            </span>
                                        </td>
                                        <td style={{ padding: '1rem' }}>
                                            <span style={{ textTransform: 'capitalize' }}>{rule.action?.type}</span>
                                            {rule.action?.type === 'highlight' && (
                                                <span style={{
                                                    display: 'inline-block', width: '10px', height: '10px',
                                                    borderRadius: '50%', background: rule.action.color, marginLeft: '8px'
                                                }} />
                                            )}
                                        </td>
                                        <td style={{ padding: '1rem' }}>
                                            <button
                                                onClick={() => handleToggleStatus(rule)}
                                                style={{
                                                    background: 'none', border: 'none', cursor: 'pointer',
                                                    color: rule.is_active ? '#4ade80' : '#94a3b8',
                                                    display: 'flex', alignItems: 'center', gap: '5px'
                                                }}
                                            >
                                                <Power size={16} />
                                                {rule.is_active ? 'Active' : 'Inactive'}
                                            </button>
                                        </td>
                                        <td style={{ padding: '1rem' }}>
                                            <button onClick={() => openEditModal(rule)} style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer', marginRight: '0.5rem' }}>
                                                <Edit2 size={16} />
                                            </button>
                                            <button onClick={() => handleDeleteRule(rule.id)} style={{ background: 'none', border: 'none', color: '#ef4444', cursor: 'pointer' }}>
                                                <Trash2 size={16} />
                                            </button>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    ) : (
                        <div style={{ padding: '2rem', textAlign: 'center', color: '#94a3b8' }}>
                            No rules in this group.
                        </div>
                    )}
                </div>
            )}

            {/* Rule Modal */}
            {showModal && (
                <div style={{
                    position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
                    background: 'rgba(0,0,0,0.8)', display: 'flex', justifyContent: 'center', alignItems: 'center', zIndex: 1000
                }}>
                    <div className="glass-panel" style={{ width: '800px', maxHeight: '90vh', overflowY: 'auto', background: '#1e293b' }}>
                        <h2>{editingRule ? 'Edit Rule' : 'Add New Rule'}</h2>
                        
                        {ruleFormError && (
                            <div style={{
                                padding: '0.75rem 1rem',
                                marginBottom: '1rem',
                                background: 'rgba(239, 68, 68, 0.15)',
                                border: '1px solid rgba(239, 68, 68, 0.5)',
                                borderRadius: '8px',
                                color: '#fca5a5',
                                fontSize: '0.9rem',
                                display: 'flex',
                                alignItems: 'center',
                                gap: '0.5rem'
                            }}>
                                <span style={{ fontWeight: 'bold' }}>⚠️</span>
                                {ruleFormError}
                            </div>
                        )}
                        
                        <form onSubmit={handleSaveRule}>
                            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1rem' }}>
                                <div>
                                    <label style={{ display: 'block', marginBottom: '0.5rem' }}>Name</label>
                                    <input className="input-field" value={ruleForm.name} onChange={e => setRuleForm({ ...ruleForm, name: e.target.value })} required />
                                </div>
                                <div>
                                    <label style={{ display: 'block', marginBottom: '0.5rem' }}>Order</label>
                                    <input type="number" className="input-field" value={ruleForm.order} onChange={e => setRuleForm({ ...ruleForm, order: parseInt(e.target.value) })} />
                                </div>
                            </div>

                            <div style={{ marginBottom: '1rem' }}>
                                <label style={{ display: 'block', marginBottom: '0.5rem' }}>Description <span style={{ color: '#ef4444' }}>*</span></label>
                                <textarea className="input-field" value={ruleForm.description} onChange={e => setRuleForm({ ...ruleForm, description: e.target.value })} rows={2} required />
                            </div>

                            <div style={{ marginBottom: '1rem' }}>
                                <label style={{ display: 'block', marginBottom: '0.5rem' }}>Rule Type</label>
                                <div style={{ display: 'flex', gap: '1rem' }}>
                                    <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer' }}>
                                        <input
                                            type="radio"
                                            name="rule_type"
                                            value="STANDARD"
                                            checked={ruleForm.rule_type === 'STANDARD'}
                                            onChange={e => setRuleForm({ ...ruleForm, rule_type: e.target.value })}
                                        />
                                        Standard (Logic)
                                    </label>
                                    <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer' }}>
                                        <input
                                            type="radio"
                                            name="rule_type"
                                            value="AI"
                                            checked={ruleForm.rule_type === 'AI'}
                                            onChange={e => setRuleForm({ ...ruleForm, rule_type: e.target.value })}
                                        />
                                        AI Driven
                                    </label>
                                </div>
                            </div>

                            <div style={{ marginBottom: '2rem', padding: '1rem', background: 'rgba(0,0,0,0.2)', borderRadius: '8px' }}>
                                <h4 style={{ marginTop: 0, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                    <Zap size={16} color="#fbbf24" /> Conditions
                                </h4>
                                {ruleForm.rule_type === 'STANDARD' ? (
                                    <RuleBuilder
                                        condition={ruleForm.conditions}
                                        onChange={newConditions => setRuleForm({ ...ruleForm, conditions: newConditions })}
                                    />
                                ) : (
                                    <div>
                                        <label style={{ display: 'block', marginBottom: '0.5rem' }}>AI Prompt</label>
                                        <textarea
                                            className="input-field"
                                            value={ruleForm.ai_prompt}
                                            onChange={e => setRuleForm({ ...ruleForm, ai_prompt: e.target.value })}
                                            rows={4}
                                            placeholder="e.g. If the job description mentions both a hotel and a restaurant..."
                                        />
                                        <p style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
                                            Describe the criteria for this rule in plain English. The AI will evaluate each row against this prompt.
                                        </p>
                                    </div>
                                )}
                            </div>

                            <div style={{ marginBottom: '2rem' }}>
                                <h4 style={{ marginTop: 0 }}>Action</h4>
                                <ActionBuilder
                                    action={ruleForm.action}
                                    onChange={newAction => setRuleForm({ ...ruleForm, action: newAction })}
                                />
                            </div>

                            <div style={{ display: 'flex', gap: '1rem', justifyContent: 'flex-end' }}>
                                <button type="button" className="btn" style={{ background: '#64748b' }} onClick={() => { setRuleFormError(''); setShowModal(false); }}>Cancel</button>
                                <button type="submit" className="btn">Save Rule</button>
                            </div>
                        </form>
                    </div>
                </div>
            )}

            {/* Group Modal */}
            {showGroupModal && (
                <div style={{
                    position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
                    background: 'rgba(0,0,0,0.7)', display: 'flex', justifyContent: 'center', alignItems: 'center', zIndex: 1000
                }}>
                    <div className="glass-panel" style={{ width: '500px', background: '#1e293b' }}>
                        <h2>{editingGroup ? 'Edit Rule Group' : 'New Rule Group'}</h2>
                        
                        {groupFormError && (
                            <div style={{
                                padding: '0.75rem 1rem',
                                marginBottom: '1rem',
                                background: 'rgba(239, 68, 68, 0.15)',
                                border: '1px solid rgba(239, 68, 68, 0.5)',
                                borderRadius: '8px',
                                color: '#fca5a5',
                                fontSize: '0.9rem',
                                display: 'flex',
                                alignItems: 'center',
                                gap: '0.5rem'
                            }}>
                                <span style={{ fontWeight: 'bold' }}>⚠️</span>
                                {groupFormError}
                            </div>
                        )}
                        
                        <form onSubmit={handleSaveGroup}>
                            <div style={{ marginBottom: '1rem' }}>
                                <label style={{ display: 'block', marginBottom: '0.5rem' }}>Name</label>
                                <input className="input-field" value={newGroup.name} onChange={e => setNewGroup({ ...newGroup, name: e.target.value })} required />
                            </div>
                            <div style={{ marginBottom: '1rem' }}>
                                <label style={{ display: 'block', marginBottom: '0.5rem' }}>Description <span style={{ color: '#ef4444' }}>*</span></label>
                                <textarea className="input-field" value={newGroup.description} onChange={e => setNewGroup({ ...newGroup, description: e.target.value })} required />
                            </div>

                            {/* Multi-client selector (only for new groups) */}
                            {!editingGroup && clients.length > 1 && (
                                <div style={{ marginBottom: '1rem', padding: '0.75rem', background: 'rgba(59, 130, 246, 0.1)', borderRadius: '8px', border: '1px solid rgba(59, 130, 246, 0.3)' }}>
                                    <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 'bold' }}>
                                        <Building2 size={16} style={{ marginRight: '0.5rem' }} />
                                        Apply to Clients
                                    </label>
                                    <p style={{ fontSize: '0.8rem', color: '#94a3b8', marginTop: 0, marginBottom: '0.5rem' }}>
                                        Select clients to create this rule group for. A separate copy will be created for each client.
                                    </p>
                                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', maxHeight: '150px', overflowY: 'auto' }}>
                                        {clients.map(client => (
                                            <label key={client.id} style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer' }}>
                                                <input
                                                    type="checkbox"
                                                    checked={newGroup.selectedClients.includes(client.id)}
                                                    onChange={(e) => {
                                                        if (e.target.checked) {
                                                            setNewGroup({ ...newGroup, selectedClients: [...newGroup.selectedClients, client.id] });
                                                        } else {
                                                            setNewGroup({ ...newGroup, selectedClients: newGroup.selectedClients.filter(id => id !== client.id) });
                                                        }
                                                    }}
                                                />
                                                {client.name}
                                            </label>
                                        ))}
                                    </div>
                                </div>
                            )}

                            {/* Admin-only Global Checkbox */}
                            {isAdmin && (
                                <div style={{ marginBottom: '1rem' }}>
                                    <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', cursor: 'pointer' }}>
                                        <input
                                            type="checkbox"
                                            checked={newGroup.is_global}
                                            onChange={e => setNewGroup({ ...newGroup, is_global: e.target.checked })}
                                        />
                                        <Globe size={16} color="#a78bfa" />
                                        Is Global (Available to all clients)
                                    </label>
                                </div>
                            )}

                            {/* Non-admin: Request Global button (only when editing and not already global) */}
                            {!isAdmin && editingGroup && !editingGroup.is_global && (
                                <div style={{ marginBottom: '1rem', padding: '0.75rem', background: 'rgba(167, 139, 250, 0.1)', borderRadius: '8px' }}>
                                    <p style={{ margin: '0 0 0.5rem 0', fontSize: '0.9rem', color: '#94a3b8' }}>
                                        Want this rule group available to all clients?
                                    </p>
                                    <button
                                        type="button"
                                        className="btn"
                                        style={{ background: '#7c3aed' }}
                                        onClick={() => handleRequestGlobal(editingGroup.id)}
                                    >
                                        <Globe size={16} style={{ marginRight: '0.5rem' }} />
                                        Request Global Status
                                    </button>
                                </div>
                            )}

                            {/* Client-based Sharing (only when editing) */}
                            {editingGroup && !newGroup.is_global && (
                                <div style={{ marginBottom: '1rem', padding: '0.75rem', background: 'rgba(96, 165, 250, 0.1)', borderRadius: '8px' }}>
                                    <label style={{ display: 'block', marginBottom: '0.5rem' }}>
                                        <Share2 size={16} style={{ marginRight: '0.5rem' }} />
                                        Share with Another Client
                                    </label>
                                    <div style={{ display: 'flex', gap: '0.5rem' }}>
                                        <select
                                            className="input-field"
                                            value={newGroup.shareClientId}
                                            onChange={e => setNewGroup({ ...newGroup, shareClientId: e.target.value })}
                                            style={{ flex: 1 }}
                                        >
                                            <option value="">-- Select Client --</option>
                                            {allClientsForSharing.filter(c => c.id !== editingGroup.client).map(client => (
                                                <option key={client.id} value={client.id}>{client.name}</option>
                                            ))}
                                        </select>
                                        <button
                                            type="button"
                                            className="btn"
                                            style={{ background: '#60a5fa' }}
                                            onClick={() => handleShareInvite(editingGroup.id, newGroup.shareClientId)}
                                            disabled={!newGroup.shareClientId}
                                        >
                                            Send Invite
                                        </button>
                                    </div>
                                    <p style={{ fontSize: '0.8rem', color: '#94a3b8', marginTop: '0.5rem' }}>
                                        This will create a copy of this rule group for the selected client.
                                    </p>
                                </div>
                            )}

                            <div style={{ display: 'flex', gap: '1rem', justifyContent: 'flex-end' }}>
                                <button type="button" className="btn" style={{ background: '#64748b' }} onClick={() => { setGroupFormError(''); setShowGroupModal(false); }}>Cancel</button>
                                <button type="submit" className="btn">Save Group</button>
                            </div>
                        </form>
                    </div>
                </div>
            )}
        </div>
    );
};

export default RuleConfig;
