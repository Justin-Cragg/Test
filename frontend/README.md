# Corporate Job Cleanser - Frontend

This is the React frontend for the Corporate Job Cleanser application, providing a modern, responsive user interface for data cleansing, review, and analytics.

## Overview

The frontend is a single-page application (SPA) built with React 19, offering:
- **Intuitive UI**: Clean, modern interface with responsive design
- **Real-time Updates**: Live status updates for cleansing operations
- **Advanced Filtering**: Multi-dimensional data filtering and search
- **Interactive Analytics**: Charts and visualizations for data insights
- **Role-based Access**: Different views and capabilities for admins vs regular users

## Tech Stack

- **React 19**: Latest React with hooks and concurrent features
- **Vite**: Fast build tool and dev server with HMR
- **React Router v7**: Client-side routing and navigation
- **Axios**: HTTP client for API communication
- **Lucide React**: Modern icon library
- **Vitest**: Fast unit test runner
- **Testing Library**: React component testing

## Quick Start

```bash
# Install dependencies
npm install

# Start development server (http://localhost:5173)
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview

# Run tests
npm test

# Run tests once (CI)
npm test:run

# Run tests with coverage
npm test:coverage

# Lint code
npm run lint
```

## Project Structure

```
src/
├── components/          # Reusable UI components
│   ├── ActionBuilder.jsx       # Rule action configuration UI
│   ├── AdminPanel.jsx          # Admin dashboard component
│   ├── AdminRoute.jsx          # Admin-only route wrapper
│   ├── AdminTable.jsx          # Admin data tables
│   ├── Breadcrumbs.jsx         # Navigation breadcrumbs
│   ├── Button.jsx              # Reusable button component
│   ├── ClientAssignmentModal.jsx  # User-client assignment
│   ├── DropZone.jsx            # File upload drag-drop
│   ├── ErrorBoundary.jsx       # Error handling wrapper
│   ├── FormInput.jsx           # Form input components
│   ├── Layout.jsx              # Main app layout with nav
│   ├── RuleBuilder.jsx         # Rule condition builder
│   ├── RuleGroupDetailsModal.jsx  # Rule group detail view
│   ├── Skeleton.jsx            # Loading state skeletons
│   └── Tooltip.jsx             # Tooltip component
│
├── pages/               # Application pages/routes
│   ├── Dashboard.jsx           # Main dashboard
│   ├── Login.jsx               # Login page
│   ├── UploadData.jsx          # Data upload interface
│   ├── Cleanse.jsx             # Cleansing workflow page
│   ├── ReviewPage.jsx          # Data review interface
│   ├── ApprovePage.jsx         # Approval workflow page
│   ├── RuleConfig.jsx          # Rule management page
│   ├── ScheduledCleanse.jsx    # Scheduled cleansing config
│   ├── Analytics.jsx           # Analytics dashboard
│   ├── admin/                  # Admin-only pages
│   │   ├── UserManagement.jsx
│   │   ├── ClientManagement.jsx
│   │   └── SystemSettings.jsx
│   └── guides/                 # How-To Guides module
│       ├── guidesData.js           # Guide content & categories
│       ├── GuidesIndex.jsx         # Guide listing page
│       ├── GuideDetail.jsx         # Individual guide page
│       └── GuideContentRenderer.jsx # Block renderer component
│
├── context/             # React context providers
│   ├── AuthContext.jsx         # Authentication state
│   ├── ClientContext.jsx       # Selected client state
│   └── NotificationContext.jsx # Toast notifications
│
├── hooks/               # Custom React hooks
│   ├── useAuth.js              # Authentication hook
│   ├── useClient.js            # Client selection hook
│   └── useApi.js               # API request hook
│
├── constants/           # Application constants
│   ├── api.js                  # API endpoint definitions
│   └── config.js               # App configuration
│
├── assets/              # Static assets
│   └── images/                 # Images and icons
│
├── tests/               # Test files
│   ├── components/             # Component tests
│   ├── pages/                  # Page tests
│   └── context/                # Context tests
│
├── api.js               # API client configuration
├── App.jsx              # Root application component
├── main.jsx             # Application entry point
└── index.css            # Global styles
```

## Key Features

### Authentication
- Email/password login
- Microsoft SSO integration
- Token-based session management
- Automatic token refresh
- Protected routes

### Data Management
- **Upload**: Drag-and-drop Excel/CSV file upload
- **Cleanse**: Configure and run cleansing operations
- **Review**: Review changes before committing
- **Approve**: Lock and submit approved data
- **Export**: Download cleansed data

### Rule Management
- Visual rule builder with AND/OR logic
- Standard and AI rule types
- Rule groups for organization
- Rule sharing between clients
- Global rule requests
- Rule testing before application

### Scheduled Cleansing
- Cron-based scheduling
- Multiple rule group application
- Scheme filtering
- Auto-trigger configuration
- Run history and monitoring

### Analytics
- Cleansing statistics
- Data quality metrics
- Rule effectiveness analysis
- Trend visualization
- Client-specific reports

### Admin Features
- User management
- Client assignment
- System-wide analytics
- Global rule approval
- Configuration management

## Backend Integration

The frontend communicates with the Django REST API:

**Base URL**: `http://localhost:8000/api/` (development)

**Authentication**: Token-based
```javascript
// Stored in localStorage after login
headers: {
  'Authorization': `Token ${token}`
}
```

