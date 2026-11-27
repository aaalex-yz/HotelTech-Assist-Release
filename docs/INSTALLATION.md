# Developer Installation Guide

This guide explains how to set up the HotelTech Assist academic prototype on a local Windows computer using PowerShell, Python and PostgreSQL.

> [!IMPORTANT]
> HotelTech Assist is an academic prototype, not a production hotel system. Use synthetic or otherwise authorised test data only. Do not connect it to live hotel systems or enter real guest, employee or operational records.

## 1. Development environment

The project was developed and tested with the following versions:

| Component | Development version |
|---|---:|
| Operating system | Windows 11 |
| Python | 3.14.7 |
| Django | 6.1.3 |
| PostgreSQL | 18.7 |
| Psycopg | 3.3.9 |

The Python dependencies are pinned in [`requirements.txt`](../requirements.txt). The versions above describe the project's tested development environment; they are not a formal compatibility guarantee for other operating systems or versions.

## 2. Prerequisites

Install the following software before setting up the application:

1. **Python 3.14.7** — [Python downloads](https://www.python.org/downloads/). Confirm that Python is available in PowerShell by running `python --version`.
2. **PostgreSQL 18.7** — [PostgreSQL downloads for Windows](https://www.postgresql.org/download/windows/). Keep the PostgreSQL service running while using the application.
3. **Git for Windows** — [Git downloads](https://git-scm.com/download/win), or GitHub Desktop, to obtain the project source.

The application uses PostgreSQL. SQLite is not configured as a supported application database.

## 3. Obtain the source code

Use GitHub Desktop to clone the repository, or run the following commands in PowerShell. If the repository is private, the GitHub account used to clone it must have access.

The values below currently point to the private development repository and its active working branch. They are deliberately defined separately so they can be replaced when the sanitised public repository is created.

```powershell
# Current private development repository.
$RepositoryUrl = "https://github.com/aaalex-yz/HotelTech-Assist.git"
$RepositoryBranch = "feature/request-priority-updates"

# PUBLIC RELEASE PLACEHOLDERS:
# Replace $RepositoryUrl with <PUBLIC_REPOSITORY_URL>.
# Replace $RepositoryBranch with <PUBLIC_DEFAULT_BRANCH>.

git clone --branch $RepositoryBranch --single-branch $RepositoryUrl
Set-Location HotelTech-Assist
```

**Before publishing the separate public copy:** update `$RepositoryUrl` to the new repository's HTTPS clone URL and `$RepositoryBranch` to its selected default branch. If the public repository uses a different directory name, update the `Set-Location` command as well. Remove this public-release reminder once those values have been replaced and verified.

Run the remaining commands from the project root, the directory containing `manage.py` and `requirements.txt`.

## 4. Create and activate a virtual environment

Create a project-specific virtual environment:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks the activation script, allow script execution for the current PowerShell process only, then activate the environment again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Confirm that the environment is active. The prompt normally displays `(.venv)`.

Install the pinned project dependencies:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Check the installed Python and package versions:

```powershell
python --version
python -m pip check
```

`pip check` should report no broken requirements.

## 5. Create the PostgreSQL database and application role

The application reads its PostgreSQL connection settings from the `.env` file. Create a dedicated local database role and database before configuring that file.

1. Open **SQL Shell (psql)** from the PostgreSQL application menu.
2. Connect to the local PostgreSQL server as the PostgreSQL administrative account, normally `postgres`.
3. Run the following SQL statements separately. Replace the example password with a strong password of your own choosing.

```sql
CREATE ROLE hoteltech_user WITH LOGIN CREATEDB PASSWORD 'replace-with-a-strong-password';
```

```sql
CREATE DATABASE hoteltech_assist OWNER hoteltech_user;
```

The local application role has the `CREATEDB` privilege so that pytest-django can create the separate test databases used by the automated test suite. This setup is intended for local development and testing.

The default PostgreSQL port is `5432`. If PostgreSQL is listening on a different port, use that port in the `.env` configuration below.

## 6. Configure environment variables

Django loads environment variables from a `.env` file in the project root. The file is excluded from Git and must be created locally; do not commit it or share its secret values.

First, generate a Django secret key from the activated virtual environment:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Create a file named `.env` beside `manage.py`. Add the following settings, replacing the example values with your own local credentials and the generated secret key:

```dotenv
DJANGO_SECRET_KEY=replace-with-the-generated-django-secret-key

DB_NAME=hoteltech_assist
DB_USER=hoteltech_user
DB_PASSWORD="replace-with-your-postgresql-role-password"
DB_HOST=127.0.0.1
DB_PORT=5432

ALLOWED_HOSTS=127.0.0.1,localhost
```

Save the file as `.env`, not `.env.txt`.

### Optional security settings

The following environment variables are recognised by the project but are not needed for ordinary local HTTP development:

| Variable | Local development default | Purpose |
|---|---|---|
| `TRUSTED_PROXY_CIDRS` | Empty | Networks permitted to supply trusted forwarded client-IP information. |
| `DJANGO_SECURE_COOKIES` | `false` | Enables Secure session and CSRF cookies when HTTPS is configured. |
| `DJANGO_SECURE_SSL_REDIRECT` | `false` | Redirects HTTP requests to HTTPS. |
| `DJANGO_SECURE_HSTS_SECONDS` | `0` | Sets the HTTP Strict Transport Security duration in seconds. |
| `DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS` | `false` | Includes subdomains in the HSTS policy. |
| `DJANGO_SECURE_HSTS_PRELOAD` | `false` | Enables the HSTS preload directive. |

Keep the local defaults when running the development server over HTTP. The application validates some combinations of HTTPS and HSTS settings and will raise a configuration error if they are inconsistent. These options are not a deployment guide; production transport security requires a properly configured HTTPS environment and deployment review.

## 7. Apply database migrations

With PostgreSQL running, the virtual environment activated and `.env` configured, apply the database migrations:

```powershell
python manage.py migrate
```

This creates the application's database tables, including the custom `accounts.User` model and the tables used by the inventory, support and account-security features.

Run Django's configuration check:

```powershell
python manage.py check
```

The command should complete without configuration errors.

## 8. Populate initial reference data

Run the initial data command:

```powershell
python manage.py seed_data
```

This command creates or updates the prototype's fictional reference data:

- Four application roles: Staff, Technician, Manager and Administrator.
- Ten departments.
- Eight hotel locations.
- Eight asset categories.

The command uses update-or-create operations for roles and departments and get-or-create operations for locations and categories. It can be run again without deliberately duplicating those reference records.

## 9. Create an administrator account

Create your own administrator login:

```powershell
python manage.py createsuperuser
```

Follow the prompts for the username, email address, work email address and password. The custom user model requires both email fields when creating a superuser. Django assigns the superuser's staff and superuser privileges automatically.

The application login page is available at `http://127.0.0.1:8000/accounts/login/`. The Django administration site is available at `http://127.0.0.1:8000/admin/` and requires a staff-enabled account, such as the superuser created above.

## 10. Optional: load synthetic demonstration data

For a populated demonstration environment, run:

```powershell
python manage.py seed_demo_data
```

Run `seed_data` first. The demonstration command expects the reference roles, departments, locations and asset categories to exist.

The command creates or updates a repeatable synthetic dataset containing:

- 11 demonstration user accounts: six Staff, three Technicians and two Managers.
- 40 demonstration assets across the eight asset categories.
- 120 demonstration support requests.
- Associated request activity records and status histories.

The dataset includes requests with and without linked assets, a range of priorities and statuses, and assets with both single and repeated recorded incidents. It is synthetic and must not be interpreted as real hotel operational data.

**Demonstration account passwords are not preconfigured.** Newly created demonstration accounts are assigned unusable passwords. Set a password for each account you intend to use by running the command shown below with the relevant username:

```powershell
python manage.py changepassword demo_staff_reception
python manage.py changepassword demo_tech_01
python manage.py changepassword demo_manager_01
```

The examples above set passwords for one Staff, one Technician and one Manager account. The command output lists the usernames of any demonstration accounts created during that run. There is no default demonstration password, and the demonstration command does not create an Administrator account.

Only run this command against a local demonstration database. It creates or updates records with the `DEMO-` asset-tag and request-description prefixes and `demo_` usernames.

## 11. Run the application

Start the Django development server from the project root:

```powershell
python manage.py runserver --insecure
```

Open the application in a browser:

- **Application:** <http://127.0.0.1:8000/>
- **Login:** <http://127.0.0.1:8000/accounts/login/>
- **Django administration:** <http://127.0.0.1:8000/admin/>

The project deliberately keeps `DEBUG = False` so that its custom error pages are used during demonstration. The `--insecure` option allows Django's development server to serve static files in this configuration. It is only for local development; Django's development server is not suitable for production hosting.

Press `Ctrl+C` in the PowerShell window to stop the server.

### Password reset emails in development

The application uses Django's console email backend for local development. When a password-reset request is submitted, the email is not delivered to an external mailbox. Instead, its contents, including the password-reset link, are printed in the terminal running the Django development server.

To test a password reset:

1. Start the development server.
2. Open the password-reset page.
3. Submit the email address associated with the account.
4. Check the development server terminal for the generated email and reset link.

This configuration is intended for development and demonstration only. It does not provide production email delivery.

## 12. Run automated tests and project checks

The project uses pytest, pytest-django and pytest-xdist. Run the full test suite in parallel from the project root (automatically scaled to available CPU cores):

```powershell
python -m pytest -q -n auto --dist load --reuse-db
```

If running on a machine with limited memory or PostgreSQL connection limits, use the single-process fallback:

```powershell
python -m pytest -q
```

The configured PostgreSQL role needs permission to create test databases. The first run creates the test databases; `--reuse-db` reuses them on subsequent runs where possible.

Run the additional project checks:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python -m pip check
python manage.py collectstatic --dry-run --noinput
git diff --check
```

`collectstatic --dry-run` checks the static-file collection configuration without writing the collected files. It is not required each time the local development server is started.

## 13. Troubleshooting

| Symptom | Checks and corrective action |
|---|---|
| `DJANGO_SECRET_KEY must be set in the .env file` | Confirm that `.env` is in the same directory as `manage.py`, the filename is not `.env.txt`, and `DJANGO_SECRET_KEY` has a value. |
| PostgreSQL authentication failure | Check that the PostgreSQL service is running and that `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST` and `DB_PORT` in `.env` match the role and database created earlier. |
| Database does not exist | Confirm that `hoteltech_assist` was created and that `DB_NAME` matches its name. |
| Permission denied when creating a test database | Confirm that the configured local PostgreSQL role has the `CREATEDB` privilege. |
| Missing database tables or `relation does not exist` errors | Run `python manage.py migrate` using the correct `.env` database configuration. |
| PowerShell cannot run `Activate.ps1` | Use the process-scoped execution-policy command in Section 4, then activate the virtual environment again. |
| Static files do not load in the browser | Start the local server with `python manage.py runserver --insecure` and check that the browser is using the local application URL. |
| Host header rejected | Check `ALLOWED_HOSTS` in `.env` and include the hostname being used, such as `127.0.0.1` or `localhost`. |

## 14. Important development notes

- Keep `.env` and its secret values private. Do not commit it to Git.
- Use a dedicated local PostgreSQL role rather than the PostgreSQL administrative account for the application connection.
- Use synthetic or authorised test data only.
- The project is an academic prototype and does not include live hotel-system integrations, predictive maintenance, automated root-cause analysis or production deployment configuration.
- Do not use Django's development server or the `--insecure` option to host a production application.
