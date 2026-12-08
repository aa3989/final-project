# Final Project — Full-Stack FastAPI Calculator

## Final Project Overview

This project extends the existing full-stack FastAPI calculator application with additional functionality, enhanced security, responsive frontend integration, comprehensive automated testing, and continuous integration and deployment.

The application uses FastAPI, SQLAlchemy, PostgreSQL, Pydantic, JWT authentication, bcrypt password hashing, Jinja2 templates, Docker, Pytest, Playwright, and GitHub Actions.

### Final Project Features

- [x] Feature 1 — User Profile & Password Change
- [x] Feature 2 — Additional Calculation Types: Exponentiation and Modulus
- [ ] Feature 3 — Report & Calculation History Dashboard

All existing Browse, Read, Edit, Add, and Delete (BREAD) calculation operations are maintained throughout development.

Each new feature is developed in a dedicated Git branch with individual implementation and testing commits. Completed features are integrated into the `final-project` branch using merge commits to preserve development history.

The completed final project will be merged into `main` after all three features have been implemented, tested, documented, and verified.

## Features

### Core Application

- User registration and login with bcrypt password hashing and JWT bearer authentication.
- Responsive HTML, CSS, JavaScript, and Jinja2 pages.
- Public calculator for performing calculations without authentication.
- Authenticated My Calculations dashboard.
- Browse, read, edit, add, and delete calculations belonging to the authenticated user.
- PostgreSQL persistence through SQLAlchemy.
- Calculation ownership enforced through `user_id`.
- Deletion confirmation, edit cancellation, feedback messages, navigation, and logout.
- Unit, database integration, API integration, and Playwright end-to-end testing.
- GitHub Actions CI/CD, Trivy security scanning, and Docker Hub image publishing.

### Feature 1 — User Profile & Password Change

- Dedicated authenticated My Profile page.
- Retrieve the current user's account information.
- Update username and email address.
- Require the current password before updating profile information.
- Change passwords securely using bcrypt hashing.
- Validate new password strength and confirmation.
- Prevent reuse of the current password.
- Enforce the bcrypt password byte-length limitation.
- Reject duplicate usernames and email addresses.
- Reset email verification status when the email address changes.
- Prevent unauthorized account modifications.
- Display success and validation messages.
- Maintain consistent styling and navigation across authenticated pages.

Development branch: `feature/user-profile`

### Feature 2 — Additional Calculation Types

The Calculation Factory supports six arithmetic operations:

| Operation | API Type | Description |
|---|---|---|
| Addition | `Add` | Adds two operands |
| Subtraction | `Sub` | Subtracts the second operand from the first |
| Multiplication | `Multiply` | Multiplies two operands |
| Division | `Divide` | Divides the first operand by the second |
| Exponentiation | `Power` | Raises the first operand to the power of the second |
| Modulus | `Mod` | Calculates the remainder using Python's modulus convention |

Additional functionality includes:

- Positive, negative, zero, decimal, and fractional operands where mathematically supported.
- Exponentiation with negative and fractional exponents.
- Modulus operations with positive and negative operands.
- Rejection of division and modulus by zero.
- Rejection of unsupported complex-number results.
- Rejection of zero raised to a negative exponent.
- Numeric overflow protection for advanced operations.
- NaN and infinity validation.
- Updated Pydantic schemas and SQLAlchemy constraints.
- Transactional PostgreSQL schema migration.
- Advanced operations in both calculator interfaces.
- Complete BREAD support for Power and Mod calculations.
- Preservation of existing records when an invalid update is rejected.
- Comprehensive unit, integration, migration, and Playwright tests.

Development branch: `feature/advanced-calculations`

### Feature 3 — Report & Calculation History Dashboard

Planned functionality:

- User-specific calculation statistics.
- Calculation history filtering.
- Operation-based summaries.
- Reporting dashboard.
- Secure access to authenticated user data.

