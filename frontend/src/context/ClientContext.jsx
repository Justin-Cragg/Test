import React, { createContext, useContext, useState, useEffect } from 'react';

const ClientContext = createContext();

export const useClient = () => {
    return useContext(ClientContext);
};

export const ClientProvider = ({ children }) => {
    // Initialize state from localStorage or defaults
    const [selectedClientId, setSelectedClientId] = useState(() => {
        return localStorage.getItem('selectedClientId') || '';
    });

    const [datasetType, setDatasetType] = useState(() => {
        return localStorage.getItem('datasetType') || 'job';
    });

    const [startDate, setStartDate] = useState(() => {
        const stored = localStorage.getItem('startDate');
        if (stored) return stored;

        // Default to current month
        const now = new Date();
        const firstDay = new Date(now.getFullYear(), now.getMonth(), 1);
        return firstDay.toISOString().split('T')[0];
    });

    const [endDate, setEndDate] = useState(() => {
        const stored = localStorage.getItem('endDate');
        if (stored) return stored;

        // Default to current month
        const now = new Date();
        const lastDay = new Date(now.getFullYear(), now.getMonth() + 1, 0);
        return lastDay.toISOString().split('T')[0];
    });

    // Update localStorage when state changes
    useEffect(() => {
        if (selectedClientId) {
            localStorage.setItem('selectedClientId', selectedClientId);
        } else {
            localStorage.removeItem('selectedClientId');
        }
    }, [selectedClientId]);

    useEffect(() => {
        if (datasetType) {
            localStorage.setItem('datasetType', datasetType);
        }
    }, [datasetType]);

    useEffect(() => {
        if (startDate) {
            localStorage.setItem('startDate', startDate);
        }
    }, [startDate]);

    useEffect(() => {
        if (endDate) {
            localStorage.setItem('endDate', endDate);
        }
    }, [endDate]);

    // Context value
    const value = {
        selectedClientId,
        updateClient: setSelectedClientId,
        datasetType,
        updateDatasetType: setDatasetType,
        startDate,
        endDate,
        updateDateRange: (start, end) => {
            setStartDate(start);
            setEndDate(end);
        }
    };

    return (
        <ClientContext.Provider value={value}>
            {children}
        </ClientContext.Provider>
    );
};
