# HotelTech Assist — As-Built Application Architecture

## 1. Purpose and scope

This document describes the architecture implemented in the current HotelTech Assist Django project. It is an as-built view of the application, based on the project settings, URL configuration, application modules, views, forms, middleware and database models.

The application is a server-rendered Django web application backed by PostgreSQL. The browser communicates with Django over HTTP or HTTPS, Django processes requests through its middleware and URL-routing layers, application views and forms enforce workflow and role rules, and Django's ORM reads and writes application data. Django templates render the HTML interface and the browser loads the application's static CSS, JavaScript and image assets.

The architecture does not include a REST API, a separate frontend application, background task workers, microservices, or live integrations with hotel property-management, point-of-sale or electronic-lock systems.

## 2. High-level architecture

```mermaid
flowchart TB
    USER["Hotel employee or authorised administrator"]
    BROWSER["Web browser"]

    subgraph WEBAPP["HotelTech Assist — Django web application"]
        direction TB
        MIDDLEWARE["Django request middleware pipeline\nTrusted-proxy handling · security and CSP\nsessions · common · CSRF · authentication\nmessages · locked-account handling · frame protection"]
        CFG["config project package\nSettings and root URL configuration\nShared table sorting and pagination"]
        ROUTER["Root URL dispatcher\nconfig/urls.py"]

        subgraph APP_LAYER["Installed Django application modules"]
            direction LR
            ACC["accounts\nSecure login and password routes\nRoles and access checks\nAccount lockout and security events"]
            SUP["support\nSupport request workflows\nAssignment and status / priority updates\nActivity history and management dashboard"]
            INV["inventory\nAsset register\nAsset search and details\nAsset registration and maintenance"]
            INV <-->|"Asset references and related request history"| SUP
        end

        DJANGO["Django framework services\nAuthentication · sessions · messages\nAdministration · templates · static files"]
        ORM["Django models and ORM"]
        TEMPLATES["Django template rendering\nServer-generated HTML responses"]
        STATIC["Application static assets\nCSS · JavaScript · images"]
    end

    DB[("PostgreSQL database")]

    USER --> BROWSER
    BROWSER -->|"HTTP / HTTPS request"| MIDDLEWARE
    MIDDLEWARE --> ROUTER
    CFG -. "configures" .-> MIDDLEWARE
    CFG --> ROUTER
    ROUTER --> ACC
    ROUTER --> SUP
    ROUTER --> INV
    ROUTER --> DJANGO
    CFG -. "shared table helpers" .-> SUP
    CFG -. "shared table helpers" .-> INV
    ACC --> ORM
    SUP --> ORM
    INV --> ORM
    DJANGO --> ORM
    ORM <-->|"SQL through Django database backend"| DB
    ACC --> TEMPLATES
    SUP --> TEMPLATES
    INV --> TEMPLATES
    DJANGO --> TEMPLATES
    TEMPLATES -->|"HTML response"| BROWSER
    STATIC -->|"CSS / JavaScript / image requests"| BROWSER
```

The diagram separates the main request path from the framework services used by the application. The three installed Django application modules are `accounts`, `support` and `inventory`. The `config` package is the Django project package: it supplies settings, root URL routing and shared table utilities; it is not a fourth installed application or a separate deployed service. The `inventory` and `support` modules have an explicit cross-module dependency: support requests may reference assets, and asset detail pages retrieve their associated support-request history.

## 3. Main components and responsibilities