Implementation is pending.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python 3.14, FastAPI |
| Validation | Pydantic v2 |
| Frontend | HTML5, CSS3, JavaScript, Fetch API, Jinja2 |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy |
| Authentication | bcrypt, JWT (HS256) |
| Testing | pytest, pytest-cov, Playwright (Chromium) |
| Containerization | Docker, Docker Compose |
| CI/CD | GitHub Actions |
| Security scanning | Trivy |
| Image registry | Docker Hub |
| Version control | Git, GitHub |

## Application Architecture

The application follows a layered architecture:

```text
Browser / API Client
        |
        v
HTML / JavaScript / FastAPI Routes
        |
        v
Authentication and Pydantic Validation
        |
        v
Calculation Factory / User Business Logic
        |
        v
SQLAlchemy Models
        |
        v
PostgreSQL Database
```

Public arithmetic endpoints execute mathematical operations without storing calculations.

Authenticated calculation endpoints associate saved calculations with the authenticated user and enforce ownership during every protected database operation.

The Calculation Factory centralizes operation selection, allowing new calculation types to be introduced without duplicating the existing BREAD implementation.

## API Endpoints

### Authentication and User Profile

| Method | Endpoint | Purpose | Authentication | Success |
|---|---|---|---|---|
| GET | `/register` | Registration page | No | 200 |
| POST | `/register` | Register a user | No | 201 |
| GET | `/login` | Login page | No | 200 |
| POST | `/login` | Obtain a JWT | No | 200 |
| POST | `/users/register` | Registration API alias | No | 201 |
| POST | `/users/login` | Login API alias | No | 200 |
| GET | `/users/me` | Retrieve current user information | Bearer JWT | 200 |
| PUT | `/users/me` | Update user profile | Bearer JWT | 200 |
| PUT | `/users/me/password` | Change password | Bearer JWT | 200 |
| GET | `/profile` | My Profile page | Client-side login check | 200 |

### Public Calculator

| Method | Endpoint | Purpose | Authentication | Success |
|---|---|---|---|---|
| GET | `/` | Calculator homepage | No | 200 |
| POST | `/add` | Addition | No | 200 |
| POST | `/subtract` | Subtraction | No | 200 |
| POST | `/multiply` | Multiplication | No | 200 |
| POST | `/divide` | Division | No | 200 |
| POST | `/power` | Exponentiation | No | 200 |
| POST | `/modulus` | Modulus | No | 200 |

### Authenticated Calculation Management

| Method | Endpoint | Purpose | Authentication | Success |
|---|---|---|---|---|
| GET | `/my-calculations` | Calculation dashboard | Client-side login check | 200 |
| GET | `/calculations` | Browse owned calculations | Bearer JWT | 200 |
| GET | `/calculations/{calculation_id}` | Read an owned calculation | Bearer JWT | 200 |
| PUT | `/calculations/{calculation_id}` | Edit and recalculate | Bearer JWT | 200 |
| POST | `/calculations` | Add an owned calculation | Bearer JWT | 201 |
| DELETE | `/calculations/{calculation_id}` | Delete an owned calculation | Bearer JWT | 204 |

### Application Services

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Application health check |
| GET | `/docs` | Swagger UI |
| GET | `/redoc` | ReDoc API documentation |
| GET | `/openapi.json` | OpenAPI specification |

Authenticated HTML pages redirect unauthenticated visitors to login. Authentication and authorization are independently enforced by the backend API.

## Local Setup (Ubuntu / WSL)

### Prerequisites

Install:

- Git
- Python 3.14
- Docker
- Docker Compose

Use a Python virtual environment for local development and testing.

### Clone and Install

```bash
git clone https://github.com/aa3989/final-project.git

cd final-project

git switch final-project

python3.14 -m venv .venv

source .venv/bin/activate

python -m pip install --upgrade pip

python -m pip install -r requirements.txt

python -m playwright install chromium
```

The `final-project` branch is the integration branch for final project development.

During active development, the latest unmerged feature can be reviewed using its corresponding feature branch.

### Environment Variables

Create a local `.env` file with a randomly generated JWT secret if one does not already exist:

