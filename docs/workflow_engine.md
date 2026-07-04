# Workflow Engine

## Architecture

The workflow engine implements a configurable state machine that drives compliance operations.

### Workflow Definition
Each workflow type has a definition with:
- States (e.g., OPEN, IN_PROGRESS, RESOLVED, ESCALATED)
- Allowed transitions
- Required approvals per transition
- SLA timer per state
- Escalation rules

### Workflow Types

| Workflow | Trigger | States | Expected Resolution |
|----------|---------|--------|-------------------|
| Missing Invoice | Bank payment without matching invoice | NEW → AWAITING_VENDOR → FOLLOW_UP → RESOLVED / ESCALATED | Invoice obtained or marked as non-taxable |
| GST Mismatch | Anomaly detection rule | NEW → INVESTIGATING → AWAITING_VENDOR → RESOLVED / ESCALATED | Rate corrected or documented |
| Vendor Registration | New vendor detected without GSTIN | NEW → VERIFYING → DOCUMENTS_REQUESTED → COMPLETED / ESCALATED | GSTIN verified |
| Filing Readiness | Monthly trigger | NEW → PREPARING → REVIEW → APPROVED / REJECTED | Filing package approved |

### State Machine Model

```
[Upload Invoice] → [Extract Data] → [Check Anomalies]
                                         ↓
                              ┌──── Anomaly? ────┐
                              YES                 NO
                              ↓                    ↓
                    [Create Workflow]        [Mark Complete]
                              ↓
                    ┌─── 4 workflow types ───┐
                    ↓                        ↓
              [Assign Owner]           [Set SLA]
                    ↓                        ↓
              [Track States] → [Escalate if breached]
```

## Schema

### WorkflowDefinition
| Field | Type | Description |
|-------|------|-------------|
| id | UUID | Primary key |
| org_id | FK | Tenant |
| workflow_type | enum | Type identifier |
| name | string | Human-readable name |
| states | JSON | Array of state objects |
| transitions | JSON | Allowed state transitions |
| created_at | datetime | |

### WorkflowInstance
| Field | Type | Description |
|-------|------|-------------|
| id | UUID | Primary key |
| org_id | FK | Tenant |
| workflow_def_id | FK | Definition |
| entity_type | string | transaction, document, anomaly |
| entity_id | string | ID of related entity |
| current_state | string | Current state |
| assigned_to | FK User | Current owner |
| priority | enum | critical, high, medium, low |
| sla_deadline | datetime | SLA deadline |
| escalated | boolean | Whether escalated |
| created_at | datetime | |
| completed_at | datetime | Null until resolved |

### Task
| Field | Type | Description |
|-------|------|-------------|
| id | UUID | Primary key |
| org_id | FK | Tenant |
| workflow_id | FK | Parent workflow |
| title | string | Task description |
| assigned_to | FK User | Assignee |
| priority | enum | critical, high, medium, low |
| status | enum | open, in_progress, done, cancelled |
| due_date | datetime | Deadline |
| completed_at | datetime | |
