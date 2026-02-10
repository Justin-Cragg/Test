import React, { useState, useEffect, useCallback } from 'react';
import { users } from '../../api';
import Button from '../../components/Button';
import FormInput, { validators } from '../../components/FormInput';
import AdminPanel from '../../components/AdminPanel';
import AdminTable from '../../components/AdminTable';
import { SkeletonTable, SkeletonForm } from '../../components/Skeleton';
import { useToast } from '../../context/ToastContext';
import Tooltip from '../../components/Tooltip';
import ClientAssignmentModal from '../../components/ClientAssignmentModal';
import { Users, AlertCircle, Search, ChevronLeft, ChevronRight, Briefcase } from 'lucide-react';

const UserManagement = () => {
    const [userList, setUserList] = useState([]);
    const [formData, setFormData] = useState({ username: '', email: '', password: '', is_staff: false });
    const [editingId, setEditingId] = useState(null);
    const [loading, setLoading] = useState(true);
    const [submitting, setSubmitting] = useState(false);

    // Pagination & Search State
    const [currentPage, setCurrentPage] = useState(1);
    const [totalPages, setTotalPages] = useState(1);
    const [totalCount, setTotalCount] = useState(0);
    const [searchQuery, setSearchQuery] = useState('');
    const [debouncedSearch, setDebouncedSearch] = useState('');

    // Client Management State
    const [isClientModalOpen, setIsClientModalOpen] = useState(false);
    const [selectedUserForClients, setSelectedUserForClients] = useState(null);

    const toast = useToast();

    // Debounce search input
    useEffect(() => {
        const timer = setTimeout(() => {
            setDebouncedSearch(searchQuery);
            setCurrentPage(1); // Reset to first page on search
        }, 500);
        return () => clearTimeout(timer);
    }, [searchQuery]);

    const loadUsers = useCallback(async (page = 1, search = '') => {
        setLoading(true);
        try {
            const params = {
                page,
                search: search || undefined
            };
            const response = await users.list(params);

            // Handle paginated or non-paginated response
            if (response.data.results) {
                setUserList(response.data.results);
                setTotalCount(response.data.count);
                setTotalPages(Math.ceil(response.data.count / 20)); // Assume 20 is page size from backend
            } else {
                setUserList(response.data);
                setTotalCount(response.data.length);
                setTotalPages(1);
            }
        } catch (error) {
            console.error("Error loading users", error);
            toast.error("Unable to load users. Please try refreshing the page.", "Load Failed");
        } finally {
            setLoading(false);
        }
    }, [toast]);

    useEffect(() => {
        loadUsers(currentPage, debouncedSearch);
    }, [currentPage, debouncedSearch, loadUsers]);

    const handleSubmit = async (e) => {
        e.preventDefault();
        setSubmitting(true);

        try {
            if (editingId) {
                await users.update(editingId, formData);
                toast.success(`User "${formData.username}" has been updated successfully.`, "User Updated");
            } else {
                await users.create(formData);
                toast.success(`User "${formData.username}" has been created successfully.`, "User Created");
            }
            setFormData({ username: '', email: '', password: '', is_staff: false });
            setEditingId(null);
            loadUsers(currentPage, debouncedSearch);
        } catch (error) {
            console.error("Error saving user", error);
            const errorMessage = error.response?.data?.username
                ? "Username is already taken. Please choose a different one."
                : error.response?.data?.email
                    ? "Email is already in use. Please use a different email."
                    : "Failed to save user. Please check the form and try again.";
            toast.error(errorMessage, "Save Failed");
        } finally {
            setSubmitting(false);
        }
    };

    const handleEdit = (user) => {
        setFormData({ username: user.username, email: user.email, password: '', is_staff: user.is_staff });
        setEditingId(user.id);
        window.scrollTo({ top: 0, behavior: 'smooth' });
    };

    const handleDelete = async (user) => {
        if (window.confirm(`Are you sure you want to delete user "${user.username}"? This action cannot be undone.`)) {
            try {
                await users.delete(user.id);
                toast.success(`User "${user.username}" has been deleted.`, "User Deleted");
                loadUsers(currentPage, debouncedSearch);
            } catch (error) {
                console.error("Error deleting user", error);
                toast.error("Failed to delete user. The user may have associated data.", "Delete Failed");
            }
        }
    };

    const handleCancel = () => {
        setEditingId(null);
        setFormData({ username: '', email: '', password: '', is_staff: false });
    };

    const handleManageClients = (user) => {
        setSelectedUserForClients(user);
        setIsClientModalOpen(true);
    };

    const handleSaveClients = async (userId, clientIds) => {
        try {
            await users.update(userId, { assigned_clients: clientIds });
            toast.success("Client assignments updated successfully.", "Success");
            loadUsers(currentPage, debouncedSearch);
        } catch (error) {
            console.error("Error updating clients", error);
            toast.error("Failed to update client assignments.", "Error");
            throw error; // Rethrow so modal can handle it
        }
    };

    return (
        <div style={{ padding: '2rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '2rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                    <Users size={28} style={{ color: 'var(--primary-color)' }} aria-hidden="true" />
                    <h1 style={{ fontSize: '1.875rem', fontWeight: '700', margin: 0 }}>User Management</h1>
                </div>

                <div style={{ position: 'relative', width: '300px' }}>
                    <Search size={18} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'rgba(255,255,255,0.4)' }} />
                    <input
                        type="text"
                        placeholder="Search users..."
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        style={{
                            width: '100%',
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

            <AdminPanel title={editingId ? "Edit User" : "Create New User"} className="mb-8">
                {loading && !userList.length ? (
                    <SkeletonForm fields={4} />
                ) : (
                    <form onSubmit={handleSubmit}>
                        <div style={{
                            display: 'grid',
                            gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))',
                            gap: '1.5rem',
                            marginBottom: '1.5rem'
                        }}>
                            <FormInput
                                type="text"
                                placeholder="Enter username"
                                value={formData.username}
                                onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                                label="Username"
                                required
                                validate={validators.compose(
                                    validators.required('Username is required'),
                                    validators.minLength(3, 'Username must be at least 3 characters')
                                )}
                                helperText="Unique identifier for login"
                                showValidIcon
                            />
                            <FormInput
                                type="email"
                                placeholder="Enter email address"
                                value={formData.email}
                                onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                                label="Email"
                                required
                                validate={validators.compose(
                                    validators.required('Email is required'),
                                    validators.email()
                                )}
                                helperText="Used for notifications and password recovery"
                                showValidIcon
                            />
                            <FormInput
                                type="password"
                                placeholder={editingId ? "Leave blank to keep current" : "Enter password"}
                                value={formData.password}
                                onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                                label="Password"
                                required={!editingId}
                                validate={!editingId ? validators.minLength(8, 'Password must be at least 8 characters') : undefined}
                                helperText={editingId ? "Leave blank to keep existing password" : "Minimum 8 characters"}
                            />
                            <div>
                                <label style={{
                                    display: 'flex',
                                    alignItems: 'center',
                                    marginTop: '2rem',
                                    cursor: 'pointer',
                                    fontWeight: '500',
                                    gap: '0.5rem',
                                }}>
                                    <input
                                        type="checkbox"
                                        checked={formData.is_staff}
                                        onChange={(e) => setFormData({ ...formData, is_staff: e.target.checked })}
                                        style={{ width: '1rem', height: '1rem', cursor: 'pointer' }}
                                    />
                                    Is Admin
                                    <Tooltip content="Admins can manage users, clients, and approve cleansing runs" position="right">
                                        <span style={{ color: '#64748b', cursor: 'help' }}>ⓘ</span>
                                    </Tooltip>
                                </label>
                            </div>
                        </div>
                        <div style={{ display: 'flex', gap: '0.75rem' }}>
                            <Button
                                type="submit"
                                variant="primary"
                                loading={submitting}
                            >
                                {editingId ? "Update User" : "Create User"}
                            </Button>
                            {editingId && (
                                <Button
                                    type="button"
                                    onClick={handleCancel}
                                    variant="outline"
                                >
                                    Cancel
                                </Button>
                            )}
                        </div>
                    </form>
                )}
            </AdminPanel>

            {loading && !userList.length ? (
                <SkeletonTable rows={5} columns={5} columnHeaders={['Username', 'Email', 'Role', 'Clients', 'Actions']} />
            ) : userList.length === 0 ? (
                <div className="empty-state glass-panel">
                    <Users size={48} className="empty-state-icon" aria-hidden="true" />
                    <div className="empty-state-title">{searchQuery ? "No Results Found" : "No Users Yet"}</div>
                    <p className="empty-state-text">
                        {searchQuery ? `No users match "${searchQuery}"` : "Create your first user using the form above."}
                    </p>
                    {searchQuery && (
                        <Button variant="outline" onClick={() => setSearchQuery('')}>Clear Search</Button>
                    )}
                </div>
            ) : (
                <>
                    <AdminTable
                        columns={['Username', 'Email', 'Role', 'Clients', 'Actions']}
                        data={userList}
                        renderRow={(user) => (
                            <tr key={user.id}>
                                <td style={{ fontWeight: 500 }}>{user.username}</td>
                                <td>{user.email}</td>
                                <td>
                                    <span className={`status-badge ${user.is_staff ? 'status-badge--admin' : 'status-badge--user'}`}>
                                        {user.is_staff ? 'Admin' : 'User'}
                                    </span>
                                </td>
                                <td>
                                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                        <Briefcase size={14} style={{ color: 'rgba(255,255,255,0.4)' }} />
                                        <span>{user.assigned_clients?.length || 0} clients</span>
                                    </div>
                                </td>
                                <td>
                                    <div style={{ display: 'flex', gap: '0.5rem' }}>
                                        <Button
                                            onClick={() => handleManageClients(user)}
                                            variant="action"
                                        >
                                            Clients
                                        </Button>
                                        <Button
                                            onClick={() => handleEdit(user)}
                                            variant="action"
                                        >
                                            Edit
                                        </Button>
                                        <Button
                                            onClick={() => handleDelete(user)}
                                            variant="action-danger"
                                        >
                                            Delete
                                        </Button>
                                    </div>
                                </td>
                            </tr>
                        )}
                    />

                    {/* Pagination Controls */}
                    {totalPages > 1 && (
                        <div style={{
                            display: 'flex',
                            justifyContent: 'space-between',
                            alignItems: 'center',
                            marginTop: '1.5rem',
                            padding: '0 0.5rem'
                        }}>
                            <div style={{ color: 'rgba(255,255,255,0.5)', fontSize: '0.875rem' }}>
                                Showing {userList.length} of {totalCount} users
                            </div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                                <Button
                                    variant="outline"
                                    disabled={currentPage === 1}
                                    onClick={() => setCurrentPage(prev => prev - 1)}
                                    style={{ padding: '0.5rem' }}
                                >
                                    <ChevronLeft size={18} />
                                </Button>
                                <span style={{ fontWeight: '500' }}>Page {currentPage} of {totalPages}</span>
                                <Button
                                    variant="outline"
                                    disabled={currentPage === totalPages}
                                    onClick={() => setCurrentPage(prev => prev + 1)}
                                    style={{ padding: '0.5rem' }}
                                >
                                    <ChevronRight size={18} />
                                </Button>
                            </div>
                        </div>
                    )}
                </>
            )}

            <ClientAssignmentModal
                isOpen={isClientModalOpen}
                onClose={() => setIsClientModalOpen(false)}
                user={selectedUserForClients}
                onSave={handleSaveClients}
            />
        </div>
    );
};

export default UserManagement;