```bash
if [ ! -f .env ]; then
  python -c 'import secrets; print("SECRET_KEY=" + secrets.token_urlsafe(48))' > .env
fi
```

Never commit `.env`, JWT tokens, database backups, or Docker Hub access tokens.

Default application configuration:

| Setting | Value |
|---|---|
| JWT algorithm | HS256 |
| JWT expiration | 30 minutes |
| Application database | `fastapi_db` |
| Test database | `fastapi_test_db` |
| PostgreSQL container port | 5432 |
| PostgreSQL WSL host port | 5433 |
| FastAPI port | 8000 |

The Compose web service connects to PostgreSQL through `db:5432/fastapi_db`.

The development database credentials are intended for local coursework environments, not production deployments.

### Start the Application

```bash
docker compose up -d --build

docker compose ps

docker compose logs web --tail=50
```

The web service initializes database tables and applies pending schema migrations before starting Uvicorn.

### Application URLs

| Service | URL |
|---|---|
| Calculator | <http://localhost:8000/> |
| Registration | <http://localhost:8000/register> |
| Login | <http://localhost:8000/login> |
| My Calculations | <http://localhost:8000/my-calculations> |
| My Profile | <http://localhost:8000/profile> |
| Swagger UI | <http://localhost:8000/docs> |
| ReDoc | <http://localhost:8000/redoc> |
| Health check | <http://localhost:8000/health> |
| pgAdmin | <http://localhost:5050/> |

Verify application health:

```bash
curl -i http://localhost:8000/health
```

Expected status: `200 OK`.

Stop the application while retaining PostgreSQL data:

```bash
docker compose down
```

Do not use `docker compose down -v` unless database volume removal is intentional.

## Database Initialization and Migration

### Schema Migration

Feature 2 introduces a versioned PostgreSQL migration in:

```text
app/migrations.py
```

Migration version:

```text
001_advanced_calculations
```

The migration:

- Creates a schema migration tracking table.
- Extends the valid calculation type constraint.
- Adds support for `Power` and `Mod`.
- Adds the modulus-by-zero constraint.
- Preserves existing calculation records.
- Executes within a database transaction.
- Rolls back schema changes if migration execution fails.
- Skips migrations that have already been applied.

The initialization process uses a PostgreSQL transaction-level advisory lock to prevent concurrent initialization from applying the same migration simultaneously.

SQLAlchemy's `create_all()` creates missing tables but does not modify existing table constraints. The migration mechanism addresses this limitation for the advanced calculation feature.

### Back Up Existing Data

Before upgrading an existing database, create a backup outside the Git repository:

```bash
docker compose up -d db

umask 077

BACKUP_DIR=$(mktemp -d "$HOME/final-project-backup.XXXXXX")

docker compose exec -T db \
  pg_dump -U postgres -d fastapi_db -Fc \
  > "$BACKUP_DIR/fastapi_db.dump"
```

Verify that the backup archive can be read:

```bash
docker compose exec -T db pg_restore -l \
  < "$BACKUP_DIR/fastapi_db.dump"
```

Keep database backups private and outside version control.

### Apply Database Migrations

Stop the application service before manually applying migrations:

```bash
docker compose stop web

unset DATABASE_URL TEST_DATABASE_URL

docker compose run --rm --no-deps --build \
  web python -m app.database_init
```

Check the calculation table constraints:

```bash
docker compose exec db \
  psql -U postgres -d fastapi_db \
  -c '\d+ calculations'
```

Check the migration tracking table:

```bash
docker compose exec db \
  psql -U postgres -d fastapi_db \
  -c 'SELECT * FROM schema_migrations;'
```

The `001_advanced_calculations` migration should appear once.

Restart the application:

```bash
docker compose up -d --build
```

This migration supports the existing owned-calculation database schema. Databases originating from older assignments that lack calculation ownership columns may require additional migrations.

Automatic migration downgrades are not currently implemented.

## Frontend Usage

### Public Calculator

Open <http://localhost:8000/>.

Enter two operands and select one of the six arithmetic operation buttons:

