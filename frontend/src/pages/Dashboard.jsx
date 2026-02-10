import React, { useEffect, useState } from 'react';
import { useClient } from '../context/ClientContext';
import api from '../api';
import { useNavigate } from 'react-router-dom';
import { Building2, ArrowRight, AlertCircle } from 'lucide-react';
import { SkeletonClientGrid } from '../components/Skeleton';

const Dashboard = () => {
    const [clients, setClients] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const navigate = useNavigate();
    const { updateClient } = useClient();

    useEffect(() => {
        const fetchClients = async () => {
            try {
                const response = await api.get('/clients/');
                setClients(response.data);
                setError(null);
            } catch (error) {
                console.error("Failed to fetch clients", error);
                setError("Failed to load clients. Please try again.");
            } finally {
                setLoading(false);
            }
        };
        fetchClients();
    }, []);

    const handleSelectClient = (clientId) => {
        // Store selected client in context
        updateClient(clientId);
        navigate('/cleanse');
    };

    return (
        <div>
            <h1 style={{ fontSize: '2rem', marginBottom: '0.5rem' }}>Welcome Back</h1>
            <p style={{ color: '#94a3b8', marginBottom: '2rem' }}>Select a corporate client to manage.</p>

            {error && (
                <div
                    style={{
                        background: 'rgba(239, 68, 68, 0.1)',
                        border: '1px solid rgba(239, 68, 68, 0.3)',
                        color: '#fca5a5',
                        padding: '1rem',
                        marginBottom: '1.5rem',
                        borderRadius: '0.5rem',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.5rem',
                    }}
                    role="alert"
                >
                    <AlertCircle size={18} aria-hidden="true" />
                    {error}
                </div>
            )}

            {loading ? (
                <SkeletonClientGrid count={4} />
            ) : (
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '1.5rem' }}>
                    {clients.map(client => (
                        <div
                            key={client.id}
                            className="glass-panel card-hover"
                            style={{ padding: '1.5rem', display: 'flex', flexDirection: 'column' }}
                        >
                            <div style={{ display: 'flex', alignItems: 'center', marginBottom: '1rem' }}>
                                <div style={{
                                    background: 'rgba(59, 130, 246, 0.1)',
                                    padding: '0.75rem',
                                    borderRadius: '0.5rem',
                                    color: 'var(--primary-color)',
                                    marginRight: '1rem'
                                }}>
                                    <Building2 size={24} aria-hidden="true" />
                                </div>
                                <div>
                                    <h3 style={{ margin: 0, fontSize: '1.125rem' }}>{client.name}</h3>
                                    <span style={{ fontSize: '0.875rem', color: '#94a3b8' }}>Corporate Client</span>
                                </div>
                            </div>

                            <div style={{ marginTop: 'auto', display: 'flex', gap: '0.5rem' }}>
                                <button
                                    className="btn"
                                    style={{ flex: 1, display: 'flex', justifyContent: 'center', alignItems: 'center' }}
                                    onClick={() => handleSelectClient(client.id)}
                                >
                                    Manage Data <ArrowRight size={16} style={{ marginLeft: '0.5rem' }} aria-hidden="true" />
                                </button>
                            </div>
                        </div>
                    ))}

                    {clients.length === 0 && !loading && (
                        <div className="empty-state" style={{ gridColumn: '1 / -1' }}>
                            <Building2 size={48} className="empty-state-icon" aria-hidden="true" />
                            <div className="empty-state-title">No Clients Assigned</div>
                            <p className="empty-state-text">
                                You don't have any clients assigned to your account yet. Please contact an administrator to get access.
                            </p>
                        </div>
                    )}
                </div>
            )}
        </div>
    );
};

export default Dashboard;
