# Final Project — Full-Stack FastAPI Calculator

## Final Project Overview

This project extends the existing full-stack FastAPI calculator application with additional functionality, enhanced security, responsive frontend integration, comprehensive automated testing, and continuous integration and deployment.

The application uses FastAPI, SQLAlchemy, PostgreSQL, Pydantic, JWT authentication, bcrypt password hashing, Jinja2 templates, Docker, Pytest, Playwright, and GitHub Actions.

### Final Project Features

- [x] User Profile & Password Change
- [ ] Additional Calculation Types — Exponentiation and Modulus
- [ ] Report & Calculation History Dashboard

All existing Browse, Read, Edit, Add, and Delete (BREAD) calculation operations are maintained throughout development.

Each new feature is developed in a dedicated Git branch with individual implementation and testing commits. Completed features are integrated into the final-project branch using merge commits to preserve development history.

## Features

- User registration and login with bcrypt password hashing and JWT bearer authentication.
- Responsive HTML, CSS, JavaScript and Jinja2 pages, including authenticated My Calculations and My Profile dashboards with a consistent dark theme.
- Authenticated username/email updates and secure password changes, with current-password verification, duplicate-account protection and client/server validation.
- Browse, read, edit, add and delete calculations belonging to the logged-in user.
- Support for addition, subtraction, multiplication and division through the Calculation Factory.
- Client-side and server-side validation, including required operands, invalid operations, division by zero and nonfinite results.
- PostgreSQL persistence through SQLAlchemy, with each calculation linked to its owner through `user_id`.
- Deletion confirmation, edit cancellation, feedback messages, login navigation and logout.
- Unit, database integration, API integration and Playwright end-to-end tests.
- GitHub Actions CI/CD, Trivy security scanning and Docker Hub image publishing.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python 3.14, FastAPI, Pydantic v2 |
| Frontend | HTML5, CSS3, JavaScript, Fetch API, Jinja2 |
| Database | PostgreSQL 16, SQLAlchemy |
| Authentication | bcrypt, JWT (HS256) |
| Testing | pytest, pytest-cov, Playwright (Chromium) |
| Deployment | Docker, Docker Compose, GitHub Actions, Trivy, Docker Hub |

## API Endpoints

| Method | Endpoint | Purpose | Authentication | Success status |
|---|---|---|---|---|
| GET | `/` | Calculator homepage | No | 200 |
| GET | `/register` | Registration page | No | 200 |
| POST | `/register` | Register a user | No | 201 |
| GET | `/login` | Login page | No | 200 |
| POST | `/login` | Log in and obtain a JWT | No | 200 |
| POST | `/users/register` | Registration API alias | No | 201 |
| POST | `/users/login` | Login API alias | No | 200 |
| GET | `/users/me` | Current user information | Bearer JWT | 200 |
| PUT | `/users/me` | Update the current user's username and email | Bearer JWT | 200 |
| PUT | `/users/me/password` | Change the current user's password | Bearer JWT | 200 |
| GET | `/profile` | Profile and password management page | Client-side login check | 200 |
| GET | `/my-calculations` | Calculation dashboard | Client-side login check | 200 |
| GET | `/calculations` | Browse owned calculations | Bearer JWT | 200 |
| GET | `/calculations/{calculation_id}` | Read an owned calculation | Bearer JWT | 200 |
| PUT | `/calculations/{calculation_id}` | Edit and recalculate | Bearer JWT | 200 |
| POST | `/calculations` | Add an owned calculation | Bearer JWT | 201 |
| DELETE | `/calculations/{calculation_id}` | Delete an owned calculation | Bearer JWT | 204 |
| GET | `/health` | Application health check | No | 200 |

The original arithmetic endpoints (`POST /add`, `/subtract`, `/multiply`, `/divide`) are retained. The dashboard and profile HTML redirect unauthenticated visitors to login; authorization is enforced by the protected APIs on the server.

## Local Setup (Ubuntu / WSL)

### Prerequisites

Install Git, Python 3.14, Docker and Docker Compose. Use a Python virtual environment for local testing.

### Clone and install