| Component | Implemented responsibility | Main source locations |
|---|---|---|
| `config` project package | Project settings, installed application registration, middleware configuration, PostgreSQL connection settings, root URL routing and shared table sorting / pagination helpers. It is a Django project package, not an entry in `INSTALLED_APPS`. | `config/settings.py`, `config/urls.py`, `config/table_sorting.py` |
| `accounts` | Custom `User` model, organisational roles and departments, secure login form, account lockout, IP-based login request throttling, security-event recording, account unlocking and role-checking decorators. | `accounts/models.py`, `accounts/forms.py`, `accounts/permissions.py`, `accounts/middleware.py`, `accounts/views.py`, `accounts/client_ip.py`, `accounts/security.py` |
| `support` | Support request submission and visibility, request details, technician assignment, priority and status changes, activity notes, the management dashboard and custom error responses. | `support/models.py`, `support/forms.py`, `support/views.py`, `support/urls.py`, `support/error_views.py` |
| `inventory` | Asset listing, search, sorting, pagination, asset detail pages, asset registration and asset updates. | `inventory/models.py`, `inventory/forms.py`, `inventory/views.py`, `inventory/urls.py` |
| Django framework services | Authentication, password handling, sessions, messages, administration, template rendering, static-file configuration and database integration. | `config/settings.py`, `config/urls.py`, Django's installed `django.contrib` applications |
| PostgreSQL | Persistent storage for application records and Django-managed authentication, permission, administration and session data. | Django database configuration in `config/settings.py`; schema documented in `docs/ERD.md` |

## 4. Request processing and application flow

1. A user opens the application in a web browser and sends an HTTP or HTTPS request.
2. Django processes the request through the configured middleware sequence. This includes trusted-proxy protocol handling, Django security and Content Security Policy middleware, session and CSRF handling, authentication, messages, locked-account handling and clickjacking protection.
3. `config/urls.py` dispatches the request to the relevant application route. It also exposes Django's built-in administration route and the authentication endpoints.
4. The selected view applies authentication and role checks where required, processes the request and validates submitted data through the relevant Django form.
5. Application views use Django models and the ORM to retrieve or update records in PostgreSQL. Multi-record support-request changes and account-security operations use database transactions where implemented.
6. For page responses, the view passes context to a Django template. Django renders the HTML response, and the browser separately requests the required static assets.

Many application actions use POST requests and Django's CSRF middleware. The application uses Django messages to display success, error and informational feedback after relevant operations.

## 5. Middleware and security controls

Middleware is configured in this order in `config/settings.py`:

| Order | Middleware | Implemented purpose |
|---:|---|---|
| 1 | `TrustedProxyHTTPSMiddleware` | Recognises a forwarded HTTPS protocol only when the immediate connection peer belongs to a configured trusted proxy network. |
| 2 | Django `SecurityMiddleware` | Applies Django's configured HTTP security behaviour. |
| 3 | Django `ContentSecurityPolicyMiddleware` | Applies the configured Content Security Policy. |
| 4 | Django `SessionMiddleware` | Makes session data available to the request and response. |
| 5 | Django `CommonMiddleware` | Applies Django's common request / response handling. |
| 6 | Django `CsrfViewMiddleware` | Provides CSRF protection for unsafe requests. |
| 7 | Django `AuthenticationMiddleware` | Associates the authenticated user with the request, using session authentication. |
| 8 | Django `MessageMiddleware` | Makes the messages framework available to views and templates. |
| 9 | `LockedAccountMiddleware` | Logs out an authenticated user whose account is marked as locked and redirects to the login page. |
| 10 | Django `XFrameOptionsMiddleware` | Applies the configured frame-protection header. |

Additional account protections are implemented in the secure authentication form and account views:

- Account-level lockout after five failed login attempts within the configured rolling 15-minute window.
- Per-source-IP login request throttling at 120 login requests within the configured rolling five-minute window.
- Login attempts and account-security actions are recorded as `AccountSecurityEvent` records.
- Trusted forwarded client-IP information is considered only when the immediate peer is within a configured trusted proxy network.
- Managers and Administrators can access the security dashboard. Account-unlock permissions are further restricted by the role of the actor and target account; Django superusers receive the elevated check in the application logic.
- Session inactivity expiry is configured for 30 minutes. Session and CSRF cookie protections, HTTPS-related settings, security headers and CSP directives are configured in project settings.

