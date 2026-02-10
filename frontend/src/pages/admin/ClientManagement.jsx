import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { clients } from '../../api';
import Button from '../../components/Button';
import FormInput from '../../components/FormInput';
import AdminPanel from '../../components/AdminPanel';

const ClientManagement = () => {
    const [clientList, setClientList] = useState([]);
    const [newClientName, setNewClientName] = useState('');
    const [error, setError] = useState(null);

    useEffect(() => {
        loadClients();
    }, []);

    const loadClients = async () => {
        try {
            const response = await clients.list();
            setClientList(response.data);
        } catch (error) {
            console.error("Error loading clients", error);
            setError("Failed to load clients.");
        }
    };

    const handleCreate = async (e) => {
        e.preventDefault();
        setError(null);
        try {
            await clients.create({ name: newClientName });
            setNewClientName('');
            loadClients();
        } catch (error) {
            console.error("Error creating client", error);
            setError("Failed to create client. Name might be duplicate.");
        }
    };

    const handleDelete = async (id) => {
        if (window.confirm("Are you sure? This will delete all associated data.")) {
            try {
                await clients.delete(id);
                loadClients();
            } catch (error) {
                console.error("Error deleting client", error);
                setError("Failed to delete client.");
            }
        }
    };

    return (
        <div style={{ padding: '2rem' }}>
            <h1 style={{ fontSize: '1.875rem', fontWeight: '700', marginBottom: '2rem' }}>Client Management</h1>
            
            {error && (
                <div style={{ 
                    background: 'rgba(239, 68, 68, 0.1)', 
                    border: '1px solid rgba(239, 68, 68, 0.3)',
                    color: '#fca5a5', 
                    padding: '0.75rem', 
                    marginBottom: '1.5rem', 
                    borderRadius: '0.5rem' 
                }}>
                    {error}
                </div>
            )}

            <AdminPanel title="Create New Client" className="mb-8">
                <form onSubmit={handleCreate} style={{ display: 'flex', gap: '1rem', alignItems: 'flex-end' }}>
                    <div style={{ flex: 1 }}>
                        <FormInput
                            type="text"
                            placeholder="New Client Name"
                            value={newClientName}
                            onChange={(e) => setNewClientName(e.target.value)}
                            label="Client Name"
                            required
                        />
                    </div>
                    <Button type="submit" variant="success">
                        Create Client
                    </Button>
                </form>
            </AdminPanel>

            <div style={{ 
                display: 'grid', 
                gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', 
                gap: '1.5rem',
                marginTop: '1rem'
            }}>
                {clientList.map(client => (
                    <div key={client.id} className="glass-panel" style={{ padding: '1.5rem' }}>
                        <h2 style={{ fontSize: '1.25rem', fontWeight: '600', marginBottom: '1rem' }}>
                            {client.name}
                        </h2>
                        <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '1.5rem' }}>
                            <Link 
                                to={`/admin/clients/${client.id}`} 
                                style={{ 
                                    color: 'var(--primary-color)', 
                                    textDecoration: 'none',
                                    fontWeight: '500',
                                    transition: 'opacity 0.2s'
                                }}
                                onMouseOver={(e) => e.target.style.opacity = '0.8'}
                                onMouseOut={(e) => e.target.style.opacity = '1'}
                            >
                                Manage Details →
                            </Link>
                            <Button 
                                onClick={() => handleDelete(client.id)} 
                                variant="action-danger"
                            >
                                Delete
                            </Button>
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
};

export default ClientManagement;