```bash
# Use the GitHub repository URL for this project.
git clone git@github.com:aa3989/module13_assignment13.git
cd module13_assignment13
git switch main
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m playwright install chromium
```

Assignment 14 is the baseline for this final project. During development, use `git switch final-project` for the integrated final-project branch after it is available locally, or `git switch feature/user-profile` to review the first feature. After the final merge, `main` will contain the completed project. If the repository has been renamed, use its current clone URL and directory instead.

### Environment variables

Create a local `.env` file with a randomly generated JWT secret if one does not already exist:

```bash
if [ ! -f .env ]; then
  python -c 'import secrets; print("SECRET_KEY=" + secrets.token_urlsafe(48))' > .env
fi
```

Never commit `.env`, JWT tokens or Docker Hub access tokens. The default JWT algorithm is HS256 and the default token lifetime is 30 minutes. The Compose web service connects to `db:5432/fastapi_db`; PostgreSQL is exposed to the WSL host at `localhost:5433`.

### Start the application

```bash
docker compose up -d --build
docker compose ps
docker compose logs web --tail=50
```

The web service initializes missing database tables before starting Uvicorn. SQLAlchemy's `create_all()` creates missing tables but does not migrate existing schemas. An older database without calculation ownership columns requires a schema migration before use.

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

```bash
curl -i http://localhost:8000/health
```

Expected status: `200 OK`. To stop the application while retaining the PostgreSQL volume, run `docker compose down`. Do not use `docker compose down -v` unless you intend to remove stored data.

## Frontend Usage

### Registration and login

1. Open `/register` and enter your name, unique username, valid email and password. The password must contain at least six characters, including an uppercase letter, a lowercase letter and a number.
2. Confirm the password and register the account.
3. Open `/login`, enter the registered email and password, and click **Login**.
4. After the `Login successful!` message appears, click **Go to My Calculations**.
5. The browser stores the JWT as `access_token` in `localStorage` and includes it in the Authorization header for protected API requests.

### Feature 1 — User Profile & Password Change

The My Profile page contains two independent forms for account information and password management. It matches the existing dark theme and uses a responsive two-column layout that stacks on smaller screens.

1. Log in and navigate to **My Calculations**.
2. Click **My Profile** to retrieve your current username and email.
3. Enter the updated username and email, provide your current password, and click **Save Profile**.
4. Refresh the page to verify persistence.
5. To change your password, enter your current password, a new password and its confirmation, then click **Change Password**.
6. Log out and log in using your updated email and new password. The old password should no longer work.
7. Use **Back to My Calculations** to return to the dashboard.

Replacement passwords must be at least eight characters long, include uppercase and lowercase letters and a number, and fit within bcrypt's 72-byte UTF-8 limit. The confirmation must match. The original registration policy is unchanged.

#### Backend and database integration

- `app/schemas/user.py`: `ProfileUpdate` and `PasswordChange` validate request fields and reject unexpected fields.
- `app/models/user.py`: `change_password()` verifies the current password, rejects immediate reuse and hashes the replacement.
- `app/routers/users.py`: protected profile and password endpoints use the authenticated user ID, SQLAlchemy transactions and a safe response schema. Duplicate username/email changes trigger rollback and HTTP 409. Changing the email resets its verification status.
- `main.py`: renders `/profile`.
- `templates/profile.html`: loads account data using the JWT and submits authenticated requests with client-side validation.
- `templates/calculations.html`: adds profile navigation while retaining existing BREAD operations.

No new database columns or migration are required for Feature 1; it uses the existing `users` table.

### Calculation BREAD workflow

| Operation | User action | Expected behavior |
|---|---|---|
| Browse | Open My Calculations | Displays only the current user's saved calculations. |
| Read | Click **View** | Displays the ID, operands, operation and result. |
| Edit | Click **Edit**, change values, then click **Update Calculation** | Updates the same record and recalculates the result. |
| Add | Enter two operands, select an operation and click **Save Calculation** | Saves a new record and refreshes the history. |
| Delete | Click **Delete** and confirm | Removes the selected record; cancelling preserves it. |

Example calculations:

| Operand A | Operand B | Operation | Result |
|---:|---:|---|---:|
| 10 | 5 | Add | 15 |
| 50 | 15 | Sub | 35 |
| 8 | 5 | Multiply | 40 |
| 20 | 4 | Divide | 5 |

Try dividing by zero to verify the `Cannot divide by zero.` validation message. Refresh the dashboard after adding, editing or deleting a calculation to verify persistence. Log in with a second account to verify that the original user's records are not visible.

Click **Logout** to remove the stored JWT and return to login. Client-side logout does not revoke a previously issued JWT on the server; it remains valid until expiration. Browser local storage is used for this assignment demonstration and is accessible to JavaScript, so a production application would need a more robust session and token-storage strategy.

## Manual API Testing (Swagger UI)

Open <http://localhost:8000/docs> and use **Try it out** for the following steps:

1. Register a new user with `POST /register`.
2. Log in with `POST /login` using the username or email in the `username` field and the registered password.
3. Copy the returned JWT into Swagger's **Authorize** dialog. Do not include real tokens in screenshots or source control.
4. Create a calculation with `POST /calculations`:

   ```json
   {
     "a": 10.0,
     "b": 5.0,
     "type": "Add"
   }
   ```

   Expect HTTP 201, a generated `id`, the authenticated `user_id` and a result of `15.0`. Use the generated ID for subsequent requests.

5. Browse with `GET /calculations` and read the record with `GET /calculations/{calculation_id}`.
6. Edit the record with `PUT /calculations/{calculation_id}`:

   ```json
   {
     "a": 20.0,
     "b": 4.0,
     "type": "Divide"
   }
   ```

   Expect HTTP 200, the same ID and owner, and a recalculated result of `5.0`.
7. Delete the record with `DELETE /calculations/{calculation_id}`. Expect HTTP 204 with no response body.
8. Verify the negative scenarios below.

| Negative scenario | Expected response |
|---|---|
| Missing or invalid JWT | 401 Unauthorized |
| Invalid credentials | 401 Unauthorized |
| Invalid operands, unsupported operation or division by zero | 400 Bad Request |
| Nonfinite calculation result | 400 Bad Request |
| Missing calculation ID or accessing another user's calculation | 404 Not Found |
| Duplicate registration | 409 Conflict |

The application's custom request validation handler returns HTTP 400 instead of FastAPI's default 422. Ownership is determined by the authenticated user, not a client-supplied user ID.

### Profile and password API requests

Authorize Swagger with a disposable test account's JWT and call `GET /users/me` to view its current information. Verify that passwords and hashes are not returned.

Update the account with `PUT /users/me`:

```json
{
  "username": "updateduser",
  "email": "updated@example.com",
  "current_password": "SecurePass123"
}
```

Expect HTTP 200 and verify the updated information using `GET /users/me`.

Change the password with `PUT /users/me/password`:

```json
{
  "current_password": "SecurePass123",
  "new_password": "NewSecurePass456"
}
```

Expect HTTP 200. Log in with the updated email and new password; verify that the old password returns HTTP 401. These are demonstration credentials only.

| Profile/password negative scenario | Expected response |
|---|---|
| Incorrect current password | 400 Bad Request |
| Invalid username or email | 400 Bad Request |
| Weak or excessively long replacement password | 400 Bad Request |
| Replacement matches current password | 400 Bad Request |
| Unexpected request fields | 400 Bad Request |
| Missing or invalid JWT | 401 Unauthorized |
| Duplicate username or email | 409 Conflict |

Password confirmation mismatch is rejected in the browser before an API request is sent.

## Security Enhancements

- JWT authentication and user-specific access control protect profile and calculation APIs.
- bcrypt protects stored passwords; current-password verification is required for profile and password updates.
- Pydantic validation rejects invalid input and unexpected fields.
- Database uniqueness constraints and transaction rollback protect account consistency.
- API response models exclude password hashes.
- SQLAlchemy echo logging is disabled to reduce sensitive query-parameter exposure.
- Frontend messages use `textContent` rather than `innerHTML`.
- Environment secrets and generated test artifacts are excluded from version control.

