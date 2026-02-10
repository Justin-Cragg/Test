import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { clients, schemes, users } from '../../api';
import Button from '../../components/Button';
import FormInput from '../../components/FormInput';
import AdminPanel from '../../components/AdminPanel';

const ClientDetail = () => {
    const { id } = useParams();
    const [client, setClient] = useState(null);
    const [allUsers, setAllUsers] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    // Scheme Form
    const [newScheme, setNewScheme] = useState({ scheme_id: '', name: '', grouping: '' });

    // User Assignment
    const [selectedUserId, setSelectedUserId] = useState('');

    useEffect(() => {
        loadData();
    }, [id]);

    const loadData = async () => {
        setLoading(true);
        try {
            const [clientRes, usersRes] = await Promise.all([
                clients.get(id),
                users.list()
            ]);
            setClient(clientRes.data);
            // Handle paginated or non-paginated response
            const usersData = usersRes.data.results || usersRes.data;
            setAllUsers(Array.isArray(usersData) ? usersData : []);
        } catch (error) {
            console.error("Error loading data", error);
            setError("Failed to load client details.");
        } finally {
            setLoading(false);
        }
    };

    const handleAddScheme = async (e) => {
        e.preventDefault();
        try {
            await schemes.create({ ...newScheme, client: id });
            setNewScheme({ scheme_id: '', name: '', grouping: '' });
            // Reload client to get updated schemes
            const res = await clients.get(id);
            setClient(res.data);
        } catch (error) {
            console.error("Error adding scheme", error);
            alert("Failed to add scheme.");
        }
    };

    const handleDeleteScheme = async (schemeId) => {
        if (window.confirm("Delete this scheme?")) {
            try {
                await schemes.delete(schemeId);
                const res = await clients.get(id);
                setClient(res.data);
            } catch (error) {
                console.error("Error deleting scheme", error);
            }
        }
    };

    const handleAssignUser = async (e) => {
        e.preventDefault();
        if (!selectedUserId) return;
        try {
            const updatedUsers = [...client.users, parseInt(selectedUserId)];
            await clients.update(id, { users: updatedUsers });
            setSelectedUserId('');
            const res = await clients.get(id);
            setClient(res.data);
        } catch (error) {
            console.error("Error assigning user", error);
            alert("Failed to assign user.");
        }
    };

    const handleRemoveUser = async (userId) => {
        if (window.confirm("Remove user from client?")) {
            try {
                const updatedUsers = client.users.filter(uid => uid !== userId);
                await clients.update(id, { users: updatedUsers });
                const res = await clients.get(id);
                setClient(res.data);
            } catch (error) {
                console.error("Error removing user", error);
            }
        }
    };

    if (loading) return <div style={{ padding: '2rem', color: 'var(--text-color)' }}>Loading...</div>;
    if (error) return <div style={{ padding: '2rem', color: '#ef4444' }}>{error}</div>;
    if (!client) return <div style={{ padding: '2rem', color: 'var(--text-color)' }}>Client not found</div>;

    // Filter users who are not already assigned
    const availableUsers = allUsers.filter(u => !client.users.includes(u.id));
    const assignedUsersDetails = allUsers.filter(u => client.users.includes(u.id));

    return (
        <div style={{ padding: '2rem' }}>
            <Link
                to="/admin/clients"
                style={{
                    color: 'var(--primary-color)',
                    textDecoration: 'none',
                    marginBottom: '1rem',
                    display: 'inline-block',
                    fontWeight: '500'
                }}
                onMouseOver={(e) => e.target.style.textDecoration = 'underline'}
                onMouseOut={(e) => e.target.style.textDecoration = 'none'}
            >
                ← Back to Clients
            </Link>
            <h1 style={{ fontSize: '1.875rem', fontWeight: '700', marginBottom: '2rem' }}>{client.name}</h1>

            <div style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))',
                gap: '2rem'
            }}>
                {/* Schemes Section */}
                <div>
                    <h2 style={{ fontSize: '1.25rem', fontWeight: '600', marginBottom: '1rem' }}>Schemes</h2>
                    <AdminPanel title="Add New Scheme">
                        <form onSubmit={handleAddScheme}>
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', marginBottom: '1.5rem' }}>
                                <FormInput
                                    type="text"
                                    placeholder="Scheme ID"
                                    value={newScheme.scheme_id}
                                    onChange={(e) => setNewScheme({ ...newScheme, scheme_id: e.target.value })}
                                    label="Scheme ID"
                                    required
                                />
                                <FormInput
                                    type="text"
                                    placeholder="Scheme Name"
                                    value={newScheme.name}
                                    onChange={(e) => setNewScheme({ ...newScheme, name: e.target.value })}
                                    label="Scheme Name"
                                    required
                                />
                                <FormInput
                                    type="text"
                                    placeholder="Grouping (Optional)"
                                    value={newScheme.grouping}
                                    onChange={(e) => setNewScheme({ ...newScheme, grouping: e.target.value })}
                                    label="Grouping"
                                />
                            </div>
                            <Button type="submit" variant="primary">Add Scheme</Button>
                        </form>
                    </AdminPanel>

                    <div style={{ marginTop: '1.5rem' }}>
                        <ul className="glass-panel" style={{
                            listStyle: 'none',
                            padding: '0',
                            margin: '0'
                        }}>
                            {client.schemes.map((scheme, index) => (
                                <li
                                    key={scheme.id}
                                    style={{
                                        padding: '1rem',
                                        display: 'flex',
                                        justifyContent: 'space-between',
                                        alignItems: 'center',
                                        borderBottom: index < client.schemes.length - 1 ? '1px solid var(--glass-border)' : 'none'
                                    }}
                                >
                                    <div>
                                        <span style={{ fontWeight: '600' }}>{scheme.scheme_id}</span> - {scheme.name}
                                        {scheme.grouping && (
                                            <span style={{ color: 'rgba(255, 255, 255, 0.5)', fontSize: '0.875rem', marginLeft: '0.5rem' }}>
                                                ({scheme.grouping})
                                            </span>
                                        )}
                                    </div>
                                    <Button
                                        onClick={() => handleDeleteScheme(scheme.id)}
                                        variant="action-danger"
                                    >
                                        Delete
                                    </Button>
                                </li>
                            ))}
                            {client.schemes.length === 0 && (
                                <li style={{ padding: '1rem', color: 'rgba(255, 255, 255, 0.5)', textAlign: 'center' }}>
                                    No schemes added.
                                </li>
                            )}
                        </ul>
                    </div>
                </div>

                {/* Users Section */}
                <div>
                    <h2 style={{ fontSize: '1.25rem', fontWeight: '600', marginBottom: '1rem' }}>Assigned Users</h2>
                    <AdminPanel title="Assign User">
                        <form onSubmit={handleAssignUser} style={{ display: 'flex', gap: '1rem', alignItems: 'flex-end' }}>
                            <div style={{ flex: 1 }}>
                                <label style={{
                                    display: 'block',
                                    marginBottom: '0.5rem',
                                    fontWeight: '500',
                                    color: 'var(--text-color)'
                                }}>
                                    Select User
                                </label>
                                <select
                                    value={selectedUserId}
                                    onChange={(e) => setSelectedUserId(e.target.value)}
                                    className="input-field"
                                    required
                                >
                                    <option value="">Select User to Assign</option>
                                    {availableUsers.map(u => (
                                        <option key={u.id} value={u.id}>{u.username} ({u.email})</option>
                                    ))}
                                </select>
                            </div>
                            <Button type="submit" variant="success">Assign</Button>
                        </form>
                    </AdminPanel>

                    <div style={{ marginTop: '1.5rem' }}>
                        <ul className="glass-panel" style={{
                            listStyle: 'none',
                            padding: '0',
                            margin: '0'
                        }}>
                            {assignedUsersDetails.map((u, index) => (
                                <li
                                    key={u.id}
                                    style={{
                                        padding: '1rem',
                                        display: 'flex',
                                        justifyContent: 'space-between',
                                        alignItems: 'center',
                                        borderBottom: index < assignedUsersDetails.length - 1 ? '1px solid var(--glass-border)' : 'none'
                                    }}
                                >
                                    <span>{u.username} ({u.email})</span>
                                    <Button
                                        onClick={() => handleRemoveUser(u.id)}
                                        variant="action-danger"
                                    >
                                        Remove
                                    </Button>
                                </li>
                            ))}
                            {assignedUsersDetails.length === 0 && (
                                <li style={{ padding: '1rem', color: 'rgba(255, 255, 255, 0.5)', textAlign: 'center' }}>
                                    No users assigned.
                                </li>
                            )}
                        </ul>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default ClientDetail;
