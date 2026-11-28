# HotelTech Assist — Use-Case View

This document describes the use cases supported by the current HotelTech Assist implementation. The actors and permissions are based on the application routes, view-level role checks, forms and the project [User Guide](USER_GUIDE.md).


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

Staff can submit requests, view the requests they reported, and browse assets. Request details and asset-related request history are restricted to requests reported by the signed-in Staff member. Staff cannot update priorities or statuses, assign Technicians, or add activity notes.

```mermaid
flowchart TB
    Staff{{"«actor»<br/><b>Staff</b>"}}

    subgraph System["HotelTech Assist"]
        subgraph Session["Authentication"]
            SignIn([Sign in /<br/>sign out])
        end

        subgraph Requests["Support Requests"]
            Submit([Submit support<br/>request])
            Own([View own reported<br/>requests])
            Detail([View request details<br/>and activity history])
        end

        subgraph Assets["Asset Register"]
            Browse([Browse asset<br/>register])
            AssetDetail([View asset details and<br/>permitted request history])
        end
    end

    Staff --- Session
    Staff --- Requests
    Staff --- Assets
```

### 2.2 Technician

Technicians can update priority and status, and record activity notes, only for requests currently assigned to them. Closed requests cannot have their priority changed. Available status transitions are restricted by the current status and the Technician workflow in [Section 4](#4-workflow-constraints-represented-by-the-use-cases). Asset-related request history is limited to requests assigned to the signed-in Technician.

```mermaid
flowchart TB
    Technician{{"«actor»<br/><b>Technician</b>"}}

    subgraph System["HotelTech Assist"]
        subgraph Session["Authentication"]
            SignIn([Sign in /<br/>sign out])
        end

        subgraph Requests["Support Requests"]
            Submit([Submit support<br/>request])
            Assigned([View currently<br/>assigned requests])
            Detail([View request details<br/>and activity history])
            Priority([Update priority of<br/>assigned request])
            Status([Update status of<br/>assigned request])
            Note([Record activity note<br/>on assigned request])
        end

        subgraph Assets["Asset Register"]
            Browse([Browse asset<br/>register])
            AssetDetail([View asset details and<br/>permitted request history])
        end
    end

    Technician --- Assets
    Technician --- Requests
    Technician --- Session
```

### 2.3 Manager

Managers can review and manage all requests, update priorities and permitted statuses, record activity, and assign or unassign Technicians. They can browse all asset records, register and edit assets, and access the Management Dashboard and Account Security dashboard. Managers can unlock active, locked Staff and Technician accounts only.

```mermaid
flowchart TB
    Manager{{"«actor»<br/><b>Manager</b>"}}

    subgraph System["HotelTech Assist"]
        subgraph Session["Authentication"]
            SignIn([Sign in /<br/>sign out])
        end

        subgraph Requests["Support Requests"]
            Submit([Submit support<br/>request])
            All([View all support<br/>requests])
            Detail([View request details<br/>and activity history])
            Priority([Update request<br/>priority])
            Status([Update request<br/>status])
            Note([Record request<br/>activity note])
            Assign([Assign / unassign<br/>Technician])
        end

        subgraph Assets["Asset Register"]
            Browse([Browse asset<br/>register])
            AssetDetail([View asset details<br/>and request history])
            Register([Register<br/>asset])
            EditAsset([Edit<br/>asset])
        end

        subgraph Admin["Management & Security"]
            Dashboard([View Management<br/>Dashboard])
            Security([Review locked accounts<br/>and security events])
            Unlock([Unlock active Staff /<br/>Technician account])
        end
    end

    Manager --- Session
    Manager --- Requests
    Manager --- Assets
    Manager --- Admin
```

### 2.4 Administrator

Administrators have the same operational capabilities as Managers. Their account-unlock authority is broader: they can unlock any active, locked account. Inactive accounts cannot be unlocked through this workflow and require separate Administrator review.

```mermaid
flowchart TB
    Administrator{{"«actor»<br/><b>Administrator</b>"}}

    subgraph System["HotelTech Assist"]
        subgraph Session["Authentication"]
            SignIn([Sign in /<br/>sign out])
        end

        subgraph Requests["Support Requests"]
            Submit([Submit support<br/>request])
            All([View all support<br/>requests])
            Detail([View request details<br/>and activity history])
            Priority([Update request<br/>priority])
            Status([Update request<br/>status])
            Note([Record request<br/>activity note])
            Assign([Assign / unassign<br/>Technician])
        end

        subgraph Assets["Asset Register"]
            Browse([Browse asset<br/>register])
            AssetDetail([View asset details<br/>and request history])
            Register([Register<br/>asset])
            EditAsset([Edit<br/>asset])
        end

        subgraph Admin["Management & Security"]
            Dashboard([View Management<br/>Dashboard])
            Security([Review locked accounts<br/>and security events])
            Unlock([Unlock any active<br/>locked account])
        end
    end

    Administrator --- Session
    Administrator --- Requests
    Administrator --- Assets
    Administrator --- Admin
```

## 3. Management and account-security use cases

The Manager and Administrator diagrams above include the management and account-security interactions. The following details clarify what those interactions provide:

- **Management Dashboard:** review support-request and asset summaries, high-priority and unassigned active request counts, request distribution by location, recent requests and activity, and repeated-incident counts by asset.
- **Account Security dashboard:** review locked accounts and security-event history. Event history can be filtered by event type, username and date range.
- **Manager account-unlock authority:** a Manager can unlock an active, locked Staff or Technician account only.
- **Administrator account-unlock authority:** an Administrator can unlock any active, locked account. An inactive account cannot be unlocked through this action and requires separate Administrator review.
- **Unlock requirements:** an unlock reason of at least 10 characters is required. The action resets the failed-login counter and creates an account-security event.

## 4. Workflow constraints represented by the use cases

### Support-request status transitions

The application restricts status transitions according to the request's current status and the user's organisational role. Technicians can update only requests currently assigned to them. Managers and Administrators have broader status-management permissions, including reopening resolved requests and closing them. Closed requests are terminal and cannot be transitioned further.

For the complete role-based transition matrix, see [Support requests](USER_GUIDE.md#2-support-requests) in the [User Guide](USER_GUIDE.md).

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

1. [User Guide](USER_GUIDE.md) — documented role workflows, visibility, permissions and status transitions.
2. `config/urls.py`, `support/urls.py`, `inventory/urls.py` and the corresponding view modules — implemented routes and access controls.
3. `accounts/permissions.py` and `accounts/views.py` — organisational role checks and account-unlock rules.
4. `support/forms.py` and `inventory/forms.py` — validation and available form actions.

The diagrams describe current application behaviour. They do not imply that every use case is available to every role, nor that the prototype is integrated with live hotel systems.
