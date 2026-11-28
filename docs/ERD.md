# HotelTech Assist — As-Built Entity Relationship Diagram

**Status:** As-built application data model  
**Schema verification:** 23 November 2026  
**Scope:** The ten application-defined Django models and their PostgreSQL tables. Django framework-managed authentication and supporting tables are documented separately and are intentionally excluded from the main ERD.

## 1. Purpose and scope

This document records the data model implemented by the current HotelTech Assist application, rather than the preliminary design proposed earlier in the project. It is based on the Django model definitions, applied application migrations, and the PostgreSQL schema inspection results.

The preliminary design contained seven entities: `ROLE`, `USER`, `LOCATION`, `ASSET_CATEGORY`, `ASSET`, `SUPPORT_REQUEST`, and `REQUEST_ACTIVITY`. The implemented application retains those core concepts and adds three application models: `DEPARTMENT`, `ACCOUNT_SECURITY_EVENT`, and `LOGIN_RATE_LIMIT_STATE`. The implemented `User` model also extends Django's `AbstractUser`.

The main ERD contains all ten application entities. It shows the columns relevant to the application schema, primary and foreign keys, unique attributes, nullable relationships, and one-to-many cardinalities. Framework-managed tables used for Django authentication, permissions, sessions, and administration are described in [Section 6](#6-django-framework-managed-supporting-tables).

The ERD uses readable entity labels. Their corresponding PostgreSQL table names are:

| ERD entity | PostgreSQL table |
|---|---|
| `ROLE` | `accounts_role` |
| `DEPARTMENT` | `accounts_department` |
| `APP_USER` | `accounts_user` |
| `ACCOUNT_SECURITY_EVENT` | `accounts_accountsecurityevent` |
| `LOGIN_RATE_LIMIT_STATE` | `accounts_loginratelimitstate` |
| `LOCATION` | `inventory_location` |
| `ASSET_CATEGORY` | `inventory_assetcategory` |
| `ASSET` | `inventory_asset` |
| `SUPPORT_REQUEST` | `support_supportrequest` |
| `REQUEST_ACTIVITY` | `support_requestactivity` |

## 2. As-built application ERD

```mermaid
erDiagram
    direction LR

    ROLE o|--o{ APP_USER : "role (optional)"
    DEPARTMENT o|--o{ APP_USER : "department (optional)"

    LOCATION ||--o{ ASSET : "contains"
    ASSET_CATEGORY ||--o{ ASSET : "classifies"

    LOCATION ||--o{ SUPPORT_REQUEST : "requested at"
    APP_USER ||--o{ SUPPORT_REQUEST : "reporter"
    APP_USER o|--o{ SUPPORT_REQUEST : "assigned technician (optional)"
    ASSET o|--o{ SUPPORT_REQUEST : "related asset (optional)"

    SUPPORT_REQUEST ||--o{ REQUEST_ACTIVITY : "has activity"
    APP_USER ||--o{ REQUEST_ACTIVITY : "records"

    APP_USER o|--o{ ACCOUNT_SECURITY_EVENT : "account (optional)"
    APP_USER o|--o{ ACCOUNT_SECURITY_EVENT : "actor (optional)"

    %% Accounts Module
    ROLE {
        BIGINT id PK
        VARCHAR role_name UK "max 50"
        TEXT description
    }

    DEPARTMENT {
        BIGINT id PK
        VARCHAR department_name UK "max 100"
        VARCHAR contact_email UK "max 254"
        TEXT description
    }

    APP_USER {
        BIGINT id PK
        BIGINT role_id FK "nullable"
        BIGINT department_id FK "nullable"
        VARCHAR username UK "max 150; inherited"
        VARCHAR work_email UK "max 254"
        VARCHAR email "max 254; inherited"
        VARCHAR first_name "max 150; inherited"
        VARCHAR last_name "max 150; inherited"
        VARCHAR password "max 128; inherited"
        BOOLEAN is_active "inherited"
        BOOLEAN is_staff "inherited"
        BOOLEAN is_superuser "inherited"
        SMALLINT failed_login_attempts
        BOOLEAN is_locked
        TIMESTAMPTZ locked_at "nullable"
        TIMESTAMPTZ last_login "nullable; inherited"
        TIMESTAMPTZ date_joined "inherited"
    }

    ACCOUNT_SECURITY_EVENT {
        BIGINT id PK
        BIGINT account_id FK "nullable"
        BIGINT actor_id FK "nullable"
        VARCHAR event_type "max 30"
        VARCHAR username_attempted "max 150"
        INET ip_address "nullable"
        VARCHAR user_agent "max 512"
        TEXT details
        TIMESTAMPTZ created_at
    }

    LOGIN_RATE_LIMIT_STATE {
        BIGINT id PK
        INET ip_address UK
        TIMESTAMPTZ last_throttled_event_at "nullable"
        TIMESTAMPTZ updated_at
    }

    %% Inventory Module
    LOCATION {
        BIGINT id PK
        VARCHAR location_code UK "max 50"
    }

    ASSET_CATEGORY {
        BIGINT id PK
        VARCHAR category_name UK "max 100"
    }

    ASSET {
        BIGINT id PK
        BIGINT category_id FK
        BIGINT location_id FK
        VARCHAR asset_tag UK "max 50"
        VARCHAR asset_status "max 20"
    }

    %% Support Module
    SUPPORT_REQUEST {
        BIGINT id PK
        BIGINT location_id FK
        BIGINT reporter_id FK
        BIGINT assigned_to_id FK "nullable"
        BIGINT asset_id FK "nullable"
        VARCHAR priority "max 10"
        VARCHAR status "max 20"
        TEXT description
    }

    REQUEST_ACTIVITY {
        BIGINT id PK
        BIGINT request_id FK
        BIGINT user_id FK
        VARCHAR activity_type "max 50"
        TEXT details
        TIMESTAMPTZ recorded_at
    }
```

### Reading the relationships

- `||` at the parent end means the child row must reference exactly one parent row. `o|` means that reference is optional (zero or one). `o{` at the child end means a parent can be associated with zero or many child rows.
- The `role_id` and `department_id` references on `APP_USER` are nullable. A user can therefore exist without either association.
- A support request must have a reporter and a location. Its assigned technician and related asset are optional.
- `ACCOUNT_SECURITY_EVENT.account_id` and `ACCOUNT_SECURITY_EVENT.actor_id` are two distinct, nullable references to `APP_USER`. They represent the account involved in an event and the user who performed the action, respectively.
- `LOGIN_RATE_LIMIT_STATE` is intentionally standalone; it is keyed by a unique IP address and has no foreign-key relationship to `APP_USER`.

## 3. Primary keys, identity generation, and nullability

All ten application tables have an `id` primary-key column with the following verified PostgreSQL definition:

- Data type: `BIGINT`
- Nullability: `NOT NULL`
- Identity: `YES`
- Identity generation: `BY DEFAULT`
- `column_default`: blank, as expected for a PostgreSQL identity column

In PostgreSQL terms, these columns use `GENERATED BY DEFAULT AS IDENTITY`. The blank `column_default` value does not indicate a missing primary-key generator.

The nullable application columns identified in the schema inspection are:

| Table | Nullable column(s) |
|---|---|
| `accounts_accountsecurityevent` | `ip_address`, `account_id`, `actor_id` |
| `accounts_loginratelimitstate` | `last_throttled_event_at` |
| `accounts_user` | `last_login`, `role_id`, `department_id`, `locked_at` |
| `support_supportrequest` | `asset_id`, `assigned_to_id` |

All other columns in the ten application tables were reported as `NOT NULL` in the schema inspection.

## 4. Unique constraints and application choice fields

The application-level unique constraints represented in the main ERD are:

| Table | Unique column |
|---|---|
| `accounts_role` | `role_name` |
| `accounts_department` | `department_name`, `contact_email` (each independently unique) |
| `accounts_user` | `username`, `work_email` (each independently unique) |
| `accounts_loginratelimitstate` | `ip_address` |
| `inventory_location` | `location_code` |
| `inventory_assetcategory` | `category_name` |
| `inventory_asset` | `asset_tag` |

The `email` field inherited by `APP_USER` is not unique in the implemented schema. The unique work-address field is `work_email`.

Several fields use Django model choices and are stored as character columns rather than separate lookup entities or PostgreSQL enum types:

- `ASSET.asset_status`: `ACTIVE`, `INACTIVE`, `MAINTENANCE`, `RETIRED`.
- `SUPPORT_REQUEST.priority`: `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`.
- `SUPPORT_REQUEST.status`: `OPEN`, `IN_PROGRESS`, `ON_HOLD`, `RESOLVED`, `CLOSED`.
- `ACCOUNT_SECURITY_EVENT.event_type`: `LOGIN_ATTEMPT`, `LOGIN_FAILED`, `LOGIN_BLOCKED`, `LOGIN_THROTTLED`, `LOGIN_SUCCEEDED`, `ACCOUNT_LOCKED`, `ACCOUNT_UNLOCKED`.

Django model defaults and `auto_now` / `auto_now_add` behavior are application-level field behavior; they should not be interpreted as PostgreSQL column defaults. The inspected application columns had blank `column_default` values, apart from their identity generation being reported through the identity metadata.

## 5. Foreign-key behaviour

The Django models declare the following `on_delete` behaviours:

| Child table and foreign key | Django `on_delete` behaviour | Nullability |
|---|---|---|
| `accounts_user.role_id` | `PROTECT` | Nullable |
| `accounts_user.department_id` | `PROTECT` | Nullable |
| `inventory_asset.category_id` | `PROTECT` | Required |
| `inventory_asset.location_id` | `PROTECT` | Required |
| `support_supportrequest.asset_id` | `PROTECT` | Nullable |
| `support_supportrequest.assigned_to_id` | `PROTECT` | Nullable |
| `support_supportrequest.location_id` | `PROTECT` | Required |
| `support_supportrequest.reporter_id` | `PROTECT` | Required |
| `support_requestactivity.request_id` | `PROTECT` | Required |
| `support_requestactivity.user_id` | `PROTECT` | Required |
| `accounts_accountsecurityevent.account_id` | `SET_NULL` | Nullable |
| `accounts_accountsecurityevent.actor_id` | `SET_NULL` | Nullable |

The inspected PostgreSQL foreign-key constraints report `NO ACTION` as their physical database `delete_rule`. This is not a contradiction: Django's `on_delete` policies are implemented by Django's ORM when deletion is performed through the application, while PostgreSQL's foreign-key constraint metadata reports the database-level action. Raw SQL deletion does not execute Django's ORM deletion policy.

## 6. Django framework-managed supporting tables

The live schema also contains nine Django-managed tables that are outside the ten-entity application ERD:

| Table | Purpose |
|---|---|
| `accounts_user_groups` | Many-to-many link between the custom user table and Django groups |
| `accounts_user_user_permissions` | Many-to-many link between the custom user table and individual permissions |
| `auth_group` | Django permission groups |
| `auth_group_permissions` | Many-to-many link between groups and permissions |
| `auth_permission` | Model-level permission records |
| `django_admin_log` | Django administration change history |
| `django_content_type` | Django model/content-type registry used by permissions and administration |
| `django_migrations` | Applied migration history |
| `django_session` | Session storage |

`APP_USER` inherits from Django's `AbstractUser`. Its inherited scalar fields are included in the main ERD. Its `groups` and `user_permissions` many-to-many associations are stored in the two `accounts_user_*` intermediary tables listed above, and are therefore not shown as columns or direct foreign keys on `accounts_user`.

These framework tables support authentication, authorization, administration, and session handling. They are not additional application-domain entities in the main HotelTech Assist ERD.

## 7. Verification basis and limitations

The as-built model was checked against:

1. The Django model definitions for `accounts`, `inventory`, and `support`.
2. The applied migrations for those three application modules.
3. PostgreSQL column metadata, including nullability and identity generation.
4. PostgreSQL key and constraint metadata for the inspected application and framework tables.
5. The reported migration history, which shows all current migrations for the three application modules as applied.

The ERD describes the application data model. It does not represent Django's internal migration, session, administration, or permission implementation in full detail, nor does it imply database-level enforcement of business rules that exist only in application logic. In particular, the `assigned_to_id` foreign key points to the custom user table; the relationship itself does not establish that the referenced user has the Technician role.
