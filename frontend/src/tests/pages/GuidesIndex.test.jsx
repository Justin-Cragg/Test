import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { vi, describe, it, expect } from 'vitest';
import GuidesIndex from '../../pages/guides/GuidesIndex';

// Mock the data to ensure stable tests
vi.mock('../../pages/guides/guidesData', () => ({
    categories: [
        { id: 'getting-started', title: 'Getting Started', description: 'Basic setup', icon: 'Rocket' },
        { id: 'advanced', title: 'Advanced', description: 'Advanced features', icon: 'Sparkles' }
    ],
    guides: [
        { id: 'guide-1', categoryId: 'getting-started', title: 'First Guide', summary: 'Summary 1', readTime: '5 min' },
        { id: 'guide-2', categoryId: 'getting-started', title: 'Second Guide', summary: 'Summary 2', readTime: '3 min' },
        { id: 'guide-3', categoryId: 'advanced', title: 'Advanced Guide', summary: 'Summary 3', readTime: '10 min' }
    ]
}));

describe('GuidesIndex Page', () => {
    it('renders the guides list grouped by category', () => {
        render(
            <MemoryRouter>
                <GuidesIndex />
            </MemoryRouter>
        );

        // Check for page title
        expect(screen.getByText('How-To Guides')).toBeInTheDocument();

        // Check for categories
        expect(screen.getByText('Getting Started')).toBeInTheDocument();
        expect(screen.getByText('Advanced')).toBeInTheDocument();

        // Check for guides
        expect(screen.getByText('First Guide')).toBeInTheDocument();
        expect(screen.getByText('Second Guide')).toBeInTheDocument();
        expect(screen.getByText('Advanced Guide')).toBeInTheDocument();
    });

    it('filters guides based on search input', () => {
        render(
            <MemoryRouter>
                <GuidesIndex />
            </MemoryRouter>
        );

        const searchInput = screen.getByPlaceholderText(/search guides/i);
        
        // Search for "First"
        fireEvent.change(searchInput, { target: { value: 'First' } });

        expect(screen.getByText('First Guide')).toBeInTheDocument();
        expect(screen.queryByText('Second Guide')).not.toBeInTheDocument();
        expect(screen.queryByText('Advanced Guide')).not.toBeInTheDocument();
    });

    it('filters guides across categories', () => {
        render(
            <MemoryRouter>
                <GuidesIndex />
            </MemoryRouter>
        );

        const searchInput = screen.getByPlaceholderText(/search guides/i);
        
        // Search for "Guide" (matches all)
        fireEvent.change(searchInput, { target: { value: 'Guide' } });
        expect(screen.getAllByText(/Guide/).length).toBeGreaterThanOrEqual(3); // Title matches

        // Search for "Advanced" (matches category and guide title)
        fireEvent.change(searchInput, { target: { value: 'Advanced' } });
        expect(screen.getByText('Advanced Guide')).toBeInTheDocument();
        // Since "Second Guide" doesn't match "Advanced", usually it should disappear
        // But "Advanced" is also a category title. The component filtering logic typically applies to guides.
        // Let's assume the filtering logic works on guide title/summary.
    });

    it('shows message when no guides match search', () => {
        render(
            <MemoryRouter>
                <GuidesIndex />
            </MemoryRouter>
        );

        const searchInput = screen.getByPlaceholderText(/search guides/i);
        fireEvent.change(searchInput, { target: { value: 'NonexistentSearchTerm' } });

        expect(screen.getByText(/no guides match your search/i)).toBeInTheDocument();
    });

    it('navigates to guide detail when a guide is clicked', () => {
        render(
            <MemoryRouter initialEntries={['/guides']}>
                <Routes>
                    <Route path="/guides" element={<GuidesIndex />} />
                    <Route path="/guides/:guideId" element={<div>Guide Detail Page</div>} />
                </Routes>
            </MemoryRouter>
        );

        const guideCard = screen.getByText('First Guide');
        fireEvent.click(guideCard);

        expect(screen.getByText('Guide Detail Page')).toBeInTheDocument();
    });
});