**Key API Endpoints**:
- `/api/auth/login/` - Authentication
- `/api/clients/` - Client management
- `/api/jobs/` - Job data
- `/api/rules/` - Rule management
- `/api/cleanser/` - Cleansing operations
- `/api/review/` - Review workflow
- `/api/approvals/` - Approval management
- `/api/analytics/` - Analytics data

## State Management

### Context Providers

**AuthContext**: Global authentication state
```javascript
const { user, token, login, logout } = useAuth();
```

**ClientContext**: Selected client state
```javascript
const { selectedClient, setSelectedClient, clients } = useClient();
```

**NotificationContext**: Toast notifications
```javascript
const { notify } = useNotification();
notify.success('Operation completed');
notify.error('Something went wrong');
```

## Routing

React Router v7 with protected routes:

```javascript
<Routes>
  <Route path="/login" element={<Login />} />
  
  {/* Protected Routes */}
  <Route path="/" element={<Layout />}>
    <Route index element={<Dashboard />} />
    <Route path="upload" element={<UploadData />} />
    <Route path="cleanse" element={<Cleanse />} />
    <Route path="review" element={<ReviewPage />} />
    <Route path="approve" element={<ApprovePage />} />
    <Route path="rules" element={<RuleConfig />} />
    <Route path="scheduled" element={<ScheduledCleanse />} />
    <Route path="analytics" element={<Analytics />} />
    
    {/* Guides (all authenticated users) */}
    <Route path="guides" element={<GuidesIndex />} />
    <Route path="guides/:guideId" element={<GuideDetail />} />
    
    {/* Admin Routes */}
    <Route path="admin/*" element={<AdminRoute />} />
  </Route>
</Routes>
```

## Component Patterns

### Error Boundary
Catch and display errors gracefully:
```javascript
<ErrorBoundary>
  <MyComponent />
</ErrorBoundary>
```

### Loading States
Use skeleton loaders:
```javascript
{loading ? <Skeleton count={5} /> : <DataTable data={data} />}
```

### Form Validation
Client-side validation before API calls:
```javascript
<FormInput
  label="Email"
  type="email"
  required
  validate={validateEmail}
/>
```

## Styling

- **CSS Modules**: Component-scoped styles
- **Global Styles**: `index.css` for shared styles
- **Responsive Design**: Mobile-first approach
- **Dark Mode**: Not currently implemented (future feature)

## Testing

**Test Framework**: Vitest with React Testing Library

**Run Tests**:
```bash
npm test              # Watch mode
npm test:run          # Run once
npm test:coverage     # With coverage report
```

**Test Structure**:
```javascript
import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import MyComponent from './MyComponent';

describe('MyComponent', () => {
  it('renders correctly', () => {
    render(<MyComponent />);
    expect(screen.getByText('Hello')).toBeInTheDocument();
  });
});
```

## Environment Configuration

Create `.env.local` for local overrides:
```bash
VITE_API_URL=http://localhost:8000/api/
VITE_APP_NAME=Corporate Job Cleanser
```

Access in code:
```javascript
const apiUrl = import.meta.env.VITE_API_URL;
```

## Build and Deployment

**Development Build**:
```bash
npm run dev
# Serves at http://localhost:5173 with HMR
```

**Production Build**:
```bash
npm run build
# Outputs to dist/
# Minified, optimized, tree-shaken
```

**Preview Production**:
```bash
npm run preview
# Serves production build locally for testing
```

**Deploy**:
- Build outputs to `dist/` directory
- Serve static files via web server (nginx, Apache, etc.)
- Or use Django's static file serving for integrated deployment

## Performance Optimization

- **Code Splitting**: Routes are lazy-loaded
- **Tree Shaking**: Unused code eliminated in production
- **Asset Optimization**: Images and assets optimized
- **Caching**: Browser caching for static assets
- **Lazy Loading**: Components loaded on demand

## Browser Support

- **Chrome**: Latest 2 versions
- **Firefox**: Latest 2 versions
- **Safari**: Latest 2 versions
- **Edge**: Latest 2 versions

## Troubleshooting

### Common Issues

**Port Already in Use**:
```bash
# Change port in vite.config.js or use:
npm run dev -- --port 3000
```

**API Connection Errors**:
- Ensure backend is running on port 8000
- Check CORS configuration in Django
- Verify API token is valid

**Build Errors**:
```bash
# Clear cache and reinstall
rm -rf node_modules package-lock.json
npm install
```

## Development Guidelines

1. **Component Design**: Keep components small and focused
2. **Prop Types**: Document props with comments
3. **Hooks**: Use custom hooks for reusable logic
4. **Error Handling**: Always handle API errors gracefully
5. **Testing**: Write tests for critical components
6. **Performance**: Optimize re-renders with React.memo when needed
7. **Accessibility**: Use semantic HTML and ARIA labels

## Related Documentation

- [Main README](../README.md) - Project overview
- [User Guide](../USER_GUIDE.md) - End-user documentation
- [Architecture Guide](../docs/ARCHITECTURE.md) - System architecture
- [Backend README](../backend/README.md) - Backend documentation
- [API Documentation](../docs/API.md) - API reference

## Contributing

See main repository [CONTRIBUTING.md](../CONTRIBUTING.md) for guidelines.

## License

See main repository [LICENSE](../LICENSE) for details.