- Add
- Subtract
- Multiply
- Divide
- Power
- Modulus

Successful calculations display a green result. Invalid calculations display a red validation or error message.

Public calculator operations do not create saved calculation records.

### Registration and Login

1. Open `/register`.
2. Enter your name, unique username, email, and password.
3. Confirm the password and register the account.
4. Open `/login`.
5. Enter your registered email or username and password.
6. Click **Login**.
7. After successful authentication, select **Go to My Calculations**.

The application stores the JWT as `access_token` in browser localStorage and includes it in the Authorization header for protected API requests.

### User Profile Management

1. Log in to the application.
2. Open My Calculations.
3. Select **My Profile**.
4. Update the username or email address.
5. Enter the current password.
6. Click **Save Profile**.
7. Verify the success message and updated account information.

Duplicate usernames and email addresses are rejected.

Changing the email address resets the email verification status.

### Password Change

1. Open My Profile.
2. Enter the current password.
3. Enter a new password.
4. Confirm the new password.
5. Click **Change Password**.
6. Verify the success message.
7. Log out and log in again using the new password.

New passwords must:

- Contain at least eight characters.
- Contain an uppercase letter.
- Contain a lowercase letter.
- Contain a number.
- Not exceed 72 UTF-8 bytes.
- Differ from the current password.
- Match the confirmation input in the frontend.

The old password should no longer authenticate successfully after a password change.

### Calculation BREAD Workflow

| Operation | User action | Expected behavior |
|---|---|---|
| Browse | Open My Calculations | Displays the authenticated user's calculations |
| Read | Click **View** | Displays calculation details |
| Edit | Click **Edit**, modify values, and select **Update Calculation** | Updates the same record |
| Add | Enter operands, choose an operation, and select **Save Calculation** | Creates a saved record |
| Delete | Click **Delete** and confirm | Removes the selected record |

All six calculation types support the complete BREAD lifecycle.

### Example Calculations

| Operand A | Operand B | Operation | Result |
|---:|---:|---|---:|
| 10 | 5 | Add | 15 |
| 50 | 15 | Sub | 35 |
| 8 | 5 | Multiply | 40 |
| 20 | 4 | Divide | 5 |
| 2 | 5 | Power | 32 |
| 2 | -3 | Power | 0.125 |
| 9 | 0.5 | Power | 3 |
| -2 | 3 | Power | -8 |
| 0 | 0 | Power | 1 |
| 17 | 5 | Mod | 2 |
| -17 | 5 | Mod | 3 |
| 17 | -5 | Mod | -3 |
| 5.5 | 2 | Mod | 1.5 |

The application follows Python's modulus convention, where a nonzero remainder has the same sign as the divisor.

Exponentiation supports real-valued results. Negative bases with noninteger exponents are rejected.

The application defines zero raised to the zero power as 1, consistent with Python's exponentiation behavior.

### Invalid Calculation Examples

| Operation | A | B | Expected behavior |
|---|---:|---:|---|
| Divide | 10 | 0 | Division-by-zero error |
| Mod | 10 | 0 | Modulus-by-zero error |
| Power | 0 | -1 | Negative exponent error |
| Power | -4 | 0.5 | Unsupported complex result |
| Power | 10 | 1000 | Numeric overflow error |
| Any | Empty | 5 | Invalid operand error |

Invalid calculation requests must not create or overwrite saved records.

### Persistence and User Isolation

Refresh the dashboard after creating, editing, or deleting a calculation to verify PostgreSQL persistence.

Log in with a different user account to verify that another user's records are not visible or accessible.

Click **Logout** to remove the locally stored JWT and return to the login page.

## Manual API Testing (Swagger UI)

Open <http://localhost:8000/docs>.

### Public Exponentiation

Send a POST request to `/power`:

```json
{
    "a": 2,
    "b": 5
}
```

Expected response — HTTP 200:

```json
{
    "result": 32.0
}
```

### Public Modulus

Send a POST request to `/modulus`:

```json
{
    "a": 17,
    "b": 5
}
```

