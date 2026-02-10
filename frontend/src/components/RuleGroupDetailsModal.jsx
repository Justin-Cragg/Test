import React, { useState, useEffect } from 'react';
import { X, Power, Info, Layers, Brain } from 'lucide-react';
import api from '../api';

/**
 * RuleGroupDetailsModal - A modal that displays rule group information
 * and allows users to toggle individual rules on/off before cleansing
 */
const RuleGroupDetailsModal = ({ groupId, onClose, onSave, initialDisabledRuleIds = [] }) => {
    const [group, setGroup] = useState(null);
    const [loading, setLoading] = useState(true);
    const [disabledRuleIds, setDisabledRuleIds] = useState(new Set(initialDisabledRuleIds));

    useEffect(() => {
        fetchGroupDetails();
    }, [groupId]);

    const fetchGroupDetails = async () => {
        setLoading(true);
        try {
            const response = await api.get(`/rules/rule_groups/${groupId}/with_rules/`);
            setGroup(response.data);
        } catch (error) {
            console.error('Failed to fetch rule group details:', error);
        } finally {
            setLoading(false);
        }
    };

    const toggleRule = (ruleId) => {
        const newDisabled = new Set(disabledRuleIds);
        if (newDisabled.has(ruleId)) {
            newDisabled.delete(ruleId);
        } else {
            newDisabled.add(ruleId);
        }
        setDisabledRuleIds(newDisabled);
    };

    const handleSave = () => {
        onSave(Array.from(disabledRuleIds));
        onClose();
    };

    const activeRulesCount = group?.rules ? group.rules.filter(r => r.is_active && !disabledRuleIds.has(r.id)).length : 0;
    const totalActiveRules = group?.rules ? group.rules.filter(r => r.is_active).length : 0;

    return (
        <div
            style={{
                position: 'fixed',
                top: 0,
                left: 0,
                right: 0,
                bottom: 0,
                background: 'rgba(0,0,0,0.8)',
                display: 'flex',
                justifyContent: 'center',
                alignItems: 'center',
                zIndex: 1000,
                padding: '2rem'
            }}
            onClick={onClose}
        >
            <div
                className="glass-panel"
                style={{
                    width: '100%',
                    maxWidth: '700px',
                    maxHeight: '85vh',
                    overflowY: 'auto',
                    background: '#1e293b',
                    position: 'relative'
                }}
                onClick={(e) => e.stopPropagation()}
            >
                {/* Header */}
                <div style={{ 
                    display: 'flex', 
                    justifyContent: 'space-between', 
                    alignItems: 'flex-start',
                    marginBottom: '1.5rem',
                    paddingBottom: '1rem',
                    borderBottom: '1px solid rgba(255,255,255,0.1)'
                }}>
                    <div style={{ flex: 1, paddingRight: '1rem' }}>
                        <h2 style={{ margin: 0, marginBottom: '0.5rem', fontSize: '1.5rem' }}>
                            {loading ? 'Loading...' : group?.name}
                        </h2>
                        {!loading && group?.description && (
                            <p style={{ 
                                margin: 0, 
                                color: '#94a3b8', 
                                fontSize: '0.875rem',
                                lineHeight: '1.5'
                            }}>
                                {group.description}
                            </p>
                        )}
                    </div>
                    <button
                        onClick={onClose}
                        style={{
                            background: 'none',
                            border: 'none',
                            color: '#94a3b8',
                            cursor: 'pointer',
                            padding: '0.25rem',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center'
                        }}
                    >
                        <X size={24} />
                    </button>
                </div>

                {/* Summary Banner */}
                {!loading && group && (
                    <div style={{
                        background: 'rgba(59, 130, 246, 0.1)',
                        border: '1px solid rgba(59, 130, 246, 0.3)',
                        borderRadius: '0.5rem',
                        padding: '0.75rem 1rem',
                        marginBottom: '1.5rem',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.75rem'
                    }}>
                        <Info size={18} style={{ color: '#3b82f6', flexShrink: 0 }} />
                        <div style={{ fontSize: '0.875rem' }}>
                            <strong>{activeRulesCount} of {totalActiveRules}</strong> active rules will be applied
                            {disabledRuleIds.size > 0 && (
                                <span style={{ color: '#94a3b8' }}>
                                    {' '}({disabledRuleIds.size} disabled for this run)
                                </span>
                            )}
                        </div>
                    </div>
                )}

                {/* Rules List */}
                <div>
                    <h3 style={{ 
                        margin: 0, 
                        marginBottom: '1rem', 
                        fontSize: '1rem',
                        color: '#94a3b8' 
                    }}>
                        Rules in this Group
                    </h3>

                    {loading ? (
                        <div style={{ 
                            textAlign: 'center', 
                            padding: '2rem',
                            color: '#94a3b8' 
                        }}>
                            Loading rules...
                        </div>
                    ) : group?.rules && group.rules.length > 0 ? (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                            {group.rules.map((rule) => {
                                const isDisabledByUser = disabledRuleIds.has(rule.id);
                                const isInactive = !rule.is_active;
                                const willBeApplied = !isDisabledByUser && !isInactive;

                                return (
                                    <div
                                        key={rule.id}
                                        style={{
                                            padding: '1rem',
                                            borderRadius: '0.5rem',
                                            border: '1px solid rgba(255,255,255,0.1)',
                                            background: willBeApplied 
                                                ? 'rgba(255,255,255,0.03)' 
                                                : 'rgba(100,116,139,0.1)',
                                            opacity: isInactive ? 0.5 : 1,
                                            display: 'flex',
                                            justifyContent: 'space-between',
                                            alignItems: 'flex-start',
                                            gap: '1rem'
                                        }}
                                    >
                                        <div style={{ flex: 1 }}>
                                            <div style={{ 
                                                display: 'flex', 
                                                alignItems: 'center', 
                                                gap: '0.75rem',
                                                marginBottom: '0.5rem'
                                            }}>
                                                <span style={{ 
                                                    fontWeight: 'bold',
                                                    fontSize: '0.95rem'
                                                }}>
                                                    {rule.name}
                                                </span>
                                                <span style={{
                                                    padding: '0.25rem 0.5rem',
                                                    borderRadius: '0.25rem',
                                                    background: rule.rule_type === 'AI' 
                                                        ? 'rgba(139, 92, 246, 0.2)' 
                                                        : 'rgba(59, 130, 246, 0.2)',
                                                    color: rule.rule_type === 'AI' ? '#a78bfa' : '#60a5fa',
                                                    fontSize: '0.7rem',
                                                    display: 'inline-flex',
                                                    alignItems: 'center',
                                                    gap: '0.25rem'
                                                }}>
                                                    {rule.rule_type === 'AI' ? <Brain size={10} /> : <Layers size={10} />}
                                                    {rule.rule_type}
                                                </span>
                                                {isInactive && (
                                                    <span style={{
                                                        padding: '0.25rem 0.5rem',
                                                        borderRadius: '0.25rem',
                                                        background: 'rgba(100, 116, 139, 0.3)',
                                                        color: '#94a3b8',
                                                        fontSize: '0.7rem'
                                                    }}>
                                                        Inactive
                                                    </span>
                                                )}
                                            </div>

                                            {rule.description && (
                                                <p style={{ 
                                                    margin: 0,
                                                    fontSize: '0.8rem',
                                                    color: '#94a3b8',
                                                    lineHeight: '1.4'
                                                }}>
                                                    {rule.description}
                                                </p>
                                            )}

                                            <div style={{ 
                                                marginTop: '0.5rem',
                                                fontSize: '0.75rem',
                                                color: '#64748b'
                                            }}>
                                                Action: <span style={{ textTransform: 'capitalize' }}>
                                                    {rule.action?.type || 'N/A'}
                                                </span>
                                                {rule.action?.type === 'highlight' && rule.action?.color && (
                                                    <>
                                                        {' - '}
                                                        <span style={{
                                                            display: 'inline-block',
                                                            width: '10px',
                                                            height: '10px',
                                                            borderRadius: '50%',
                                                            background: rule.action.color,
                                                            marginLeft: '4px',
                                                            verticalAlign: 'middle'
                                                        }} />
                                                    </>
                                                )}
                                            </div>
                                        </div>

                                        {/* Toggle Button */}
                                        <button
                                            onClick={() => toggleRule(rule.id)}
                                            disabled={isInactive}
                                            style={{
                                                background: 'none',
                                                border: 'none',
                                                cursor: isInactive ? 'not-allowed' : 'pointer',
                                                padding: '0.5rem',
                                                display: 'flex',
                                                flexDirection: 'column',
                                                alignItems: 'center',
                                                gap: '0.25rem',
                                                opacity: isInactive ? 0.3 : 1
                                            }}
                                            title={isInactive ? 'Rule is inactive' : willBeApplied ? 'Disable for this run' : 'Enable for this run'}
                                        >
                                            <Power 
                                                size={20} 
                                                style={{ 
                                                    color: willBeApplied ? '#4ade80' : '#94a3b8'
                                                }} 
                                            />
                                            <span style={{ 
                                                fontSize: '0.7rem',
                                                color: willBeApplied ? '#4ade80' : '#94a3b8'
                                            }}>
                                                {willBeApplied ? 'On' : 'Off'}
                                            </span>
                                        </button>
                                    </div>
                                );
                            })}
                        </div>
                    ) : (
                        <div style={{ 
                            textAlign: 'center', 
                            padding: '2rem',
                            color: '#94a3b8' 
                        }}>
                            No rules found in this group.
                        </div>
                    )}
                </div>

                {/* Footer */}
                <div style={{ 
                    marginTop: '2rem',
                    paddingTop: '1rem',
                    borderTop: '1px solid rgba(255,255,255,0.1)',
                    display: 'flex',
                    gap: '1rem',
                    justifyContent: 'flex-end'
                }}>
                    <button
                        className="btn"
                        onClick={onClose}
                        style={{ background: '#64748b' }}
                    >
                        Cancel
                    </button>
                    <button
                        className="btn"
                        onClick={handleSave}
                        disabled={loading}
                    >
                        Apply Selection
                    </button>
                </div>
            </div>
        </div>
    );
};

export default RuleGroupDetailsModal;