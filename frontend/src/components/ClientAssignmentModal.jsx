import React, { useState, useEffect } from 'react';
import { clients } from '../api';
import Button from './Button';
import FormInput from './FormInput';
import { Search, X, Check, Loader2 } from 'lucide-react';

const ClientAssignmentModal = ({ isOpen, onClose, user, onSave }) => {
    const [allClients, setAllClients] = useState([]);
    const [searchQuery, setSearchQuery] = useState('');
    const [selectedClientIds, setSelectedClientIds] = useState([]);
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);

    useEffect(() => {
        if (isOpen && user) {
            loadClients();
            setSelectedClientIds(user.assigned_clients || []);
        }
    }, [isOpen, user]);

    const loadClients = async () => {
        setLoading(true);
        try {
            const response = await clients.forSharing();
            setAllClients(response.data);
        } catch (error) {
            console.error("Error loading clients", error);
        } finally {
            setLoading(false);
        }
    };

    const toggleClient = (clientId) => {
        setSelectedClientIds(prev =>
            prev.includes(clientId)
                ? prev.filter(id => id !== clientId)
                : [...prev, clientId]
        );
    };

    const handleSave = async () => {
        setSaving(true);
        try {
            await onSave(user.id, selectedClientIds);
            onClose();
        } catch (error) {
            console.error("Error saving client assignments", error);
        } finally {
            setSaving(false);
        }
    };

    if (!isOpen) return null;

    const filteredClients = allClients.filter(c =>
        c.name.toLowerCase().includes(searchQuery.toLowerCase())
    );

    return (
        <div className="modal-overlay" onClick={onClose}>
            <div className="modal-content glass-panel" onClick={e => e.stopPropagation()} style={{ maxWidth: '500px', width: '90%' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
                    <h2 style={{ fontSize: '1.5rem', fontWeight: '700', margin: 0 }}>Manage Clients</h2>
                    <button onClick={onClose} className="icon-button">
                        <X size={24} />
                    </button>
                </div>

                <div style={{ marginBottom: '1.5rem' }}>
                    <p style={{ color: 'rgba(255,255,255,0.7)', marginBottom: '1rem' }}>
                        Assign clients to <strong>{user.username}</strong>. They will only be able to see and manage data for these clients.
                    </p>

                    <div style={{ position: 'relative', marginBottom: '1rem' }}>
                        <Search size={18} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'rgba(255,255,255,0.4)' }} />
                        <input
                            type="text"
                            placeholder="Search clients..."
                            value={searchQuery}
                            onChange={(e) => setSearchQuery(e.target.value)}
                            style={{
                                width: '100%',
                                boxSizing: 'border-box',
                                padding: '10px 12px 10px 40px',
                                background: 'rgba(255,255,255,0.05)',
                                border: '1px solid rgba(255,255,255,0.1)',
                                borderRadius: '8px',
                                color: 'white',
                                outline: 'none'
                            }}
                        />
                    </div>
                </div>

                <div style={{
                    maxHeight: '360px',
                    overflowY: 'auto',
                    marginBottom: '1.5rem',
                    padding: '4px',
                    borderRadius: '8px',
                    background: 'rgba(0,0,0,0.2)'
                }}>
                    {loading ? (
                        <div style={{ padding: '2rem', textAlign: 'center' }}>
                            <Loader2 size={24} className="animate-spin" style={{ margin: '0 auto' }} />
                        </div>
                    ) : filteredClients.length === 0 ? (
                        <div style={{ padding: '2rem', textAlign: 'center', color: 'rgba(255,255,255,0.5)' }}>
                            No clients found matching "{searchQuery}"
                        </div>
                    ) : (
                        filteredClients.map(client => {
                            const isSelected = selectedClientIds.includes(client.id);
                            return (
                                <div
                                    key={client.id}
                                    onClick={() => toggleClient(client.id)}
                                    style={{
                                        display: 'flex',
                                        alignItems: 'center',
                                        justifyContent: 'space-between',
                                        padding: '8px 12px',
                                        cursor: 'pointer',
                                        borderRadius: '6px',
                                        transition: 'background 0.2s',
                                        background: isSelected ? 'rgba(59, 130, 246, 0.1)' : 'transparent',
                                        marginBottom: '2px'
                                    }}
                                    onMouseOver={e => e.currentTarget.style.background = isSelected ? 'rgba(59, 130, 246, 0.2)' : 'rgba(255,255,255,0.05)'}
                                    onMouseOut={e => e.currentTarget.style.background = isSelected ? 'rgba(59, 130, 246, 0.1)' : 'transparent'}
                                >
                                    <span style={{ fontWeight: isSelected ? '600' : '400' }}>{client.name}</span>
                                    {isSelected && <Check size={18} style={{ color: 'var(--primary-color)' }} />}
                                </div>
                            );
                        })
                    )}
                </div>

                <div style={{ display: 'flex', gap: '1rem', justifyContent: 'flex-end' }}>
                    <Button variant="outline" onClick={onClose}>Cancel</Button>
                    <Button
                        variant="primary"
                        onClick={handleSave}
                        loading={saving}
                        disabled={loading}
                    >
                        Save Changes
                    </Button>
                </div>
            </div>
            <style jsx>{`
                .modal-overlay {
                    position: fixed;
                    top: 0;
                    left: 0;
                    right: 0;
                    bottom: 0;
                    background: rgba(0, 0, 0, 0.7);
                    backdrop-filter: blur(4px);
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    z-index: 1000;
                }
                .icon-button {
                    background: transparent;
                    border: none;
                    color: white;
                    cursor: pointer;
                    opacity: 0.6;
                    transition: opacity 0.2s;
                }
                .icon-button:hover {
                    opacity: 1;
                }
                .animate-spin {
                    animation: spin 1s linear infinite;
                }
                @keyframes spin {
                    from { transform: rotate(0deg); }
                    to { transform: rotate(360deg); }
                }
            `}</style>
        </div>
    );
};

export default ClientAssignmentModal;