Expected response — HTTP 200:

```json
{
    "result": 2.0
}
```

### Authenticate

1. Register a user with `POST /register`.
2. Log in using `POST /login`.
3. Copy the returned JWT.
4. Use Swagger's **Authorize** dialog to authenticate.

Never publish actual JWT tokens in screenshots or source control.

### Update a User Profile

Send an authenticated PUT request to `/users/me`:

```json
{
    "username": "updated_username",
    "email": "updated@example.com",
    "current_password": "CurrentPassword123"
}
```

Expect HTTP 200 and updated user information.

The example password and email are demonstration values only.

### Change a Password

Send an authenticated PUT request to `/users/me/password`:

```json
{
    "current_password": "CurrentPassword123",
    "new_password": "NewPassword456"
}
```

Expect HTTP 200 for a valid password change.

### Create an Advanced Calculation

Send an authenticated POST request to `/calculations`:

```json
{
    "a": 2.0,
    "b": 5.0,
    "type": "Power"
}
```

Expect HTTP 201, a generated calculation ID, the authenticated user's ID, and a result of 32.0.

### Browse and Read

Use:

```text
GET /calculations

GET /calculations/{calculation_id}
```

Only calculations belonging to the authenticated user should be accessible.

### Edit an Advanced Calculation

Send an authenticated PUT request to `/calculations/{calculation_id}`:

```json
{
    "a": 17.0,
    "b": 5.0,
    "type": "Mod"
}
```

Expect HTTP 200, the same calculation ID and owner, and an updated result of 2.0.

### Delete a Calculation

Send:

```text
DELETE /calculations/{calculation_id}
```

Expect HTTP 204 with no response body.

### Negative API Testing

| Scenario | Expected response |
|---|---|
| Missing or invalid JWT | 401 Unauthorized |
| Invalid login credentials | 401 Unauthorized |
| Invalid operands | 400 Bad Request |
| Unsupported operation type | 400 Bad Request |
| Division or modulus by zero | 400 Bad Request |
| Invalid exponentiation | 400 Bad Request |
| Nonfinite operands or results | 400 Bad Request |
| Numeric overflow | 400 Bad Request |
| Missing calculation | 404 Not Found |
| Another user's calculation | 404 Not Found |
| Duplicate registration or profile information | 409 Conflict |

The application's custom request validation handler returns HTTP 400 instead of FastAPI's default HTTP 422 response.

Calculation ownership is determined by the authenticated user, not by a client-supplied user ID.

## Automated Testing and Code Coverage

### Testing Strategy

The project uses three complementary testing levels:

| Testing level | Purpose |
|---|---|
| Unit testing | Verify individual operations, schemas, models, factories, and error handling |
| Integration testing | Verify API behavior, database persistence, migrations, authentication, and authorization |
| End-to-end testing | Verify complete user workflows through a real Chromium browser |

### Test Environment

Tests use the isolated `fastapi_test_db` database.

**Never execute automated tests against the normal `fastapi_db` database.**

Test fixtures may drop and recreate database tables and remove existing records.

Start PostgreSQL and stop the normal web container:

```bash
docker compose stop web

docker compose up -d db

docker compose exec db \
  psql -U postgres -d postgres -c '\l'
```

Create the test database once if it does not exist:

```bash
docker compose exec db \
  psql -U postgres -d postgres \
  -c 'CREATE DATABASE fastapi_test_db;'
```

Configure both testing terminals:

```bash
source .venv/bin/activate

export TEST_DATABASE_URL="postgresql://postgres:postgres@localhost:5433/fastapi_test_db"

export DATABASE_URL="$TEST_DATABASE_URL"
```

Both processes must use the same JWT configuration, including the same `SECRET_KEY`.

Install Chromium if necessary:

```bash
python -m playwright install chromium
```

If browser system dependencies are missing:

```bash
python -m playwright install --with-deps chromium
```

### Start the Test Server — Terminal 1

```bash
python -m app.database_init

python -m uvicorn main:app \
  --host 127.0.0.1 \
  --port 8000
```

