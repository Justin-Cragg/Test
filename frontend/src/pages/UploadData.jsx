import React, { useState, useEffect } from 'react';
import api from '../api';
import { Upload, CheckCircle, AlertCircle, Download, Loader2 } from 'lucide-react';
import { useToast } from '../context/ToastContext';
import DropZone from '../components/DropZone';
import Tooltip, { HelpText } from '../components/Tooltip';
import Button from '../components/Button';
import { Skeleton } from '../components/Skeleton';

const UploadData = () => {
    const [file, setFile] = useState(null);
    const [type, setType] = useState('job');
    const [status, setStatus] = useState('idle'); // idle, uploading, uploaded, error
    const [message, setMessage] = useState('');
    const [clients, setClients] = useState([]);
    const [selectedClientId, setSelectedClientId] = useState('');
    const [loadingClients, setLoadingClients] = useState(true);
    const [errors, setErrors] = useState([]);
    
    const toast = useToast();

    useEffect(() => {
        fetchClients();
        const storedClientId = localStorage.getItem('selectedClientId');
        if (storedClientId) {
            setSelectedClientId(storedClientId);
        }
    }, []);

    const fetchClients = async () => {
        try {
            const response = await api.get('/clients/');
            setClients(response.data);
        } catch (error) {
            console.error("Failed to fetch clients", error);
            toast.error("Unable to load clients. Please refresh the page.", "Connection Error");
        } finally {
            setLoadingClients(false);
        }
    };

    const handleFileSelect = (selectedFile) => {
        setFile(selectedFile);
        setStatus('idle');
        setMessage('');
        setErrors([]);
    };

    const handleFileClear = () => {
        setFile(null);
        setStatus('idle');
        setMessage('');
        setErrors([]);
    };

    const handleClientChange = (e) => {
        const newClientId = e.target.value;
        setSelectedClientId(newClientId);
        localStorage.setItem('selectedClientId', newClientId);
    };

    const handleUpload = async () => {
        if (!file) {
            toast.warning("Please select a file to upload.", "Missing File");
            return;
        }
        if (!selectedClientId) {
            toast.warning("Please select a client before uploading.", "Missing Client");
            return;
        }

        setStatus('uploading');
        setErrors([]);
        const formData = new FormData();
        formData.append('file', file);
        formData.append('client_id', selectedClientId);
        formData.append('type', type);

        try {
            const response = await api.post('/jobs/upload/', formData, {
                headers: { 'Content-Type': 'multipart/form-data' }
            });
            setStatus('uploaded');
            setMessage(response.data.message);
            
            if (response.data.errors && response.data.errors.length > 0) {
                setErrors(response.data.errors);
                toast.warning(
                    `Upload completed with ${response.data.errors.length} warning(s). Check the details below.`,
                    "Upload Completed"
                );
            } else {
                toast.success("Your data has been uploaded successfully.", "Upload Complete");
            }
        } catch (error) {
            setStatus('error');
            const errorMessage = error.response?.data?.error || 'Upload failed. Please check your file and try again.';
            setMessage(errorMessage);
            toast.error(errorMessage, "Upload Failed");
        }
    };

    const downloadErrors = () => {
        if (errors.length === 0) return;
        
        const content = errors.join('\n');
        const blob = new Blob([content], { type: 'text/plain' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `upload_errors_${new Date().toISOString().slice(0,10)}.txt`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    };

    return (
        <div>
            <h1 style={{ fontSize: '2rem', marginBottom: '0.5rem' }}>Upload Data</h1>
            <p style={{ color: '#94a3b8', marginBottom: '2rem' }}>
                Upload your management information files for cleansing.
            </p>

            <div className="glass-panel">
                <h3 style={{ marginTop: 0, marginBottom: '1.5rem' }}>Upload Management Information</h3>
                
                {/* Client Selection */}
                <div style={{ marginBottom: '1.5rem' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
                        <label htmlFor="client-select" style={{ fontWeight: 500 }}>Select Client</label>
                        <Tooltip content="Choose the corporate client this data belongs to. Select 'Auto-detect' if your file contains data for multiple clients." position="right">
                            <span style={{ color: '#64748b', cursor: 'help' }}>ⓘ</span>
                        </Tooltip>
                    </div>
                    {loadingClients ? (
                        <Skeleton height="2.75rem" />
                    ) : (
                        <select 
                            id="client-select"
                            className="input-field" 
                            value={selectedClientId} 
                            onChange={handleClientChange}
                            style={{ marginBottom: 0 }}
                        >
                            <option value="">-- Select Client --</option>
                            <option value="auto">Auto-detect from file (Multiple Clients)</option>
                            {clients.map(client => (
                                <option key={client.id} value={client.id}>{client.name}</option>
                            ))}
                        </select>
                    )}
                    <HelpText>The client determines which cleansing rules will be applied.</HelpText>
                </div>

                {/* Data Type Selection */}
                <div style={{ marginBottom: '1.5rem' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
                        <label htmlFor="type-select" style={{ fontWeight: 500 }}>Data Type</label>
                        <Tooltip content="Choose 'By Job' for job-level data or 'By Concierge Item' for individual transaction data." position="right">
                            <span style={{ color: '#64748b', cursor: 'help' }}>ⓘ</span>
                        </Tooltip>
                    </div>
                    <select 
                        id="type-select"
                        className="input-field" 
                        value={type} 
                        onChange={(e) => setType(e.target.value)}
                        style={{ marginBottom: 0 }}
                    >
                        <option value="job">By Job</option>
                        <option value="concierge">By Concierge Item</option>
                    </select>
                    <HelpText>
                        {type === 'job' 
                            ? 'Job-level data groups transactions by booking or request.' 
                            : 'Concierge items represent individual service transactions.'}
                    </HelpText>
                </div>

                {/* File Upload */}
                <div style={{ marginBottom: '1.5rem' }}>
                    <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 500 }}>
                        Upload File
                    </label>
                    <DropZone
                        onFileSelect={handleFileSelect}
                        file={file}
                        onClear={handleFileClear}
                        accept=".csv,.xlsx,.xls"
                        maxSize={50 * 1024 * 1024}
                        disabled={status === 'uploading'}
                    />
                </div>

                {/* Upload Button */}
                <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
                    <Button
                        variant="primary"
                        onClick={handleUpload}
                        disabled={!file || !selectedClientId || status === 'uploading'}
                        loading={status === 'uploading'}
                        leftIcon={status !== 'uploading' && <Upload size={18} />}
                    >
                        {status === 'uploading' ? 'Uploading...' : 'Upload File'}
                    </Button>
                    
                    {file && status !== 'uploading' && (
                        <Button
                            variant="outline"
                            onClick={handleFileClear}
                        >
                            Clear
                        </Button>
                    )}
                </div>

                {/* Success Message */}
                {status === 'uploaded' && (
                    <div style={{ marginTop: '1.5rem' }}>
                        <div 
                            style={{ 
                                color: '#4ade80', 
                                display: 'flex', 
                                alignItems: 'center', 
                                marginBottom: '0.5rem',
                                fontSize: '0.875rem',
                            }}
                            role="status"
                        >
                            <CheckCircle size={18} style={{ marginRight: '0.5rem' }} aria-hidden="true" /> 
                            {message}
                        </div>
                        
                        {errors.length > 0 && (
                            <div 
                                style={{ 
                                    marginTop: '1rem', 
                                    padding: '1rem', 
                                    backgroundColor: 'rgba(239, 68, 68, 0.1)', 
                                    borderRadius: '0.5rem', 
                                    border: '1px solid rgba(239, 68, 68, 0.2)' 
                                }}
                                role="alert"
                            >
                                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                                    <h4 style={{ color: '#fca5a5', margin: 0, fontSize: '0.875rem' }}>
                                        Upload Warnings ({errors.length}):
                                    </h4>
                                    <Button 
                                        onClick={downloadErrors}
                                        variant="danger"
                                        size="sm"
                                        leftIcon={<Download size={14} />}
                                    >
                                        Download Log
                                    </Button>
                                </div>
                                <ul style={{ 
                                    margin: 0, 
                                    paddingLeft: '1.5rem', 
                                    color: '#fca5a5', 
                                    maxHeight: '200px', 
                                    overflowY: 'auto',
                                    fontSize: '0.875rem',
                                }}>
                                    {errors.slice(0, 10).map((err, index) => (
                                        <li key={index}>{err}</li>
                                    ))}
                                    {errors.length > 10 && (
                                        <li style={{ fontStyle: 'italic' }}>
                                            ...and {errors.length - 10} more. Download the log to see all errors.
                                        </li>
                                    )}
                                </ul>
                            </div>
                        )}
                    </div>
                )}

                {/* Error Message */}
                {status === 'error' && (
                    <div 
                        style={{ 
                            marginTop: '1.5rem',
                            color: '#fca5a5', 
                            display: 'flex', 
                            alignItems: 'center',
                            padding: '1rem',
                            background: 'rgba(239, 68, 68, 0.1)',
                            borderRadius: '0.5rem',
                            border: '1px solid rgba(239, 68, 68, 0.2)',
                        }}
                        role="alert"
                    >
                        <AlertCircle size={18} style={{ marginRight: '0.5rem', flexShrink: 0 }} aria-hidden="true" /> 
                        <span>{message}</span>
                    </div>
                )}
            </div>
        </div>
    );
};

export default UploadData;