HTTPS redirection, secure cookies and HSTS are environment-dependent settings. The local development setup is not presented as a production deployment.

## 6. Application routes

The root URL configuration groups the primary application routes as follows:

| Route prefix | Main functions |
|---|---|
| `/accounts/` | Custom login, logout, password change and reset flows, security dashboard and account unlocking. |
| `/support/` | Support request list, request creation and detail, technician assignment, priority and status updates, activity recording, management dashboard and development error-page preview routes. |
| `/assets/` | Asset list, registration, detail and update. |
| `/admin/` | Django's built-in administration site, subject to Django staff / superuser status and permissions. |

The support URL configuration also exposes three development/demo preview routes:

| Preview route | Purpose |
|---|---|
| `/support/preview/403/` | Displays the custom access-denied error page. |
| `/support/preview/404/` | Displays the custom page-not-found error page. |
| `/support/preview/500/` | Displays the custom internal-server-error page. |

These routes allow the error-page layouts and their visual assets to be demonstrated directly without deliberately triggering an access-control failure, missing-resource response or server exception. They are demonstration and development utilities, not ordinary application workflows. Before a production deployment, remove or restrict access to these preview routes.

Application routes are defined in `config/urls.py`, `support/urls.py` and `inventory/urls.py`. The account security and custom login routes are registered directly in the root URL configuration.

## 7. Data and persistence layer

Django models represent the application data and the ORM maps model operations to PostgreSQL. The ten application-defined models are documented with their attributes, constraints, nullability and relationships in the [As-Built Entity-Relationship Diagram](ERD.md).

The main application model groups are:

- **Accounts:** users, roles, departments, account-security events and IP rate-limit state.
- **Inventory:** locations, asset categories and assets.
- **Support:** support requests and request-activity records.

The same PostgreSQL database also stores Django-managed supporting tables used for authentication groups and permissions, administration history, content types, migrations and sessions. These are documented separately in `docs/ERD.md` and are not treated as additional HotelTech Assist domain modules.

Database connection values are loaded from the local `.env` configuration. The `.env` file is excluded from version control; the application expects the Django secret key and PostgreSQL connection settings to be supplied through environment variables.

## 8. Interface and static assets

The application uses Django templates for server-side HTML rendering. Templates are located within the application template directories, including `support/templates`, `accounts/templates` and `inventory/templates`. Shared support templates provide the common authenticated application layout, while the registration and error templates provide login and custom error pages.

CSS, JavaScript and image assets are maintained in the application's static directories. Django's static-file settings define `STATIC_URL` and `STATIC_ROOT`; the installation guide describes the local static-file collection and development-server workflow.

## 9. Operational boundaries and exclusions

The following boundaries are important when interpreting the architecture:

- HotelTech Assist is a single Django project with application modules, not a microservices system.
- The user interface is rendered by Django templates; the repository does not define a separate single-page frontend application or REST API layer.
- PostgreSQL is the configured relational database. Application persistence is handled through Django's ORM.
- There is no implemented live connection to a hotel property-management system, point-of-sale platform, electronic-lock service or other vendor system.
- The dashboard's repeated-incident indicator counts support requests associated with an asset. It is not a predictive-maintenance or automated root-cause component.
- The project is an academic prototype and does not claim production availability, scalability or deployment hardening.

## 10. Verification basis

This architecture description was prepared from the current project source, including:

- `config/settings.py` and `config/urls.py`;
- `accounts/views.py`, `accounts/forms.py`, `accounts/permissions.py`, `accounts/middleware.py`, `accounts/client_ip.py` and `accounts/security.py`;
- `inventory/urls.py` and `inventory/views.py`;
- `support/urls.py` and `support/views.py`;
- `docs/ERD.md` and the project `README.md`.

The diagram is a logical application-architecture view. It does not specify hosting infrastructure, reverse-proxy products, network topology, production deployment services or performance characteristics that are not defined by the repository.
