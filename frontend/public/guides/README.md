# Guide Screenshots

Place guide screenshots in this directory. They are referenced from `frontend/src/pages/guides/guidesData.js` using paths like `/guides/layout-overview.png`.

These files are served from the Vite `public/` directory, so they are available at the root URL path.

## Expected Images

| File name | Used in guide |
|---|---|
| `layout-overview.png` | Navigating the Application |
| `breadcrumbs.png` | Navigating the Application |
| `client-selection.png` | Selecting a Client |
| `upload-dropzone.png` | How to Upload Jobs |
| `snowflake-ingestion.png` | How to Upload Jobs |
| `rule-hierarchy.png` | Creating Rule Groups & Rules |
| `create-rule-group.png` | Creating Rule Groups & Rules |
| `condition-builder.png` | Creating Rule Groups & Rules |
| `ai-rule.png` | Creating Rule Groups & Rules |
| `assign-rule-group.png` | Managing Rule Groups |
| `run-cleanse.png` | How to Run a Cleanse |
| `cleanse-progress.png` | How to Run a Cleanse |
| `create-schedule.png` | Scheduling Recurring Cleanses |
| `review-page.png` | How to Review Cleanses |
| `review-actions.png` | How to Review Cleanses |
| `approval-period.png` | Approval Periods |
| `analytics-dashboard.png` | Viewing Analytics & Reports |

The `GuideContentRenderer` component gracefully handles missing images by showing a descriptive placeholder.