### Execute Tests — Terminal 2

Run all unit tests:

```bash
python -m pytest tests/unit/ -v --no-cov
```

Run all integration tests:

```bash
python -m pytest tests/integration/ -v --no-cov
```

Run all Playwright tests:

```bash
python -m pytest tests/e2e/ \
  -v --run-slow --no-cov
```

### Feature 1 Testing

```bash
python -m pytest \
  tests/unit/test_user_profile.py \
  tests/integration/test_user_profile_api.py \
  tests/e2e/test_profile_e2e.py \
  -v --run-slow --no-cov
```

Feature 1 tests cover:

- Valid profile updates.
- Duplicate username and email rejection.
- Invalid profile inputs.
- Current password verification.
- Password strength requirements.
- Password reuse prevention.
- Bcrypt byte-length validation.
- Unauthorized account modification.
- Cross-user isolation.
- Profile navigation.
- Password change and subsequent login.

### Feature 2 Testing

Advanced unit tests:

```bash
python -m pytest \
  tests/unit/test_advanced_operations.py \
  tests/unit/test_advanced_calculation_factory.py \
  tests/unit/test_advanced_calculation_schemas.py \
  -v --no-cov
```

Advanced integration tests:

```bash
python -m pytest \
  tests/integration/test_advanced_calculation_api.py \
  tests/integration/test_migrations.py \
  -v --no-cov
```

Calculation browser tests:

```bash
python -m pytest \
  tests/e2e/test_calculation_e2e.py \
  -v --run-slow --no-cov
```

Feature 2 testing covers:

- Integer and decimal operands.
- Positive, negative, zero, and fractional exponents.
- Python modulus sign conventions.
- Division and modulus by zero.
- Unsupported complex results.
- Nonfinite operands.
- Operand conversion overflow.
- Exponentiation result overflow.
- Calculation Factory operation mapping.
- Pydantic validation.
- Database constraint migration.
- Migration repeatability and rollback.
- Public API calculations without persistence.
- Advanced BREAD operations.
- Failed updates preserving existing records.
- JWT authentication.
- Cross-user authorization.
- Browser validation and result display.
- Editing between Power and Mod calculation types.
- Persistence after refreshing the dashboard.

### Complete Regression Suite

```bash
python -m pytest \
  --run-slow \
  -v \
  --cov-reset \
  --cov=app \
  --cov-report=term-missing \
  --cov-report=html \
  --cov-fail-under=100 \
  -W error::RuntimeWarning
```

Open `htmlcov/index.html` to view the HTML coverage report.

The project enforces 100% statement coverage for the Python `app` package.

The coverage measurement does not include JavaScript, HTML, every line of `main.py`, or every possible execution branch. Those components are additionally exercised through integration and browser tests.

### Local Testing Results

Feature 2 regression testing was completed on December 8, 2026.

| Test category | Test cases |
|---|---:|
| Unit tests | 189 |
| Integration tests | 184 |
| Playwright E2E tests | 65 |
| **Total** | **438** |

| Coverage metric | Result |
|---|---:|
| Executable application statements | 458 |
| Covered statements | 458 |
| Missed statements | 0 |
| Application statement coverage | 100% |

The full regression suite includes the original application functionality, Feature 1, and Feature 2.

An order-dependent database initialization test failure discovered during full regression testing was addressed by patching the current database module instead of a potentially stale engine reference.

### Development Progress

| Development stage | Application statements | Statement coverage |
|---|---:|---:|
| Assignment 14 baseline | 350 | 100% |
| Feature 1 | 408 | 100% |
| Feature 2 | 458 | 100% |
| Feature 3 | Pending | Pending |

The automated test suite has expanded from 180 baseline tests to 438 test cases, an increase of 258 tests.

The application has increased from 350 to 458 executable statements while maintaining 100% statement coverage.

### Restore the Normal Application

After completing automated testing, stop the local Uvicorn process using `Ctrl+C`.

Clear the test environment:

```bash
unset DATABASE_URL TEST_DATABASE_URL
```

