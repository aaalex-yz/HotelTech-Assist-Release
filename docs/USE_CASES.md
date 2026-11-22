# HotelTech Assist — Use-Case View

This document describes the use cases supported by the current HotelTech Assist implementation. The actors and permissions are based on the application routes, view-level role checks, forms and the project User Guide.

> **Prototype notice:** HotelTech Assist is an academic industry-project prototype, not a live hotel service platform. Use only synthetic or otherwise authorised test data.

## 1. Actors and system boundary

The application defines four organisational actors:

| Actor | Description |
|---|---|
| **Staff** | Submits support requests, views requests they reported, and browses the asset register. |
| **Technician** | Works on requests currently assigned to them, records activity, and browses the asset register. |
| **Manager** | Oversees support operations, manages assignments and assets, reviews security information, and performs permitted account unlocks. |
| **Administrator** | Has the Manager's operational capabilities and broader account-unlock authority. |

The diagrams below use GitHub-compatible Mermaid flowcharts with UML-inspired actor and use-case shapes. Each organisational role has its own diagram to keep actor-to-action relationships easy to trace. Plain association lines are used instead of directional arrows, matching the usual relationship style in UML use-case diagrams. These remain UML-inspired views rather than a formal UML notation export.

## 2. Role-specific support and asset use cases

Each diagram shows only one organisational actor. This avoids the dense web of crossing connections that can occur when all four roles are placed in a single diagram. The actor appears outside the HotelTech Assist boundary; the available use cases appear inside it.

### 2.1 Staff

```mermaid
flowchart LR
    Staff["«actor» Staff"]

    subgraph System["HotelTech Assist"]
        direction TB
        SignIn([Sign in / sign out])
        Submit([Submit support request])
        Own([View own reported requests])
        Detail([View request details and activity history])
        Browse([Browse asset register])
        AssetDetail([View asset details and permitted request history])
    end

    Staff --- SignIn
    Staff --- Submit
    Staff --- Own
    Staff --- Detail
    Staff --- Browse
    Staff --- AssetDetail
```

Staff can submit requests, view the requests they reported, and browse assets. Request details and asset-related request history are restricted to requests reported by the signed-in Staff member. Staff cannot update priorities or statuses, assign Technicians, or add activity notes.

### 2.2 Technician

```mermaid
flowchart LR
    Technician["«actor» Technician"]

    subgraph System["HotelTech Assist"]
        direction TB
        SignIn([Sign in / sign out])
        Submit([Submit support request])
        Assigned([View currently assigned requests])
        Detail([View request details and activity history])
        Priority([Update priority of assigned request])
        Status([Update status of assigned request])
        Note([Record activity note on assigned request])
        Browse([Browse asset register])
        AssetDetail([View asset details and permitted request history])
    end

    Technician --- SignIn
    Technician --- Submit
    Technician --- Assigned
    Technician --- Detail
    Technician --- Priority
    Technician --- Status
    Technician --- Note
    Technician --- Browse
    Technician --- AssetDetail
```

Technicians can update priority and status, and record activity notes, only for requests currently assigned to them. Closed requests cannot have their priority changed. Available status transitions are restricted by the current status and the Technician workflow in Section 4. Asset-related request history is limited to requests assigned to the signed-in Technician.

### 2.3 Manager

```mermaid
flowchart LR
    Manager["«actor» Manager"]

    subgraph System["HotelTech Assist"]
        direction TB
        SignIn([Sign in / sign out])
        Submit([Submit support request])
        All([View all support requests])
        Detail([View request details and activity history])
        Priority([Update request priority])
        Status([Update request status])
        Note([Record request activity note])
        Assign([Assign / unassign Technician])
        Browse([Browse asset register])
        AssetDetail([View asset details and request history])
        Register([Register asset])
        EditAsset([Edit asset])
        Dashboard([View Management Dashboard])
        Security([Review locked accounts and security events])
        Unlock([Unlock active Staff / Technician account])
    end

    Manager --- SignIn
    Manager --- Submit
    Manager --- All
    Manager --- Detail
    Manager --- Priority
    Manager --- Status
    Manager --- Note
    Manager --- Assign
    Manager --- Browse
    Manager --- AssetDetail
    Manager --- Register
    Manager --- EditAsset
    Manager --- Dashboard
    Manager --- Security
    Manager --- Unlock
```

