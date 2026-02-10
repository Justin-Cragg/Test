import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';
import { ClientProvider } from './context/ClientContext';
import ErrorBoundary from './components/ErrorBoundary';
import Layout from './components/Layout';
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import Cleanse from './pages/Cleanse';
import RuleConfig from './pages/RuleConfig';
import Analytics from './pages/Analytics';
import UploadData from './pages/UploadData';
import ReviewPage from './pages/ReviewPage';
import ApprovePage from './pages/ApprovePage';
import ScheduledCleanse from './pages/ScheduledCleanse';
import AdminRoute from './components/AdminRoute';
import UserManagement from './pages/admin/UserManagement';
import ClientManagement from './pages/admin/ClientManagement';
import ClientDetail from './pages/admin/ClientDetail';
import GuidesIndex from './pages/guides/GuidesIndex';
import GuideDetail from './pages/guides/GuideDetail';
import { SkeletonPage } from './components/Skeleton';

const PrivateRoute = ({ children }) => {
  const { user, loading } = useAuth();
  if (loading) return (
    <div style={{ padding: '2rem' }}>
      <SkeletonPage />
    </div>
  );
  return user ? children : <Navigate to="/login" />;
};

function App() {
  return (
    <Router>
      <AuthProvider>
        <ClientProvider>
          <ToastProvider>
            <ErrorBoundary>
              <Routes>
                <Route path="/login" element={<Login />} />
                <Route path="/" element={
                  <PrivateRoute>
                    <Layout />
                  </PrivateRoute>
                }>
                  <Route index element={<Dashboard />} />
                  <Route path="cleanse" element={<Cleanse />} />
                  <Route path="scheduled-cleanse" element={<ScheduledCleanse />} />
                  <Route path="review" element={<ReviewPage />} />
                  <Route path="upload" element={<UploadData />} />
                  <Route path="rules" element={<RuleConfig />} />
                  <Route path="analytics" element={<Analytics />} />

                  {/* Guides */}
                  <Route path="guides" element={<GuidesIndex />} />
                  <Route path="guides/:guideId" element={<GuideDetail />} />

                  {/* Admin Routes */}
                  <Route element={<AdminRoute />}>
                    <Route path="approve" element={<ApprovePage />} />
                    <Route path="admin/users" element={<UserManagement />} />
                    <Route path="admin/clients" element={<ClientManagement />} />
                    <Route path="admin/clients/:id" element={<ClientDetail />} />
                  </Route>
                </Route>
              </Routes>
            </ErrorBoundary>
          </ToastProvider>
        </ClientProvider>
      </AuthProvider>
    </Router>
  );
}

export default App;
