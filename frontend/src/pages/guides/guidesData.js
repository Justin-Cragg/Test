/**
 * Guide content data module.
 *
 * Each guide uses a simple block-based content model so that the renderer
 * can support headings, paragraphs, ordered/unordered lists, tips/warnings,
 * and image placeholders — all without pulling in a Markdown library.
 *
 * Block types:
 *   heading   – { type: 'heading', level: 2|3, text }
 *   paragraph – { type: 'paragraph', text }            (supports <strong>, <em>, <code>)
 *   list      – { type: 'list', ordered: bool, items[] }
 *   tip       – { type: 'tip', text }
 *   warning   – { type: 'warning', text }
 *   image     – { type: 'image', src, alt, caption? }  (placeholder until real screenshots are added)
 *   divider   – { type: 'divider' }
 */

// ---------------------------------------------------------------------------
// Categories
// ---------------------------------------------------------------------------
export const categories = [
    {
        id: 'getting-started',
        title: 'Getting Started',
        description: 'Learn the basics of the Job Cleanser application.',
        icon: 'Rocket',
    },
    {
        id: 'data-management',
        title: 'Data Management',
        description: 'Uploading, viewing and managing job data.',
        icon: 'Database',
    },
    {
        id: 'rules-engine',
        title: 'Rules Engine',
        description: 'Creating and managing rule groups and rules.',
        icon: 'Settings',
    },
    {
        id: 'cleansing',
        title: 'Cleansing',
        description: 'Running and scheduling data cleansing operations.',
        icon: 'Sparkles',
    },
    {
        id: 'review-approval',
        title: 'Review & Approval',
        description: 'Reviewing cleansed data and managing approvals.',
        icon: 'CheckSquare',
    },
    {
        id: 'analytics',
        title: 'Analytics & Reporting',
        description: 'Viewing data insights and exporting reports.',
        icon: 'BarChart2',
    },
];