If a temporary test `SECRET_KEY` was exported, unset it as well.

Restart the normal Docker application:

```bash
docker compose up -d --build
```

## Security Considerations

The application implements multiple security controls.

### Authentication

- JWT bearer authentication.
- Configurable JWT expiration.
- bcrypt password hashing.
- Current-password verification for profile and password changes.
- Authentication checks on protected endpoints.

### Authorization

- Calculation ownership enforced by the backend.
- Account modifications restricted to the authenticated user.
- Users cannot browse, read, modify, or delete another user's calculations.
- HTTP 404 responses for inaccessible calculation records.

### Input Validation

- Pydantic request validation.
- Supported calculation type validation.
- Numeric operand validation.
- Advanced mathematical domain checks.
- Numeric overflow protection.
- Database constraints.
- Password strength and byte-length validation.

Client-side validation improves usability but does not replace backend validation.

### Data Protection

- Password hashes are not exposed in public user responses.
- Secrets are maintained outside version control.
- Database migrations use transactions.
- Invalid updates preserve existing database records.
- SQLAlchemy is used for parameterized application queries.
- Dynamic frontend messages use safe text rendering.

### Known Limitations

The application is designed for educational demonstration and is not presented as a fully production-hardened system.

Current limitations include:

- JWT storage in localStorage is accessible to JavaScript.
- Client-side logout does not revoke previously issued JWTs.
- Previously issued JWTs may remain valid after a password change until expiration.
- Additional rate limiting and account lockout controls would be appropriate in production.
- A complete email verification workflow is not implemented.
- Floating-point arithmetic has inherent precision limitations.
- Database migration downgrades are not automated.
- Statement coverage alone does not guarantee exhaustive behavioral coverage.
- Deployment would require production-grade secrets, TLS, database credentials, and infrastructure configuration.

## CI/CD with GitHub Actions

Workflow:

```text
.github/workflows/test.yml
```

Workflow name:

```text
Final Project CI/CD
```

The workflow runs on:

- Pushes to `main`.
- Pushes to `final-project`.
- Pushes to `feature/**`.
- Pull requests targeting `main` or `final-project`.
- Manual workflow dispatch.

### Pipeline Stages

#### 1. Test

- Start PostgreSQL 16 with an isolated test database.
- Configure Python 3.14.
- Generate a temporary JWT secret.
- Install application dependencies.
- Verify dependency consistency.
- Install Chromium and browser dependencies.
- Start FastAPI.
- Run unit, integration, and Playwright tests.
- Enforce 100% application statement coverage.
- Upload the HTML coverage report.

#### 2. Docker Security Scan

- Build the application Docker image.
- Scan the image using Trivy.
- Fail for configured HIGH and CRITICAL vulnerabilities with available fixes.
- Retain the scanned image for eligible deployments.

#### 3. Deploy to Docker Hub

- Download the previously scanned Docker image.
- Authenticate using configured Docker Hub credentials.
- Tag the image with the Git commit SHA.
- Apply the branch-specific deployment tag.
- Publish the Docker image.

### Branch Deployment Policy

| Branch or event | Tests | Security scan | Docker Hub deployment |
|---|---|---|---|
| `feature/**` push | Yes | Yes | No |
| `final-project` push | Yes | Yes | Yes |
| `main` push | Yes | Yes | Yes |
| Pull request | Yes | Yes | No |
| Manual dispatch | Yes | Yes | No |

Security scanning and deployment depend on successful completion of the preceding pipeline stages.

Feature branches intentionally skip Docker Hub deployment.

### GitHub Actions Configuration

Configure the following under repository Settings → Secrets and variables → Actions:

| Type | Name | Purpose |
|---|---|---|
| Variable | `DOCKERHUB_USERNAME` | Docker Hub namespace |
| Secret | `DOCKERHUB_TOKEN` | Docker Hub access token with push permissions |

Never commit Docker Hub credentials directly to the repository.

GitHub Actions:

<https://github.com/aa3989/final-project/actions>

