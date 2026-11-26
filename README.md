<p align="center">
  <img src="support/static/support/images/brand/hoteltech-assist-logo.webp" alt="HotelTech Assist" width="260">
</p>

<p align="center">
  <strong>Hotel technology support and asset management in one role-aware workspace.</strong>
</p>

<p align="center">
  Academic Industry Project Prototype · Python · Django · PostgreSQL
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.14.7-3776AB?logo=python&logoColor=white" alt="Python 3.14.7">
  <img src="https://img.shields.io/badge/Django-6.1.3-092E20?logo=django&logoColor=white" alt="Django 6.1.3">
  <img src="https://img.shields.io/badge/PostgreSQL-18.7-4169E1?logo=postgresql&logoColor=white" alt="PostgreSQL 18.7">
  <img src="https://img.shields.io/badge/Status-Academic%20Prototype-6B7280" alt="Academic Prototype">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-2F6F44" alt="MIT License"></a>
</p>

> [!IMPORTANT]
> **HotelTech Assist is an academic industry-project prototype.** It demonstrates an internal hotel technology support and asset-management workflow. It is not a production hotel system. Use only synthetic or otherwise authorised test data.

## Contents

- [Overview](#overview)
- [Key capabilities](#key-capabilities)
- [User roles](#user-roles)
- [Technology stack](#technology-stack)
- [Application structure](#application-structure)
- [Getting started](#getting-started)
- [Documentation](#documentation)
- [Testing](#testing)
- [Security overview](#security-overview)
- [Scope and limitations](#scope-and-limitations)
- [Third-party visual assets](#third-party-visual-assets)
- [Licensing](#licensing)

## Overview

HotelTech Assist is a web-based internal technology support prototype designed around the operational needs of a hotel environment.

The application provides a central place for hotel employees to submit technical support requests, technicians to manage assigned work, and managers to monitor support activity and equipment records.

Built with Django and PostgreSQL, the system combines role-based access, request activity tracking, an equipment register and management-level reporting in a single application.

## Key capabilities

### Support request management

- Submit support requests with a location, description and optional asset reference.
- Track request status through Open, In Progress, On Hold, Resolved and Closed.
- Classify requests using Low, Medium, High and Critical priority levels.
- Assign technicians and update request priorities according to role permissions.
- Record request activity, including assignment, status changes, priority changes and additional updates.
- Restrict request visibility according to the user's role and relationship to the request.

### Asset register

- Register and maintain hotel technology assets.
- Organise assets by category, location and operational status.
- Search, sort and paginate asset records.
- View individual asset details and role-filtered support request history.
- Prevent inactive, under-maintenance or retired assets from being selected for new support requests.

### Management dashboard

- Monitor support request and asset information.
- Review high-priority and unassigned active requests.
- Examine request distribution by location.
- Review recent requests and activity.
- Identify assets with multiple recorded support requests.

The repeated-incident indicator is based on the number of support requests associated with an asset. It is a reporting aid, not predictive maintenance, automated fault detection or root-cause analysis.

### Account security

- Apply account-level failed-login protection and IP-based login request throttling.
- Record account security events for monitoring and review.
- Provide authorised Managers and Administrators with account security controls.
- Enforce session, cookie, CSRF and browser security protections.
- Display custom access-denied, not-found and server-error pages.

## User roles

The application defines four organisational roles:

| Role | Main access |
|---|---|
| **Staff** | Submit support requests, view requests they reported, and access asset information. |
| **Technician** | View assigned requests, update permitted request information, record activity and access asset information. |
| **Manager** | View and manage support operations, assign technicians, manage assets and access account security controls. |
| **Administrator** | Perform management-level operations and access account security controls. Access to Django's built-in administration also requires Django staff or superuser status. |

Django superuser accounts also receive the elevated permissions provided by the application's role-checking logic.

## Technology stack

| Component | Technology |
|---|---|
| Language | Python 3.14.7 development environment |
| Web framework | Django 6.1.3 |
| Database | PostgreSQL 18.7 development environment |
| Database adapter | Psycopg 3.3.9 |
| Configuration | python-dotenv |
| Automated testing | pytest, pytest-django and pytest-xdist |

Package versions are pinned in [`requirements.txt`](requirements.txt). The Python and PostgreSQL versions above describe the development environment used for this project; they are not a formal compatibility matrix.

## Application structure

The project is organised into four primary Django applications:

```text
HotelTech-Assist/
│
├── accounts/       Custom user model, roles, permissions
│                   and account security
│
├── config/         Django settings, URL configuration
│                   and shared application utilities
│
├── inventory/      Asset register, asset management
│                   and reference/demo data commands
│
├── support/        Support requests, activity records,
│                   management dashboard and interface
│
├── manage.py       Django management entry point
├── pytest.ini      pytest configuration
└── requirements.txt
                    Pinned Python dependencies
```

## Getting started

The application is configured through a local `.env` file containing the Django secret key and PostgreSQL connection settings. This file is excluded from version control.

For the complete Windows and PowerShell setup process, including PostgreSQL configuration, environment variables, database migrations, initial reference data, administrator creation and optional synthetic demonstration data, see the [Developer Installation Guide](docs/INSTALLATION.md).

The local development server must be started with:

```powershell
python manage.py runserver --insecure
```

`DEBUG` is disabled in the project settings. The `--insecure` option is used here to serve static files with Django's development server; it does not make the development server suitable for production.

## Documentation

- [Developer Installation Guide](docs/INSTALLATION.md) — prerequisites, environment configuration, database setup and local execution.
- [User Guide](docs/USER_GUIDE.md) — application workflows and permissions for Staff, Technicians, Managers and Administrators.
- [Database Entity-Relationship Diagram](docs/ERD.md) — as-built database structure, including application entities, primary and foreign keys, relationships, constraints and Django authentication integration.
- [Application Architecture](docs/ARCHITECTURE.md) — as-built system components, request flow, middleware, application responsibilities, security controls and database integration.
- [Use-Case Diagram](docs/USE_CASES.md) — system actors and their supported interactions across Staff, Technicians, Managers and Administrators.
- [Requirements-to-Test Traceability Matrix](docs/TRACEABILITY_MATRIX.md) — mapping between project requirements, implementation areas and verification tests.

## Testing

Run the automated test suite in parallel from the project root (automatically scaled to available CPU cores):

```powershell
python -m pytest -q -n auto --dist load --reuse-db
```

If running on a machine with limited memory or PostgreSQL connection limits, use the single-process fallback:

```powershell
python -m pytest -q
```

Additional Django and environment checks:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python -m pip check
python manage.py collectstatic --dry-run --noinput
git diff --check
```

The project uses pytest-django for Django test integration and pytest-xdist for parallel test execution.

## Security overview

Security controls implemented in the prototype include:

- **Account lockout:** five failed login attempts within the configured 15-minute window.
- **IP-based login throttling:** up to 120 login requests per source IP within a five-minute window.
- **Session protection:** session expiry after 30 minutes of inactivity.
- **Request protection:** Django authentication, CSRF middleware and role-based view permissions.
- **Browser protections:** Content Security Policy, clickjacking protection and additional security headers.
- **Security auditing:** recorded login and account-security events.
- **Trusted proxy handling:** forwarded client information is considered only when the connecting proxy belongs to a configured trusted network.

HTTPS, secure-cookie and HSTS settings must be configured appropriately for the deployment environment. Do not enable HTTPS redirection or HSTS settings for the local HTTP development server.

## Scope and limitations

HotelTech Assist is a prototype intended to demonstrate an internal hotel technology support workflow.

The current implementation does not provide:

- Integration with live hotel property-management, point-of-sale, electronic-lock or other vendor systems.
- Access to actual hotel, employee or guest records.
- Predictive maintenance or machine-learning-based fault detection.
- Automated root-cause analysis.
- A native mobile application.
- A production deployment, availability or scalability guarantee.

The demonstration dataset is synthetic. Repeated-incident reporting is based on recorded request counts against individual assets and should not be interpreted as evidence that the application can identify the underlying cause of a fault.


## Third-party visual assets

HotelTech Assist includes original visual artwork and selected third-party visual assets.

Original artwork created by the project author, including the HotelTech Assist logo composition and custom error-page illustrations, is covered by the project's MIT License, subject to the rights applicable to any incorporated third-party components.

Third-party assets remain subject to their respective licences and terms. Their inclusion in this repository does not transfer ownership or grant additional permissions beyond those licences.

### Asset attributions

| Application asset | Source and attribution | Licence |
|---|---|---|
| `support/static/support/images/brand/hoteltech-assist-logo.webp` | Original HotelTech Assist logo composition incorporating the [With Icons hotel icon](https://github.com/withevergrow/withicons). | MIT (original composition and incorporated icon, under their respective copyright notices) |
| `support/static/support/images/favicons/*` | Derived from the HotelTech Assist logo composition. | MIT (subject to the incorporated With Icons component notice) |
| `support/static/support/images/errors/403-access-denied.webp` | Original project artwork. | MIT |
| `support/static/support/images/errors/404-not-found.webp` | Original project artwork. | MIT |
| `support/static/support/images/errors/500-server-error.webp` | Original project artwork. | MIT |
| `support/static/support/images/login/login-illustration.webp` | Photo by [Sasun Bughdaryan](https://unsplash.com/@sasun1990) on [Unsplash](https://unsplash.com/photos/a-combination-lock-rests-on-a-computer-keyboard-WUJmdr8pNwk). | Unsplash License |
| `support/static/support/images/forms/add-edit-assets.webp` | Photo by [Kevin Ache](https://unsplash.com/@kevinache) on [Unsplash](https://unsplash.com/photos/a-rack-of-servers-in-a-server-room-2JJ3wBHu4_0). | Unsplash License |
| `support/static/support/images/forms/support-request.webp` | Photo by [Pakata Goh](https://unsplash.com/@pakata) on [Unsplash](https://unsplash.com/photos/smartphone-on-keyboard-dock-Gt1OIaxJe_A). | Unsplash License |

### Asset licensing conditions

- Original project artwork is covered by the MIT License, provided the project author holds the necessary rights to grant that licence.
- The incorporated With Icons component retains its own copyright and MIT licence notice.
- Unsplash photographs remain subject to the Unsplash License. Attribution is not required by that licence, but is provided here as a courtesy.
- Third-party assets must not be treated as original HotelTech Assist artwork or as being independently relicensed under the project's MIT License.
- Reuse of third-party assets must comply with the relevant original licence and any applicable restrictions.

For complete third-party copyright notices, attribution details and licence information, see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

## Licensing

Original source code, project documentation and original artwork created by `aaalex-yz` for HotelTech Assist are licensed under the [MIT License](LICENSE), to the extent that the author holds the rights necessary to grant that licence.

This licence does not replace or override the licences applicable to third-party components, photographs, software dependencies or other third-party materials.

See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) for third-party copyright notices, attributions and applicable licence information.