// ---------------------------------------------------------------------------
// Guides
// ---------------------------------------------------------------------------
export const guides = [
    // ── Getting Started ────────────────────────────────────────────────
    {
        id: 'navigating-the-app',
        categoryId: 'getting-started',
        title: 'Navigating the Application',
        summary: 'An overview of the interface, sidebar navigation, and keyboard shortcuts.',
        estimatedTime: '3 min',
        content: [
            { type: 'heading', level: 2, text: 'Application Layout' },
            { type: 'paragraph', text: 'The Job Cleanser application uses a <strong>sidebar navigation</strong> on the left and a <strong>main content area</strong> on the right. The sidebar can be collapsed by clicking the toggle button at the top.' },
            { type: 'image', src: '/guides/layout-overview.png', alt: 'Screenshot of the application layout showing the sidebar and main content area', caption: 'The main application layout with the sidebar expanded.' },

            { type: 'heading', level: 3, text: 'Sidebar Sections' },
            { type: 'list', ordered: false, items: [
                '<strong>Dashboard</strong> — your starting point; select a client to work with.',
                '<strong>Upload Data</strong> — import job data from files or Snowflake.',
                '<strong>Rules</strong> — create and manage cleansing rules.',
                '<strong>Cleanse Data</strong> — run one-off cleansing operations.',
                '<strong>Scheduled Cleanse</strong> — configure recurring cleanse schedules.',
                '<strong>Review</strong> — review and approve cleansed records.',
                '<strong>Analytics</strong> — view charts and download reports.',
            ]},
            { type: 'tip', text: 'Admin users will also see <strong>Approvals</strong>, <strong>Clients</strong>, and <strong>Users</strong> links in the sidebar.' },

            { type: 'heading', level: 3, text: 'Keyboard Shortcuts' },
            { type: 'paragraph', text: 'Power users can press the following shortcuts to quickly jump between pages:' },
            { type: 'list', ordered: false, items: [
                '<code>Alt + 1</code> — Dashboard',
                '<code>Alt + 2</code> — Upload Data',
                '<code>Alt + 3</code> — Rules',
                '<code>Alt + 4</code> — Cleanse Data',
                '<code>Alt + 5</code> — Review',
                '<code>Alt + 6</code> — Analytics',
            ]},

            { type: 'heading', level: 3, text: 'Breadcrumbs' },
            { type: 'paragraph', text: 'A breadcrumb trail is displayed at the top of each page, allowing you to quickly navigate back to parent pages.' },
            { type: 'image', src: '/guides/breadcrumbs.png', alt: 'Screenshot of the breadcrumb navigation', caption: 'Breadcrumbs appear automatically based on the current page.' },
        ],
    },
    {
        id: 'selecting-a-client',
        categoryId: 'getting-started',
        title: 'Selecting a Client',
        summary: 'How to choose a client and set the working context for data operations.',
        estimatedTime: '2 min',
        content: [
            { type: 'heading', level: 2, text: 'Client Selection' },
            { type: 'paragraph', text: 'Most operations in the Job Cleanser are <strong>scoped to a specific client</strong>. You must select a client before uploading data, running cleanses, or reviewing results.' },

            { type: 'heading', level: 3, text: 'Steps' },
            { type: 'list', ordered: true, items: [
                'Navigate to the <strong>Dashboard</strong> (sidebar or <code>Alt + 1</code>).',
                'You will see a grid of available client cards.',
                'Click on the client you wish to work with.',
                'The sidebar will update to show the <strong>Active Client</strong> badge.',
            ]},
            { type: 'image', src: '/guides/client-selection.png', alt: 'Screenshot of the Dashboard client grid', caption: 'Click a client card to set it as the active client.' },

            { type: 'heading', level: 3, text: 'Changing the Date Range and Dataset Type' },
            { type: 'paragraph', text: 'After selecting a client you can adjust the <strong>date range</strong> and <strong>dataset type</strong> (Jobs or Concierge Items) from the controls at the top of data-related pages. These preferences are remembered between sessions.' },
            { type: 'tip', text: 'Your active client and date range are persisted in your browser so you don\'t have to re-select them each time you log in.' },
        ],
    },

    // ── Data Management ────────────────────────────────────────────────
    {
        id: 'uploading-jobs',
        categoryId: 'data-management',
        title: 'How to Upload Jobs',
        summary: 'Step-by-step guide to importing job data via file upload or Snowflake ingestion.',
        estimatedTime: '5 min',
        content: [
            { type: 'heading', level: 2, text: 'Overview' },
            { type: 'paragraph', text: 'The <strong>Upload Data</strong> page allows you to bring job records into the system for cleansing. There are two ways to import data:' },
            { type: 'list', ordered: false, items: [
                '<strong>File upload</strong> — drag-and-drop or browse for a CSV / Excel file.',
                '<strong>Snowflake ingestion</strong> — pull data directly from the connected Snowflake warehouse.',
            ]},

            { type: 'heading', level: 2, text: 'Method 1: File Upload' },
            { type: 'list', ordered: true, items: [
                'Ensure you have <strong>selected a client</strong> from the Dashboard.',
                'Navigate to <strong>Upload Data</strong> (<code>Alt + 2</code>).',
                'Drag your file into the <strong>drop zone</strong>, or click <em>Browse</em> to select it.',
                'The system will validate the file format and column headers.',
                'Review the preview of the first few rows to confirm the data looks correct.',
                'Click <strong>Upload</strong> to start the import.',
                'A progress indicator will show the upload status. Once complete, a summary displays the number of records imported.',
            ]},
            { type: 'image', src: '/guides/upload-dropzone.png', alt: 'Screenshot of the file upload drop zone', caption: 'Drag and drop your CSV or Excel file into the upload area.' },
            { type: 'tip', text: 'Supported file formats are <strong>.csv</strong> and <strong>.xlsx</strong>. Ensure column headers match the expected field names.' },

            { type: 'heading', level: 2, text: 'Method 2: Snowflake Ingestion' },
            { type: 'list', ordered: true, items: [
                'Ensure the Snowflake connection has been configured by an administrator.',
                'Navigate to <strong>Upload Data</strong> and select the <strong>Snowflake</strong> tab.',
                'Choose the <strong>date range</strong> for the data you want to import.',
                'Select the <strong>dataset type</strong> (Jobs or Concierge Items).',
                'Click <strong>Ingest</strong> to start the data pull.',
                'The ingestion runs as a background task. You will receive a notification when it completes.',
            ]},
            { type: 'image', src: '/guides/snowflake-ingestion.png', alt: 'Screenshot of the Snowflake ingestion panel', caption: 'Configure the date range and dataset type before starting ingestion.' },
            { type: 'warning', text: 'Large date ranges may take several minutes to ingest. You can continue working while the task runs in the background.' },

            { type: 'divider' },
            { type: 'heading', level: 2, text: 'Troubleshooting' },
            { type: 'list', ordered: false, items: [
                '<strong>File validation errors</strong> — check that your column headers exactly match the expected field names. Column names are case-sensitive.',
                '<strong>Snowflake timeout</strong> — try reducing the date range or contact an administrator to check the Snowflake connection.',
                '<strong>Duplicate records</strong> — the system detects duplicates based on unique identifiers. Duplicates are skipped during import.',
            ]},
        ],
    },

    // ── Rules Engine ───────────────────────────────────────────────────
    {
        id: 'creating-rule-groups-and-rules',
        categoryId: 'rules-engine',
        title: 'How to Create Rule Groups & Rules',
        summary: 'Learn how to set up rule groups, add standard and AI-powered rules, and configure conditions and actions.',
        estimatedTime: '8 min',
        content: [
            { type: 'heading', level: 2, text: 'Concepts' },
            { type: 'paragraph', text: 'The rules engine is the heart of the Job Cleanser. It uses a two-level hierarchy:' },
            { type: 'list', ordered: false, items: [
                '<strong>Rule Group</strong> — a named collection of rules. Rule groups can be <em>global</em> (shared across all clients) or assigned to specific clients.',
                '<strong>Rule</strong> — an individual transformation that defines <em>conditions</em> (when to apply) and <em>actions</em> (what to do).',
            ]},
            { type: 'image', src: '/guides/rule-hierarchy.png', alt: 'Diagram showing rule group containing multiple rules', caption: 'A rule group contains one or more rules that are applied together during a cleanse.' },

            { type: 'heading', level: 2, text: 'Creating a Rule Group' },
            { type: 'list', ordered: true, items: [
                'Navigate to <strong>Rules</strong> (<code>Alt + 3</code>).',
                'Click <strong>Create Rule Group</strong>.',
                'Enter a descriptive <strong>name</strong> for the group (e.g., "Duplicate Detection Rules").',
                'Optionally add a <strong>description</strong> explaining the group\'s purpose.',
                'Choose whether the group is <strong>global</strong> or <strong>client-specific</strong>.',
                'Click <strong>Save</strong> to create the group.',
            ]},
            { type: 'image', src: '/guides/create-rule-group.png', alt: 'Screenshot of the Create Rule Group form', caption: 'Fill in the name and description, then choose the scope.' },

            { type: 'heading', level: 2, text: 'Adding a Standard Rule' },
            { type: 'paragraph', text: 'Standard rules use a JSON-based condition/action model. You define <em>when</em> the rule fires and <em>what</em> it does.' },
            { type: 'list', ordered: true, items: [
                'Open the rule group you just created.',
                'Click <strong>Add Rule</strong>.',
                'Set the <strong>rule type</strong> to <em>Standard</em>.',
                'Enter a <strong>name</strong> and optional <strong>description</strong>.',
                'Use the <strong>Condition Builder</strong> to define match criteria (e.g., field "status" equals "cancelled").',
                'Use the <strong>Action Builder</strong> to define what happens when the condition matches (e.g., delete the record, update a field, highlight for review).',
                'Click <strong>Save Rule</strong>.',
            ]},
            { type: 'image', src: '/guides/condition-builder.png', alt: 'Screenshot of the condition builder interface', caption: 'The condition builder supports nested AND/OR logic for complex matching.' },

            { type: 'heading', level: 3, text: 'Condition Operators' },
            { type: 'paragraph', text: 'The following operators are available for conditions:' },
            { type: 'list', ordered: false, items: [
                '<code>equals</code> — exact match (case-insensitive)',
                '<code>not_equals</code> — does not match',
                '<code>contains</code> — field contains the specified text',
                '<code>not_contains</code> — field does not contain the text',
                '<code>starts_with</code> / <code>ends_with</code> — prefix/suffix match',
                '<code>is_empty</code> / <code>is_not_empty</code> — null/blank checks',
                '<code>greater_than</code> / <code>less_than</code> — numeric comparisons',
            ]},

            { type: 'heading', level: 3, text: 'Available Actions' },
            { type: 'list', ordered: false, items: [
                '<strong>Delete</strong> — marks the record for deletion.',
                '<strong>Update</strong> — changes the value of one or more fields.',
                '<strong>Split</strong> — splits a record into multiple records.',
                '<strong>Highlight</strong> — flags the record for manual review.',
            ]},
            { type: 'tip', text: 'You can combine multiple conditions using <strong>AND / OR</strong> logic, and each rule can have multiple actions.' },

            { type: 'divider' },

            { type: 'heading', level: 2, text: 'Adding an AI-Powered Rule' },
            { type: 'paragraph', text: 'AI rules use Azure OpenAI to apply natural-language transformations. Instead of writing explicit conditions, you describe the intent in plain English.' },
            { type: 'list', ordered: true, items: [
                'Open a rule group and click <strong>Add Rule</strong>.',
                'Set the <strong>rule type</strong> to <em>AI</em>.',
                'Enter a clear <strong>prompt</strong> describing what the rule should do (e.g., "Flag jobs where the description mentions a personal errand that is not a valid corporate request").',
                'Optionally configure the <strong>confidence threshold</strong> — records below this confidence will be highlighted for review rather than auto-actioned.',
                'Click <strong>Save Rule</strong>.',
            ]},
            { type: 'image', src: '/guides/ai-rule.png', alt: 'Screenshot of the AI rule configuration', caption: 'Describe the rule intent in natural language and the AI model will evaluate each record.' },
            { type: 'warning', text: 'AI rules require Azure OpenAI to be configured. If you see an error when saving, contact your administrator.' },

            { type: 'divider' },

            { type: 'heading', level: 2, text: 'Managing Rule Order' },
            { type: 'paragraph', text: 'Rules within a group are applied in order. You can <strong>drag and drop</strong> rules to reorder them. Rules higher in the list run first.' },
            { type: 'tip', text: 'Place broad "delete" rules at the top to remove obvious junk data before subsequent rules process the remaining records.' },
        ],
    },
    {
        id: 'managing-rule-groups',
        categoryId: 'rules-engine',
        title: 'Managing Rule Groups',
        summary: 'Editing, cloning, reordering, and assigning rule groups to clients.',
        estimatedTime: '4 min',
        content: [
            { type: 'heading', level: 2, text: 'Rule Group Management' },
            { type: 'paragraph', text: 'The <strong>Rules</strong> page displays all rule groups available to the currently selected client, plus any global rule groups.' },

            { type: 'heading', level: 3, text: 'Editing a Rule Group' },
            { type: 'list', ordered: true, items: [
                'Click on a rule group name to open it.',
                'Update the name, description, or scope as needed.',
                'Click <strong>Save</strong> to apply your changes.',
            ]},

            { type: 'heading', level: 3, text: 'Assigning Rule Groups to Clients' },
            { type: 'paragraph', text: 'When a rule group is not global, it must be explicitly assigned to one or more clients. Click the <strong>Assign Clients</strong> button on the rule group to open the assignment modal and select the relevant clients.' },
            { type: 'image', src: '/guides/assign-rule-group.png', alt: 'Screenshot of the client assignment modal', caption: 'Select which clients should use this rule group.' },

            { type: 'heading', level: 3, text: 'Deleting a Rule Group' },
            { type: 'paragraph', text: 'To delete a rule group, open it and click <strong>Delete Group</strong>. You will be asked to confirm. Deleting a rule group is permanent and will also delete all rules within it.' },
            { type: 'warning', text: 'Deleted rule groups cannot be recovered. Make sure no active cleanse schedules depend on the group before deleting.' },
        ],
    },

    // ── Cleansing ──────────────────────────────────────────────────────
    {
        id: 'running-a-cleanse',
        categoryId: 'cleansing',
        title: 'How to Run a Cleanse',
        summary: 'Step-by-step instructions for running a one-off data cleanse against uploaded jobs.',
        estimatedTime: '5 min',
        content: [
            { type: 'heading', level: 2, text: 'Overview' },
            { type: 'paragraph', text: 'A <strong>cleanse run</strong> applies one or more rule groups to a set of job records. The system processes each record against every rule in order and records the changes made.' },

            { type: 'heading', level: 2, text: 'Starting a Cleanse' },
            { type: 'list', ordered: true, items: [
                'Ensure you have <strong>selected a client</strong> from the Dashboard.',
                'Navigate to <strong>Cleanse Data</strong> (<code>Alt + 4</code>).',
                'Select the <strong>date range</strong> for the records you want to cleanse.',
                'Choose the <strong>dataset type</strong> (Jobs or Concierge Items).',
                'Select one or more <strong>rule groups</strong> to apply. Only rule groups assigned to the active client (or global groups) will be shown.',
                'Click <strong>Run Cleanse</strong> to begin processing.',
            ]},
            { type: 'image', src: '/guides/run-cleanse.png', alt: 'Screenshot of the Cleanse Data page with options selected', caption: 'Configure the date range, dataset type, and rule groups before running.' },

            { type: 'heading', level: 3, text: 'Monitoring Progress' },
            { type: 'paragraph', text: 'The cleanse runs as a <strong>background task</strong>. A progress indicator shows the current status. You can navigate away from the page — you will receive a notification when the cleanse completes.' },
            { type: 'image', src: '/guides/cleanse-progress.png', alt: 'Screenshot of cleanse progress indicator', caption: 'Track progress through the status indicator.' },

            { type: 'heading', level: 3, text: 'Viewing Results' },
            { type: 'paragraph', text: 'Once a cleanse finishes, a summary shows:' },
            { type: 'list', ordered: false, items: [
                'Total records processed',
                'Records modified',
                'Records deleted',
                'Records highlighted for review',
                'Any errors encountered',
            ]},
            { type: 'tip', text: 'After a cleanse completes, head to the <strong>Review</strong> page to inspect and approve the changes.' },
        ],
    },
    {
        id: 'scheduling-cleanses',
        categoryId: 'cleansing',
        title: 'Scheduling Recurring Cleanses',
        summary: 'How to set up automatic cleanse runs on a schedule.',
        estimatedTime: '4 min',
        content: [
            { type: 'heading', level: 2, text: 'Scheduled Cleanses' },
            { type: 'paragraph', text: 'Rather than running cleanses manually each time, you can <strong>schedule them</strong> to run automatically on a recurring basis.' },

            { type: 'heading', level: 3, text: 'Creating a Schedule' },
            { type: 'list', ordered: true, items: [
                'Navigate to <strong>Scheduled Cleanse</strong> from the sidebar.',
                'Click <strong>Create Schedule</strong>.',
                'Select the <strong>client</strong> and <strong>rule groups</strong> to use.',
                'Configure the <strong>frequency</strong> (daily, weekly, monthly).',
                'Set the <strong>date range</strong> behaviour (e.g., "last 7 days" rolling window).',
                'Click <strong>Save Schedule</strong>.',
            ]},
            { type: 'image', src: '/guides/create-schedule.png', alt: 'Screenshot of the schedule creation form', caption: 'Set up a recurring cleanse by choosing the frequency and rule groups.' },

            { type: 'heading', level: 3, text: 'Managing Schedules' },
            { type: 'paragraph', text: 'Existing schedules are listed on the Scheduled Cleanse page. You can <strong>enable/disable</strong>, <strong>edit</strong>, or <strong>delete</strong> them. Each schedule shows when it was last run and when the next run is expected.' },
            { type: 'tip', text: 'Scheduled cleanses run in the background using the Celery task queue. Make sure the Celery worker is running for schedules to execute.' },
        ],
    },

    // ── Review & Approval ──────────────────────────────────────────────
    {
        id: 'reviewing-cleanses',
        categoryId: 'review-approval',
        title: 'How to Review Cleanses',
        summary: 'Walk through the review interface to inspect, approve, or reject cleansed records.',
        estimatedTime: '6 min',
        content: [
            { type: 'heading', level: 2, text: 'Overview' },
            { type: 'paragraph', text: 'After a cleanse run completes, the modified records are placed in a <strong>review queue</strong>. The Review page lets you inspect each change before it becomes final.' },

            { type: 'heading', level: 2, text: 'Accessing the Review Page' },
            { type: 'list', ordered: true, items: [
                'Ensure you have <strong>selected a client</strong> from the Dashboard.',
                'Navigate to <strong>Review</strong> (<code>Alt + 5</code>).',
                'Select the <strong>cleanse run</strong> you want to review from the dropdown or list.',
            ]},
            { type: 'image', src: '/guides/review-page.png', alt: 'Screenshot of the Review page showing cleansed records', caption: 'The Review page lists all changes from the selected cleanse run.' },

            { type: 'heading', level: 3, text: 'Understanding the Review Table' },
            { type: 'paragraph', text: 'Each row in the review table represents a record that was modified during the cleanse. The table shows:' },
            { type: 'list', ordered: false, items: [
                '<strong>Original values</strong> — the data before cleansing.',
                '<strong>New values</strong> — the data after rule application.',
                '<strong>Rule applied</strong> — which rule triggered the change.',
                '<strong>Action taken</strong> — the type of modification (update, delete, split, highlight).',
                '<strong>Status</strong> — whether the change is pending review, approved, or rejected.',
            ]},

            { type: 'heading', level: 3, text: 'Approving and Rejecting Changes' },
            { type: 'list', ordered: true, items: [
                'Review each record\'s original and new values.',
                'To <strong>approve</strong> a change, click the checkmark icon or select the row and click <strong>Approve</strong>.',
                'To <strong>reject</strong> a change (revert to original), click the X icon or use <strong>Reject</strong>.',
                'You can <strong>bulk approve</strong> or <strong>bulk reject</strong> by selecting multiple rows using the checkboxes.',
            ]},
            { type: 'image', src: '/guides/review-actions.png', alt: 'Screenshot showing approve and reject buttons', caption: 'Use the action buttons to approve or reject individual or bulk changes.' },
            { type: 'tip', text: 'Highlighted records (from "highlight" actions in rules) always require manual review and cannot be auto-approved.' },

            { type: 'heading', level: 3, text: 'Filtering and Searching' },
            { type: 'paragraph', text: 'Use the filters at the top of the review table to narrow down records by:' },
            { type: 'list', ordered: false, items: [
                'Action type (update, delete, split, highlight)',
                'Rule group or specific rule',
                'Status (pending, approved, rejected)',
                'Free-text search across fields',
            ]},
        ],
    },
    {
        id: 'approval-periods',
        categoryId: 'review-approval',
        title: 'Approval Periods',
        summary: 'How approval periods lock data for final submission (admin feature).',
        estimatedTime: '3 min',
        content: [
            { type: 'heading', level: 2, text: 'What Are Approval Periods?' },
            { type: 'paragraph', text: 'An <strong>Approval Period</strong> represents a fixed time window during which cleansed data is locked and marked as final. Once an approval period is created, the data within that time range cannot be recleansed or modified.' },
            { type: 'warning', text: 'Only <strong>admin users</strong> can create and manage approval periods.' },

            { type: 'heading', level: 3, text: 'Creating an Approval Period' },
            { type: 'list', ordered: true, items: [
                'Navigate to <strong>Approvals</strong> in the sidebar (admin only).',
                'Click <strong>Create Approval Period</strong>.',
                'Select the <strong>client</strong> and <strong>date range</strong> to lock.',
                'Review the summary showing how many records will be locked.',
                'Click <strong>Approve</strong> to finalise.',
            ]},
            { type: 'image', src: '/guides/approval-period.png', alt: 'Screenshot of the approval period creation form', caption: 'Select the date range to lock down for final approval.' },
            { type: 'tip', text: 'Ensure all records for the period have been reviewed before creating an approval period.' },
        ],
    },

    // ── Analytics ──────────────────────────────────────────────────────
    {
        id: 'viewing-analytics',
        categoryId: 'analytics',
        title: 'Viewing Analytics & Reports',
        summary: 'How to use the analytics dashboard and export cleansing reports.',
        estimatedTime: '3 min',
        content: [
            { type: 'heading', level: 2, text: 'Analytics Dashboard' },
            { type: 'paragraph', text: 'The <strong>Analytics</strong> page provides visual insights into cleansing activity for the selected client and date range.' },

            { type: 'heading', level: 3, text: 'Available Metrics' },
            { type: 'list', ordered: false, items: [
                '<strong>Records processed</strong> — total number of records that have been cleansed.',
                '<strong>Rules fired</strong> — how many times each rule was triggered.',
                '<strong>Actions taken</strong> — breakdown by action type (update, delete, split, highlight).',
                '<strong>Cleanse history</strong> — timeline of cleanse runs with status indicators.',
            ]},
            { type: 'image', src: '/guides/analytics-dashboard.png', alt: 'Screenshot of the analytics dashboard', caption: 'View cleansing activity metrics at a glance.' },

            { type: 'heading', level: 3, text: 'Exporting Reports' },
            { type: 'paragraph', text: 'Click the <strong>Export</strong> button to download a detailed report of cleansing activity. Reports are generated as Excel files and include all modification details.' },
            { type: 'tip', text: 'Use the date range filters to focus the analytics on a specific period.' },
        ],
    },
];

/**
 * Helper: get guides for a given category ID.
 */
export const getGuidesByCategory = (categoryId) =>
    guides.filter((g) => g.categoryId === categoryId);

/**
 * Helper: get a single guide by its slug/id.
 */
export const getGuideById = (id) =>
    guides.find((g) => g.id === id) || null;
