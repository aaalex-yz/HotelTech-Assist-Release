<p align="center">
  <img src="support/static/support/images/brand/hoteltech-assist-logo.png" alt="HotelTech Assist" width="260">
</p>

<h1 align="center">HotelTech Assist</h1>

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
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT%20(code%20only)-2F6F44" alt="MIT License for original code and documentation only"></a>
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
- [Acceptance Testing and Accessibility Review](docs/ACCEPTANCE_AND_ACCESSIBILITY.md) — acceptance-test outcomes, evidence and manual accessibility review findings.
- [Demonstration Workflow](docs/DEMONSTRATION_WORKFLOW.md) — final demonstration sequence, role-specific scenarios and key application workflows.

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

HotelTech Assist includes third-party icons and illustrations for demonstration and academic evaluation purposes. These visual assets were sourced from Flaticon and Storyset (Freepik), then adapted for the prototype's visual presentation. They are not original artwork created by the project author.

The original artwork and any permitted adaptations remain subject to the respective providers' terms. They are **excluded from the project's MIT License**. The presence of an attribution or a local copy in this private development repository does not grant other users permission to extract, redistribute, sublicense, resell or independently reuse the artwork.

### Asset attributions

| Application asset | Original source and attribution |
|---|---|
| `support/static/support/images/brand/hoteltech-assist-logo.png` | [Online Accommodation icon — Mobile hotel booking icons created by Vectorslab from Flaticon](https://www.flaticon.com/free-icon/online-accommodation_14665312) |
| `support/static/support/images/favicons/*` | Favicon files converted from the HotelTech Assist logo above; the same Vectorslab / Flaticon attribution applies. |
| `support/static/support/images/errors/403-access-denied.webp` | [403 Error Forbidden — Storyset / Freepik](https://storyset.com/illustration/403-error-forbidden/amico#FFC100FF) |
| `support/static/support/images/errors/404-not-found.webp` | [404 Error with a Tired Person — Storyset / Freepik](https://storyset.com/illustration/404-error-with-a-tired-person/pana#FFC100FF) |
| `support/static/support/images/errors/500-server-error.webp` | [500 Internal Server Error — Storyset / Freepik](https://storyset.com/illustration/500-internal-server-error/amico#FFC100FF) |
| `support/static/support/images/login/login-illustration.webp` | [Hotel Booking — Storyset / Freepik](https://storyset.com/illustration/hotel-booking/amico#FFC100FF&hide=speech-bubble-1) |
| `support/static/support/images/forms/support-request.webp` | [Active Support — Storyset / Freepik](https://storyset.com/illustration/active-support/pana#407BFFFF) |
| `support/static/support/images/forms/add-edit-assets.webp` | [Web Devices — Storyset / Freepik](https://storyset.com/illustration/web-devices/rafiki) |

### Demonstration asset conditions

- These graphics are included in the private development version to support the academic demonstration and evaluation of the prototype.
- Their inclusion does not transfer ownership of the original artwork to HotelTech Assist or its author.
- The project author does not grant a licence to extract, redistribute, sublicense, resell or independently reuse these third-party assets or their derivatives.
- Anyone creating a fork, copy or derivative project must independently obtain the necessary rights for any third-party assets they intend to use, or remove and replace them with assets they are authorised to use.
- Before publishing or redistributing a version of the source code, ensure that third-party assets are excluded unless separate written permission or an applicable licence expressly allows their distribution.
- The project's MIT License does not override the terms applicable to these graphics.

For the applicable conditions, consult the original [Flaticon terms](https://www.flaticon.com/legal/) and [Storyset terms of use](https://storyset.com/terms), along with the specific licence information supplied for each downloaded asset.

## Licensing

The original source code and original project documentation authored by `aaalex-yz` are licensed under the [MIT License](LICENSE).

**Licence scope:** The MIT License applies only to original project materials for which the author holds the necessary rights to grant the licence. It does not apply to the third-party visual assets listed above or to third-party software dependencies. Those materials remain subject to their respective licences and terms.

The MIT License does not grant rights to the HotelTech Assist third-party logo, illustrations or favicon files. See [Third-party visual assets](#third-party-visual-assets) for attribution and reuse conditions.
