# HotelTech Assist — User Guide

This guide explains the main workflows available to the four organisational roles in HotelTech Assist: Staff, Technician, Manager and Administrator. It describes the current academic prototype as implemented; available actions depend on the signed-in user's role and, for Technicians, request assignment.

> **Prototype notice:** HotelTech Assist is an academic demonstration system, not a live hotel service platform. Use only synthetic or otherwise authorised test data. Do not enter guest, payment, employee-sensitive or other real operational information.

## 1. Sign in and navigate

Open the application login page at `/accounts/login/` and sign in with the account credentials supplied by the project administrator.

After signing in, the navigation provides:

| Page | Route | Availability |
|---|---|---|
| Support Requests | `/support/` | All four roles |
| New Request | `/support/create/` | All four roles |
| Assets | `/assets/` | All four roles |
| Management Dashboard | `/support/dashboard/` | Manager and Administrator |
| Account Security | `/accounts/security/` | Manager and Administrator |
| Django Administration | `/admin/` | Only accounts with Django staff status and the required Django admin permissions (or superuser access) |

The session bar displays the signed-in username, work email, organisational role and department when those values are present. Use **Sign Out** to end the session.

A user's organisational **Administrator** role does not by itself grant access to Django's separate administration site. That site also checks Django's `is_staff` flag and its own permissions.

## 2. Support requests

### Submit a request

All four organisational roles can submit a support request:

1. Open **New Request**.
2. Select the hotel location where the issue occurred.
3. Optionally select the related asset. The asset list is filtered to active assets at the selected location. An asset does not have to be selected when the issue is not associated with one registered item.
4. Select a priority: **Low**, **Medium**, **High** or **Critical**.
5. Describe the technology issue clearly and submit the form.

The application records the signed-in user as the reporter and creates an activity entry noting that the request was submitted. After submission, the request detail page displays its identifier, location, asset (if selected), priority, status, assigned Technician (if any), description and activity history.

### Find and review requests

Open **Support Requests** to see the requests available to your role. The list can be sorted by location, related asset, priority, status or assigned Technician. Results are paginated, with up to 20 requests per page. Select **View** to open a request.

Request visibility is role-based:

- **Staff:** requests reported by the signed-in Staff member.
- **Technician:** requests currently assigned to the signed-in Technician.
- **Manager and Administrator:** all support requests.

A Technician will not see a request in their list unless it is assigned to them. Managers and Administrators can assign or remove Technician assignments from the request detail page.

### Update a request

Technicians can update requests assigned to them. Managers and Administrators can update all requests. Staff can review their own requests but cannot change their priority or status, assign a Technician, or add activity notes.

**Change priority**

1. Open the request.
2. Select **Update Priority**.
3. Choose Low, Medium, High or Critical.
4. Enter the reason for the change and submit.

A reason is required. The change is recorded in the request activity history. A closed request's priority cannot be changed. Technicians can change priority only while the request remains assigned to them.

**Change status**

1. Open the request.
2. Select **Update Status**.
3. Choose one of the status transitions currently offered.
4. Enter update notes and submit.

The application records the status change and its notes in the activity history. Available transitions depend on the user's role and the request's current status:

| Current status | Technician can set | Manager / Administrator can set |
|---|---|---|
| Open | In Progress, On Hold | In Progress, On Hold |
| In Progress | On Hold, Resolved | On Hold, Resolved |
| On Hold | In Progress, Resolved | In Progress, Resolved |
| Resolved | No further transition | In Progress, Closed |
| Closed | No further transition | No further transition |

A Technician can update status only while the request is assigned to them. Closed is a terminal status in the current workflow.

**Assign a Technician (Manager / Administrator only)**

1. Open the request and select **Assign Technician**.
2. Choose an active Technician account, or choose **Unassigned** to remove the current assignment.
3. Submit the change.

The assignment change is recorded in the activity history. Assignment is available to Managers and Administrators; Staff and Technicians cannot assign work.

**Record an activity note (Technician / Manager / Administrator)**

Use **Record Activity** on the request detail page to add a note. Activity notes are added to the request history under the signed-in user's account. Staff can view the activity history for their own requests but cannot add notes.

## 3. Asset register

All four roles can open **Assets** to browse the technology asset register. The list supports search by asset tag, category or location, sorting by asset tag, category, location or operational status, and pagination of up to 20 assets per page.

