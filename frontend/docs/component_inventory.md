# Component Inventory

## Layout Components

### Sidebar (`components/Sidebar.tsx`)
- Fixed left column, 240px width
- Logo/brand at top with ComplianceOS wordmark
- Navigation items with icons: Dashboard, Documents, Transactions, Anomalies, Reconciliation, Reports, Settings
- Active state: left accent bar + subtle bg highlight
- Bottom: user avatar + org name
- No scrollbar — fits viewport

### CopilotPanel (`components/CopilotPanel.tsx`)
- Fixed right column, 320px width
- AI Compliance Copilot header with brain icon
- Scrollable conversation area
- Message bubbles: user (right) + AI (left) with dot indicator
- Input bar at bottom with send button
- Empty state: welcome message with suggested queries

## Data Display Components

### KpiCard (`components/KpiCard.tsx`)
- Floating metric panel with label, value, trend indicator
- Subtle background: `--bg-surface`, bordered, rounded
- Value in large `--text-3xl` weight
- Optional trend arrow + percentage
- Icon slot top-left
- Hover: lift 2px, deeper shadow

### ComplianceScore (`components/ComplianceScore.tsx`)
- Radial/circular score visualization
- SVG-based arc gauge (0-100)
- Color transitions: red (< 50) → amber (< 75) → green (≥ 75)
- Score number centered inside arc
- Subtle animation on mount (arc draws in)
- Label below: "Compliance Score"

### TransactionTable (`components/TransactionTable.tsx`)
- Full-width data table
- Header row: sticky, subtle bottom border
- Row hover: background shift
- Severity badges using severity tokens
- Transaction type: SALE badge (green) / EXPENSE badge (red)
- Empty state: illustration + message
- Responsive: horizontal scroll on mobile

### AnomalyCard (`components/AnomalyCard.tsx`)
- Floating card per anomaly
- Severity indicator: left colored bar (green/amber/red)
- Description text
- Resolved state: strikethrough + muted
- Hover: subtle lift

### ActivityFeed (`components/ActivityFeed.tsx`)
- Vertical timeline layout
- Each item: timestamp + icon + description
- Latest at top
- Scrollable within panel
- Empty: "No recent activity"

## Interactive Components

### UploadArea (`components/UploadArea.tsx`)
- Drag & drop zone with dashed border
- File type indicators below
- Upload progress: animated bar
- States: idle, dragging (border glows), uploading (progress bar), success (check mark), error (red message)
- Accepts: PDF, PNG, JPG, CSV, TXT

### LoadingSkeleton (`components/LoadingSkeleton.tsx`)
- Animated pulse shimmer
- Variants: card, table-row, metric, circle
- Respects `prefers-reduced-motion`

## Composite States

Every component handles:

| State | Implementation |
|-------|---------------|
| Loading | Skeleton shimmer matching component shape |
| Empty | Centered message with muted icon + description |
| Error | Red-tinted card with error icon + retry button |
| Success | Normal content with optional subtle confirmation |
