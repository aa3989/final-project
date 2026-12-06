# Assignment 14 — Authenticated Calculation BREAD and Playwright E2E Testing


A full-stack FastAPI and PostgreSQL calculator application that supports user registration, JWT-based authentication, and user-specific calculation management. Assignment 14 builds on Assignment 13 by integrating all five BREAD (Browse, Read, Edit, Add, Delete) operations into the frontend, enforcing calculation ownership in the backend, and extending automated testing for positive and negative scenarios.

## Features

- User registration and login with bcrypt password hashing and JWT bearer authentication.
- Responsive HTML, CSS, JavaScript and Jinja2 pages, including an authenticated My Calculations dashboard.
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
| GET | `/my-calculations` | Calculation dashboard | Client-side login check | 200 |
| GET | `/calculations` | Browse owned calculations | Bearer JWT | 200 |
| GET | `/calculations/{calculation_id}` | Read an owned calculation | Bearer JWT | 200 |
| PUT | `/calculations/{calculation_id}` | Edit and recalculate | Bearer JWT | 200 |
| POST | `/calculations` | Add an owned calculation | Bearer JWT | 201 |
| DELETE | `/calculations/{calculation_id}` | Delete an owned calculation | Bearer JWT | 204 |
| GET | `/health` | Application health check | No | 200 |

The original arithmetic endpoints (`POST /add`, `/subtract`, `/multiply`, `/divide`) are retained. The dashboard HTML redirects unauthenticated visitors to login; authorization is enforced by the calculation API on the server.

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

Assignment 14 is developed on the `assignment14` branch and merged into `main`. Use `git switch assignment14` to review the feature branch. If the repository has been renamed, use its current clone URL and directory instead.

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

# Complete test suite and coverage enforcement
python -m pytest --run-slow -v \
  --cov=app \
  --cov-report=term-missing \
  --cov-report=html \
  --cov-fail-under=100 \
  -W error::RuntimeWarning
```

Open `htmlcov/index.html` to view the HTML coverage report. Coverage measures Python statements in the `app` package; it does not measure JavaScript coverage or every line of `main.py`.

### Local testing results

The December 6, 2026 local test run recorded 180 passing tests and 100% application statement coverage (350 statements, zero missed). The database initialization runtime warning was subsequently addressed by updating the entry-point unit test to use `runpy.run_path()`.

| Test category | Test cases |
|---|---:|
| Unit tests | 49 |
| Integration tests | 104 |
| Playwright E2E tests | 27 |
| **Total** | **180** |
| **Application statement coverage** | **100% (350/350)** |

Assignment 14 adds 20 calculation Playwright test cases: eight positive cases and twelve negative cases. They cover the full BREAD lifecycle, supported arithmetic operations, invalid inputs, unauthorized access, logout, cross-user isolation, missing calculations, invalid edits, cancelled deletion and persistence after refreshing.

After testing, stop Uvicorn with `Ctrl+C` and clear the temporary test environment before restarting the normal application:

```bash
unset DATABASE_URL TEST_DATABASE_URL
# If you exported a temporary test SECRET_KEY, unset it as well.
docker compose up -d --build
```

## CI/CD with GitHub Actions

The workflow is located at `.github/workflows/test.yml`. It runs on pushes to `main`, `assignment14` and `feature/**`, on pull requests targeting `main` or `assignment14`, and supports manual triggering.

1. **Test:** starts PostgreSQL 16, installs Python dependencies and Playwright, starts FastAPI, runs the complete test suite and enforces 100% application coverage.
2. **Docker security scan:** builds the application image and scans it using Trivy for configured HIGH/CRITICAL vulnerabilities.
3. **Deploy to Docker Hub:** publishes the scanned image following successful testing and security scanning on eligible branch pushes.

GitHub repository settings under **Secrets and variables → Actions**:

| Type | Name | Purpose |
|---|---|---|
| Variable | `DOCKERHUB_USERNAME` | Docker Hub namespace |
| Secret | `DOCKERHUB_TOKEN` | Access token with push permissions |

The deployment uses a commit-SHA tag and a branch-specific tag. Pull requests and feature branches do not publish Docker images. Check the corresponding GitHub Actions run to verify the actual remote test, scan and deployment results.

## Docker Hub

Repository: [aby3989/assignment14](https://hub.docker.com/r/aby3989/assignment14)

[Image tags](https://hub.docker.com/r/aby3989/assignment14/tags)

After successful deployment, pull the Assignment 14 branch image or the main branch image:

```bash
docker pull aby3989/assignment14:assignment14
docker pull aby3989/assignment14:latest
```

| Tag | Purpose |
|---|---|
| `assignment14` | Assignment 14 branch build |
| `latest` | Main branch build |
| Commit SHA | Image associated with a specific Git commit |

The image requires a PostgreSQL database and appropriate environment variables to run.