Select an asset tag to review its category, location, operational status and associated support request history. The history shown is restricted by role:

- **Staff:** requests they reported that relate to the asset.
- **Technician:** requests assigned to them that relate to the asset.
- **Manager and Administrator:** all requests associated with the asset.

Managers and Administrators can register a new asset or edit an existing asset. The asset form records an asset tag, category, hotel location and operational status. Asset tags must be unique. Available operational statuses are **Active**, **Under maintenance**, **Inactive** and **Retired**.

There is no asset deletion workflow in the current interface. Assets that are no longer in service should be represented with an appropriate operational status rather than removed from the register.

## 4. Management dashboard (Manager / Administrator)

The Management Dashboard provides an overview of support operations and registered assets. It includes:

- Support request totals and summaries by priority and status.
- Counts of active, under-maintenance, inactive and retired assets.
- High- and critical-priority active request counts, and unassigned active request counts.
- Request distribution across the five locations with the highest request volumes.
- Recent support requests and recent request activity.
- A repeated-incident view for assets linked to two or more support requests.

Dashboard tables support sorting and pagination. The repeated-incident view counts recorded requests associated with an asset. It is a historical reporting indicator only; it does not predict failures, diagnose faults or identify root causes.

## 5. Account security (Manager / Administrator)

The Account Security page provides visibility of locked accounts and recorded security events. Managers and Administrators can review the locked-account list and filter security event history by event type, username and date range. Event history is paginated.

The account-unlock permissions differ by role:

- **Manager:** can unlock active, locked Staff and Technician accounts.
- **Administrator:** can unlock any active, locked account.

To unlock an account, enter a reason of at least 10 characters and submit the unlock form. The action resets the account's failed-login counter and is recorded as an account security event. Managers cannot unlock Manager or Administrator accounts. An inactive account requires separate Administrator review; it cannot be unlocked through this action alone.

The prototype applies automatic account lockout after five failed login attempts within a rolling 15-minute window. It also limits login submissions to 120 requests per source IP within a rolling five-minute window. A session expires after 30 minutes of inactivity. These controls do not replace appropriate deployment security or an organisation's identity-management process.

## 6. Role permissions at a glance

| Capability | Staff | Technician | Manager | Administrator |
|---|:---:|:---:|:---:|:---:|
| Submit a support request | Yes | Yes | Yes | Yes |
| View own reported requests | Yes | — | Yes | Yes |
| View requests assigned to the user | — | Yes | Yes | Yes |
| View all support requests | — | — | Yes | Yes |
| Update priority | — | Assigned only | Yes | Yes |
| Update status | — | Assigned only | Yes | Yes |
| Assign / unassign Technicians | — | — | Yes | Yes |
| Add request activity notes | — | Yes | Yes | Yes |
| Browse assets and permitted request history | Yes | Yes | Yes | Yes |
| Register / edit assets | — | — | Yes | Yes |
| Management Dashboard | — | — | Yes | Yes |
| Account Security dashboard | — | — | Yes | Yes |
| Unlock accounts through Account Security | — | — | Staff / Technician only | Any active locked account |

A Django superuser bypasses the organisational role checks in the application. This is an elevated development/administration account, not a fifth organisational role.

## 7. Troubleshooting and access issues

| Situation | What to check |
|---|---|
| Sign-in fails | Check the username and password. If the account is locked, contact a Manager or Administrator. |
| A request is not visible | Staff see requests they reported; Technicians see requests assigned to them. Ask a Manager or Administrator to check the assignment if required. |
| A Technician cannot update a request | Confirm the request is assigned to that Technician and is not closed. |
| Priority cannot be changed | Closed requests cannot have their priority changed. A reason is required for a priority update. |
| An asset is missing from the request form | Only active assets at the selected location are available for selection. The asset field is optional. |
| An account cannot be unlocked | Managers can unlock Staff and Technician accounts only. Inactive accounts require separate Administrator review. |
| A page is access denied | The action may be restricted to another role. Contact a Manager or Administrator to review the user's assigned role and permissions. |

For installation, database setup and development commands, refer to the [Developer Installation Guide](INSTALLATION.md). For the project's scope, architecture overview and technical limitations, refer to the [README](../README.md).