Managers can review and manage all requests, update priorities and permitted statuses, record activity, and assign or unassign Technicians. They can browse all asset records, register and edit assets, and access the Management Dashboard and Account Security dashboard. Managers can unlock active, locked Staff and Technician accounts only.

### 2.4 Administrator

```mermaid
flowchart LR
    Administrator["«actor» Administrator"]

    subgraph System["HotelTech Assist"]
        direction TB
        SignIn([Sign in / sign out])
        Submit([Submit support request])
        All([View all support requests])
        Detail([View request details and activity history])
        Priority([Update request priority])
        Status([Update request status])
        Note([Record request activity note])
        Assign([Assign / unassign Technician])
        Browse([Browse asset register])
        AssetDetail([View asset details and request history])
        Register([Register asset])
        EditAsset([Edit asset])
        Dashboard([View Management Dashboard])
        Security([Review locked accounts and security events])
        Unlock([Unlock any active locked account])
    end

    Administrator --- SignIn
    Administrator --- Submit
    Administrator --- All
    Administrator --- Detail
    Administrator --- Priority
    Administrator --- Status
    Administrator --- Note
    Administrator --- Assign
    Administrator --- Browse
    Administrator --- AssetDetail
    Administrator --- Register
    Administrator --- EditAsset
    Administrator --- Dashboard
    Administrator --- Security
    Administrator --- Unlock
```

Administrators have the same operational capabilities as Managers. Their account-unlock authority is broader: they can unlock any active, locked account. Inactive accounts cannot be unlocked through this workflow and require separate Administrator review.

## 3. Management and account-security use cases

The Manager and Administrator diagrams above include the management and account-security interactions. The following details clarify what those interactions provide:

- **Management Dashboard:** review support-request and asset summaries, high-priority and unassigned active request counts, request distribution by location, recent requests and activity, and repeated-incident counts by asset.
- **Account Security dashboard:** review locked accounts and security-event history. Event history can be filtered by event type, username and date range.
- **Manager account-unlock authority:** a Manager can unlock an active, locked Staff or Technician account only.
- **Administrator account-unlock authority:** an Administrator can unlock any active, locked account. An inactive account cannot be unlocked through this action and requires separate Administrator review.
- **Unlock requirements:** an unlock reason of at least 10 characters is required. The action resets the failed-login counter and creates an account-security event.

## 4. Workflow constraints represented by the use cases

### Support-request status transitions

| Current status | Technician | Manager / Administrator |
|---|---|---|
| Open | In Progress, On Hold | In Progress, On Hold |
| In Progress | On Hold, Resolved | On Hold, Resolved |
| On Hold | In Progress, Resolved | In Progress, Resolved |
| Resolved | No further transition | In Progress, Closed |
| Closed | No further transition | No further transition |

A Technician must still be assigned to the request when performing a priority or status update. The application rechecks the assignment and current request state while processing the update.

### Authentication and administration qualifications

- Django's built-in `/admin/` site is not automatically available to every organisational Administrator. It separately requires Django staff status and the required Django administration permissions, or superuser access.
- A Django superuser bypasses the application's organisational role checks. This is an elevated account condition, not a fifth organisational role.
- Login protection includes account lockout after five failed attempts within the configured rolling 15-minute window and source-IP throttling of 120 login requests within a rolling five-minute window.

## 5. Use cases intentionally excluded

The following functions are not represented because they are not provided as ordinary user workflows in the current application:

- Self-service user registration or account provisioning.
- Deleting support requests or assets.
- Direct integration with live hotel property-management, point-of-sale, electronic-lock or other vendor systems.
- Automated fault diagnosis, root-cause analysis or predictive maintenance.
- Unlocking inactive accounts through the standard account-unlock action.

## 6. Verification basis

This use-case view was derived from:

1. `docs/USER_GUIDE.md` — documented role workflows, visibility, permissions and status transitions.
2. `config/urls.py`, `support/urls.py`, `inventory/urls.py` and the corresponding view modules — implemented routes and access controls.
3. `accounts/permissions.py` and `accounts/views.py` — organisational role checks and account-unlock rules.
4. `support/forms.py` and `inventory/forms.py` — validation and available form actions.

The diagrams describe current application behaviour. They do not imply that every use case is available to every role, nor that the prototype is integrated with live hotel systems.