The existing localStorage JWT architecture is retained for compatibility. Previously issued tokens remain valid until expiration, even after password changes or logout. Further improvements include server-side token revocation, secure HttpOnly cookies with CSRF protection, login rate limiting, consistent registration/password-change policies, email verification and production HTTPS. Resetting the email verification flag does not itself send a verification email.

## Automated Testing and Code Coverage

### Test environment

Tests use the isolated `fastapi_test_db` database. **Never run tests against the normal `fastapi_db` database**, because test fixtures drop and recreate tables and remove records.

Start PostgreSQL and stop the normal web container:

```bash
docker compose stop web
docker compose up -d db
docker compose exec db psql -U postgres -d postgres -c '\l'
```

Create the test database once if it is missing:

```bash
docker compose exec db psql -U postgres -d postgres -c 'CREATE DATABASE fastapi_test_db;'
```

In both terminals used for testing, activate the virtual environment and set the database URLs:

```bash
source .venv/bin/activate
export TEST_DATABASE_URL="postgresql://postgres:postgres@localhost:5433/fastapi_test_db"
export DATABASE_URL="$TEST_DATABASE_URL"
```

Both processes must use the same JWT configuration, including `SECRET_KEY` from the local `.env` file or the same temporary test secret. Ensure Chromium is installed (`python -m playwright install chromium`). If Linux browser dependencies are missing, run `python -m playwright install --with-deps chromium`.

### Start the test server (Terminal 1)

If the existing E2E fixture starts Uvicorn automatically, do not start a second server. Otherwise use the following commands:

```bash
python -m app.database_init
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

### Run tests (Terminal 2)

```bash
# Calculation unit tests
python -m pytest tests/unit/test_calculation.py -v --no-cov

# Calculation database and API integration tests
python -m pytest tests/integration/test_calculation.py tests/integration/test_calculation_api.py -v --no-cov

# All calculation browser tests
python -m pytest tests/e2e/test_calculation_e2e.py -v --no-cov

# Profile and password unit tests
python -m pytest tests/unit/test_user_profile.py -v --no-cov

# Profile and password API integration tests
python -m pytest tests/integration/test_user_profile_api.py -v --no-cov

# Profile and password browser tests
python -m pytest tests/e2e/test_profile_e2e.py --run-slow -v --no-cov

# Complete test suite and coverage enforcement
python -m pytest --run-slow -v \
  --cov=app \
  --cov-report=term-missing \
  --cov-report=html \
  --cov-fail-under=100 \
  -W error::RuntimeWarning