Remote testing, scanning, and deployment results should be verified against the corresponding workflow run.

## Docker Hub

Docker Hub repository:

[aby3989/final-project](https://hub.docker.com/r/aby3989/final-project)

[Available image tags](https://hub.docker.com/r/aby3989/final-project/tags)

### Deployment Tags

| Tag | Purpose |
|---|---|
| `final-project` | Integration branch image |
| `latest` | Main branch image |
| Git commit SHA | Image associated with a specific source revision |

Pull the integration branch image after a successful deployment:

```bash
docker pull aby3989/final-project:final-project
```

Pull the main branch image:

```bash
docker pull aby3989/final-project:latest
```

The image requires PostgreSQL and appropriate environment variables to run.

During feature development, Docker Hub tags represent the most recently deployed eligible branch revision, not necessarily the latest local feature branch.

## Git Development Workflow

The project uses separate branches for individual features.

```text
main
  |
  +-- final-project
        |
        +-- feature/user-profile
        |
        +-- feature/advanced-calculations
        |
        +-- Report & History feature branch (planned)
```

Development practices:

1. Create a dedicated feature branch from `final-project`.
2. Implement functionality in incremental steps.
3. Commit meaningful implementation changes.
4. Add unit, integration, and end-to-end tests.
5. Complete regression and security verification.
6. Update documentation.
7. Push the completed feature branch.
8. Verify GitHub Actions testing and security scanning.
9. Merge the feature using a merge commit.
10. Verify integration branch deployment.

Merge commits preserve the individual feature development histories.

The `main` branch will receive the completed final project after all three features have been integrated and verified.

## Final Project Reflection

### Feature 1 — User Profile & Password Change

Implementing user profile management extended the application's authentication system beyond registration and login.

The feature required secure account updates, current-password verification, duplicate account information handling, password validation, and bcrypt hashing.

One important design decision was to enforce account ownership through the authenticated user's identity rather than accepting a user ID from the frontend. This prevents users from modifying other accounts through manipulated requests.

The frontend was integrated with the existing dashboard and authentication flow while preserving the application's styling.

Testing covered successful profile updates, invalid passwords, duplicate account information, unauthorized requests, user isolation, and complete password change workflows.

This feature demonstrates the importance of separating authentication, authorization, validation, and presentation logic.

### Feature 2 — Additional Calculation Types

Implementing exponentiation and modulus demonstrated that adding a new feature to a full-stack application involves more than introducing new mathematical functions.

The Calculation Factory was extended to support both operations while preserving the original four calculation types.

Mathematical edge cases required explicit handling of negative exponents, unsupported complex results, zero divisors, nonfinite operands, and numeric overflow.

Python and JavaScript use different conventions for remainder calculations involving negative operands. The backend therefore remains the authoritative source of calculation results.

Another important challenge involved database compatibility. SQLAlchemy's `create_all()` does not update existing table constraints, so a transactional, versioned migration was introduced to support the new operation types without deleting existing data.

A schema validation issue discovered during development demonstrated the importance of ensuring that Pydantic validators are registered on the correct request model.

Full regression testing also exposed an order-dependent database initialization mock. Correcting the mock to reference the current database module improved test isolation without weakening the assertions.

The feature was tested across individual mathematical operations, the Calculation Factory, request schemas, database migrations, API endpoints, authentication, authorization, and real browser workflows.

The automated test suite and application coverage measurements demonstrate continued development while preserving the original application's functionality.

### Feature 3 — Report & Calculation History Dashboard

Reflection will be added after implementation, testing, and integration.

### Overall Reflection

The incremental feature-branch workflow supports traceable development, focused testing, and regression prevention.

Maintaining the original BREAD functionality throughout development demonstrates the benefits of modular architecture and automated testing.

The project combines backend development, frontend integration, database management, security, automated quality assurance, containerization, and CI/CD into a complete software development workflow.

Future improvements may include production-grade session management, additional authentication protections, database migration downgrade support, expanded reporting functionality, and more comprehensive behavioral coverage.