```

Open `htmlcov/index.html` to view the HTML coverage report. Coverage measures Python statements in the `app` package; it does not measure JavaScript coverage or every line of `main.py`.

### Historical baseline testing results (Assignment 14)

The December 6, 2026 local test run recorded 180 passing tests and 100% application statement coverage (350 statements, zero missed). The database initialization runtime warning was subsequently addressed by updating the entry-point unit test to use `runpy.run_path()`.

| Test category | Test cases |
|---|---:|
| Unit tests | 49 |
| Integration tests | 104 |
| Playwright E2E tests | 27 |
| **Total** | **180** |
| **Application statement coverage** | **100% (350/350)** |

Assignment 14 adds 20 calculation Playwright test cases: eight positive cases and twelve negative cases. They cover the full BREAD lifecycle, supported arithmetic operations, invalid inputs, unauthorized access, logout, cross-user isolation, missing calculations, invalid edits, cancelled deletion and persistence after refreshing.

### Feature 1 test coverage

| Test file | Coverage areas |
|---|---|
| `tests/unit/test_user_profile.py` | Password hashing and replacement, invalid current password, reuse prevention, schema validation and mocked user lookup |
| `tests/integration/test_user_profile_api.py` | Authenticated profile updates, database persistence, duplicate-account rollback, verification flag reset, invalid credentials, JWT protection and user isolation |
| `tests/e2e/test_profile_e2e.py` | Login and navigation, profile persistence, password confirmation and strength, incorrect current password, password change and re-login, unauthenticated redirect |

The Feature 1 regression suite has been reported complete locally. Its exact passing test count and measured coverage have not yet been recorded here; the historical 180-test result above is not a final-project result. Record the actual full-suite summary after the latest run. The coverage gate remains 100% of application statements.

After testing, stop Uvicorn with `Ctrl+C` and clear the temporary test environment before restarting the normal application:

```bash
unset DATABASE_URL TEST_DATABASE_URL
# If you exported a temporary test SECRET_KEY, unset it as well.
docker compose up -d --build
```

## CI/CD with GitHub Actions

The workflow is located at `.github/workflows/test.yml`. The final-project workflow is intended to run on pushes to `main`, `final-project` and `feature/**`, on pull requests targeting `main` or `final-project`, and on manual triggering. Verify these triggers in the current workflow file before merging.

1. **Test:** starts PostgreSQL 16, installs Python dependencies and Playwright, starts FastAPI, runs the complete test suite and enforces 100% application coverage.
2. **Docker security scan:** builds the application image and scans it using Trivy for configured HIGH/CRITICAL vulnerabilities.
3. **Deploy to Docker Hub:** publishes the scanned image following successful testing and security scanning on eligible branch pushes (planned: `main` only for the final project).

GitHub repository settings under **Secrets and variables → Actions**:

| Type | Name | Purpose |
|---|---|---|
| Variable | `DOCKERHUB_USERNAME` | Docker Hub namespace |
| Secret | `DOCKERHUB_TOKEN` | Access token with push permissions |

The baseline deployment uses a commit-SHA tag and a branch-specific tag. For the final project, feature and parent branches should run tests and security scans without publishing images; publish only after a successful push to `main`. Verify the actual workflow conditions, tags and corresponding GitHub Actions results.

## Docker Hub

Existing Assignment 14 repository (baseline reference): [aby3989/assignment14](https://hub.docker.com/r/aby3989/final-project)

[Image tags](https://hub.docker.com/r/aby3989/final-project/tags)

After successful deployment, pull the final-project branch image or the main branch image:

```bash
docker pull aby3989/final-project:final-project
docker pull aby3989/final-project:latest
```

| Tag | Purpose |
|---|---|
| `assignment14` | Assignment 14 branch build |
| `latest` | Main branch build |
| Commit SHA | Image associated with a specific Git commit |

The image requires a PostgreSQL database and appropriate environment variables to run.

The final-project Docker Hub repository/tag and successful publication will be documented after final integration and deployment. The Assignment 14 links above are retained as baseline references, not evidence of a final-project image.

## Git Branching and Development Workflow

```text
main
└── final-project
    ├── feature/user-profile
    ├── feature/advanced-calculations
    └── feature/report-history
```

Each feature branch is created from the updated `final-project` branch after the previous feature is integrated. Commit meaningful backend, frontend, test, security and documentation changes locally. Push when a feature is ready for remote verification.

| Branch | Scope | Status |
|---|---|---|
| `feature/user-profile` | Profile and password management | Implemented; Docker/CI verification and merge pending |
| `feature/advanced-calculations` | Exponentiation and modulus | Planned |
| `feature/report-history` | User-specific calculation reports and statistics | Planned |
| `final-project` | Integrated features | In development |
| `main` | Final submission and deployment | Final merge pending |

## Project Reflection

### Feature 1 — User Profile & Password Change

The first feature reinforced how authentication, validation, database persistence and browser interactions work together. Reusing the existing bcrypt methods and JWT dependencies avoided duplicating authentication logic and kept account operations consistent with the previous application.

During development, the PostgreSQL connection errors revealed the difference between the container's internal port 5432 and the host port 5433. Configuring the isolated test database correctly helped me understand Docker networking and the importance of separating application and test data. A container naming conflict with Assignment 14 also highlighted the need to isolate development environments.

Matching the profile page to the existing dark theme and adding responsive navigation made the account management workflow more consistent. Unit, integration and Playwright tests provided different levels of confidence, from password validation to database persistence and logging in again using a changed password.

Using a feature branch and separate implementation commits helped organize the work and made changes easier to review. A future improvement would be to revoke existing JWTs after password changes and improve session management and email verification.

