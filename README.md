# Assignment 13 — JWT Authentication and Playwright E2E Testing

A FastAPI and PostgreSQL web application implementing **user registration, JWT-based login, and Calculation BREAD (Browse, Read, Edit, Add, Delete)**. The application uses Pydantic v2 for request/response validation, SQLAlchemy for persistence, a Calculation Factory for arithmetic operations, bcrypt password hashing, and GitHub Actions for tests, security scanning, and Docker Hub publishing.

Assignment 13 builds on the existing Assignment 12 backend by adding registration and login pages, client-side validation, JWT storage in `localStorage`, authenticated requests to a protected user endpoint, and positive and negative Playwright authentication tests. The existing calculation API and calculator page are retained. Full calculation BREAD integration into the front end is planned for Assignment 14.

## Features

- **Users:** register and log in using username or email; passwords are stored as bcrypt hashes rather than plaintext. Successful login returns a JWT bearer token.
- **Front end:** dark-themed, responsive calculator, registration and login pages built with HTML, CSS, JavaScript and Jinja2. Registration validates email, password requirements and password confirmation before submitting.
- **JWT handling:** successful login stores the bearer token in `localStorage` and sends it in the `Authorization` header to `GET /users/me`. Missing or invalid tokens are rejected with HTTP `401`.
- **Calculations:** create, list, retrieve, update, and delete stored calculations. Supported operations: `Add`, `Sub`, `Multiply`, and `Divide`. Results are recalculated server-side.
- **Validation:** Pydantic checks requests; duplicate registrations, invalid credentials, missing calculation IDs, invalid operation types, and division by zero return appropriate error responses.
- **Testing:** unit, API integration, database integration, and Playwright E2E tests against a separate PostgreSQL test database.
- **Delivery:** Docker/Compose, GitHub Actions, Trivy image scanning, and Docker Hub image publishing.

## API Endpoints

| Method | Endpoint | Purpose | Typical success status |
|---|---|---|---|
| `GET` | `/` | Display calculator homepage | `200 OK` |
| `GET` | `/register` | Display registration page | `200 OK` |
| `POST` | `/register` | Register a user | `201 Created` |
| `GET` | `/login` | Display login page | `200 OK` |
| `POST` | `/login` | Authenticate and return JWT | `200 OK` |
| `GET` | `/users/me` | Retrieve authenticated user (bearer token required) | `200 OK` |
| `POST` | `/users/register` | Register a user | `201 Created` |
| `POST` | `/users/login` | Verify credentials and return JWT | `200 OK` |
| `POST` | `/calculations` | Add a stored calculation | `201 Created` |
| `GET` | `/calculations` | Browse calculations | `200 OK` |
| `GET` | `/calculations/{calculation_id}` | Read one calculation | `200 OK` |
| `PUT` | `/calculations/{calculation_id}` | Edit and recalculate | `200 OK` |
| `DELETE` | `/calculations/{calculation_id}` | Delete a calculation | `204 No Content` |
| `GET` | `/health` | Application health check | `200 OK` |

The original arithmetic endpoints (`/add`, `/subtract`, `/multiply`, `/divide`) are also retained.

## Technology Stack

- Python 3.14, FastAPI, Pydantic v2
- HTML5, CSS3, JavaScript (Fetch API), Jinja2 templates
- SQLAlchemy and PostgreSQL 16
- bcrypt password hashing, JWT authentication
- pytest, pytest-cov, Playwright
- Docker and Docker Compose
- GitHub Actions and Trivy
- Docker Hub

## Local Setup (Ubuntu / WSL)

### Prerequisites

Install Git, Python 3.14, Docker with Docker Compose, and a working Python virtual environment.

### Clone and install

```bash
git clone git@github.com:aa3989/module13_assignment13.git
cd module13_assignment13
git switch assignment13
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m playwright install chromium
```

Replace the repository placeholders with the actual GitHub repository URL and local directory. The `assignment13` branch contains the assignment feature commits. After Assignment 13 is merged into `main`, you can stay on `main` instead of switching branches. Keep the feature branch for reviewing the commit history.

### Environment variables

Create a local `.env` file (never commit it). For development with the project’s Docker Compose file, a `SECRET_KEY` is required:

```bash
# Run only if .env does not already exist.
if [ ! -f .env ]; then
  python -c 'import secrets; print("SECRET_KEY=" + secrets.token_urlsafe(48))' > .env
fi
```

Other configuration defaults or Compose environment settings include `ALGORITHM=HS256` and `ACCESS_TOKEN_EXPIRE_MINUTES=30`. Inside Compose, FastAPI connects to PostgreSQL at `db:5432`; from the WSL host, PostgreSQL is exposed on `localhost:5433`.

### Start the application with Docker Compose

```bash
docker compose up -d --build
docker compose ps
docker compose logs web --tail=50
```

The web container initializes any missing application tables before launching Uvicorn. Database initialization uses `Base.metadata.create_all()`; it is **not** a replacement for schema migrations.

Service URLs:

- Calculator homepage: <http://localhost:8000/>
- Registration: <http://localhost:8000/register>
- Login: <http://localhost:8000/login>
- Health check: <http://localhost:8000/health>
- Swagger UI: <http://localhost:8000/docs>
- ReDoc: <http://localhost:8000/redoc>
- pgAdmin: <http://localhost:5050/>

Test the health endpoint:

```bash
curl -i http://localhost:8000/health
```

Expected HTTP status: `200 OK`.

Stop the application without removing stored PostgreSQL data:

```bash
docker compose down
```

**Warning:** Do not use `docker compose down -v` unless intentionally deleting the Compose-managed database volumes.

## Front-End Authentication

### Registration

1. Open <http://localhost:8000/register>.
2. Enter first name, last name, a unique username, a valid email address, and a password.
3. Use a password of at least six characters with an uppercase letter, a lowercase letter and a number. Confirm the password.
4. Click **Register**. A successful request to `POST /register` returns `201 Created` and displays `Registration successful!`.
5. Try a short password, invalid email or mismatched confirmation. The UI should display a validation error. Duplicate accounts are rejected by the server with `409 Conflict`.

### Login and JWT verification

1. Open <http://localhost:8000/login> and enter the registered email and password.
2. Click **Login**. The UI sends the email as the API's `username` field to `POST /login`.
3. On success, the server returns a JWT, which the browser stores as `access_token` in `localStorage`.
4. The browser sends `Authorization: Bearer <token>` to `GET /users/me` and displays `Login successful!` when verification succeeds.
5. Try an incorrect password. The server should return `401 Unauthorized` and the UI should display `Invalid email or password.` without retaining an access token.

To check token storage without exposing the token, open the browser developer console after a successful login and run:

```javascript
Boolean(localStorage.getItem("access_token"))
```

Expected: `true`. The configured JWT lifetime is 30 minutes by default. The server verifies the token rather than trusting the client. Local storage is used for the assignment demonstration; it is accessible to JavaScript and vulnerable to token theft through cross-site scripting. Production authentication would require a more carefully designed session and token-storage strategy.

The calculator homepage remains available at <http://localhost:8000/>. Full calculation BREAD front-end pages are outside this module's scope.

## Manual Testing Through OpenAPI (Swagger UI)

Open <http://localhost:8000/docs>, expand an endpoint, click **Try it out**, enter the JSON body or path parameter, and click **Execute**.

1. **Register** at `POST /register`:

   ```json
   {
     "first_name": "Jane",
     "last_name": "Doe",
     "email": "jane.assignment13@example.com",
     "username": "janeassignment13",
     "password": "SecurePass123"
   }
   ```

   Expected: `201 Created` and user information **without** a plaintext password or password hash. Repeating the same registration should return `409 Conflict`.

2. **Log in** at `POST /login`:

   ```json
   {
     "username": "janeassignment13",
     "password": "SecurePass123"
   }
   ```

   Expected: `200 OK`, a nonempty `access_token`, and `token_type: "bearer"`. A wrong password should return `401 Unauthorized`. Do not share real access tokens in screenshots.

3. **Add** a calculation at `POST /calculations`:

   ```json
   {
     "a": 10.0,
     "b": 5.0,
     "type": "Add"
   }
   ```

   Expected: `201 Created`, a generated `id`, and `result: 15.0`. Save the returned ID for the next steps.

4. **Browse** using `GET /calculations`. Expected: `200 OK` and a JSON list containing the saved calculation.
5. **Read** using `GET /calculations/{calculation_id}` and your saved ID. Expected: `200 OK` and the corresponding record.
6. **Edit** using `PUT /calculations/{calculation_id}` with:

   ```json
   {
     "a": 20.0,
     "b": 4.0,
     "type": "Divide"
   }
   ```

   Expected: `200 OK`, the same ID, and `result: 5.0`.
7. **Delete** using `DELETE /calculations/{calculation_id}`. Expected: `204 No Content`. Reading that ID afterward should return `404 Not Found`.
8. **Validation checks:** division by zero and unsupported operations should return `400 Bad Request`. This application uses a custom validation handler that returns HTTP `400` rather than FastAPI’s default `422`.

### Verify a protected request

After obtaining a JWT from `POST /login`, use Swagger's **Authorize** control for the bearer authentication scheme, then execute `GET /users/me`. Alternatively, enter the token locally when prompted by the following shell commands:

```bash
read -rs -p "JWT: " TOKEN; echo
curl -i -H "Authorization: Bearer $TOKEN" http://localhost:8000/users/me
unset TOKEN
```

A valid token returns `200 OK` and the current user's information. A request without a token or with an invalid token returns `401 Unauthorized`. Do not include tokens in screenshots or commit them to Git.

## Integration Tests, Playwright E2E Tests and Coverage

Tests use a **separate** PostgreSQL database named `fastapi_test_db`. Existing fixtures may drop/recreate tables; **never point tests at a development or production database containing important data**.

### 1. Start PostgreSQL

```bash
docker compose stop web
docker compose up -d db
```

If needed, create the test database once:

```bash
docker compose exec db psql -U postgres -d postgres -c "CREATE DATABASE fastapi_test_db;"
```

Skip this command if the database already exists.

### 2. Configure the test database

For local WSL testing:

```bash
export TEST_DATABASE_URL="postgresql://postgres:postgres@localhost:5433/fastapi_test_db"
export DATABASE_URL="$TEST_DATABASE_URL"
```

Set both variables in every terminal used to run the test server or pytest. Activate the project's virtual environment in each terminal, and ensure `.env` contains a valid `SECRET_KEY`.

### 3. Start the FastAPI test server

In Terminal 1, from the project root:

```bash
source .venv/bin/activate
export TEST_DATABASE_URL="postgresql://postgres:postgres@localhost:5433/fastapi_test_db"
export DATABASE_URL="$TEST_DATABASE_URL"
python -m app.database_init
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Leave the server running. In Terminal 2, activate the virtual environment and export the same database variables from Step 2. Verify the server with `curl -i http://localhost:8000/health`. Both the server and pytest must use the isolated test database.

### 4. Run focused API integration tests

```bash
python -m pytest tests/integration/test_user_api.py -v --no-cov
python -m pytest tests/integration/test_calculation_api.py -v --no-cov
```

The user API tests cover registration, authentication, invalid credentials, duplicate registration, password hashing, JWT issuance, and database persistence. The calculation API tests cover all five BREAD operations, arithmetic correctness, missing IDs, invalid requests, and persistence.

### 5. Run Playwright end-to-end tests

The authentication tests are located in `tests/e2e/test_auth_e2e.py`. They use Python Playwright and pytest, with a running FastAPI test server and PostgreSQL test database.

| Test | Scenario | Expected result |
|---|---|---|
| `test_register_valid_user` | Register valid user through the form | HTTP 201 and registration success message |
| `test_login_valid_user` | Log in with valid credentials | HTTP 200, JWT stored and protected request succeeds |
| `test_register_short_password` | Submit a short password | Client-side validation error |
| `test_login_wrong_password` | Submit incorrect credentials | HTTP 401, invalid credentials message and no stored token |

Each login test creates its own user; unique registration data prevents duplicate-account conflicts. The existing calculator browser tests are retained in `tests/e2e/test_e2e.py`.

```bash
# Authentication browser tests only
python -m pytest tests/e2e/test_auth_e2e.py -v --no-cov

# All browser tests, including the calculator
python -m pytest tests/e2e/ -v --no-cov
```

The `--no-cov` flag is used for focused browser runs because the test server runs in a separate process.

### 6. Run the full suite with coverage enforcement

Keep the test server from Step 3 running and run the following in Terminal 2:

```bash
python -m pytest --run-slow -v \
  --cov=app \
  --cov-report=term-missing \
  --cov-report=html \
  --cov-fail-under=100
```

The HTML report is written to `htmlcov/index.html`.

**Latest supplied local result (November 28, 2026):** 145 passed, 2 failed, 1 warning; all four new authentication E2E tests passed. Statement coverage for `app` was 100.00% (340 statements, 0 missed). The two failures involved the updated calculator heading and the missing `WWW-Authenticate` response header. A fresh full-suite run is required to verify the fixes. The target is all 147 tests passing and 100% statement coverage for `app`.

The coverage command measures Python code in `app`, not JavaScript or every line of `main.py`.

After testing, stop the local Uvicorn process with `Ctrl+C`. To return to the normal Compose application, unset the test database variables in your shell and start the web service:

```bash
unset DATABASE_URL TEST_DATABASE_URL
docker compose up -d web
```

## CI/CD with GitHub Actions

The Assignment 13 workflow at `.github/workflows/test.yml` should be configured to run on pushes to `main`, `assignment13`, and `feature/**` branches and on pull requests targeting `main` or `assignment13`.

1. **Test job:** start PostgreSQL 16, install Python dependencies and Playwright, start FastAPI, run pytest including slow tests and authentication Playwright tests, and enforce 100% coverage for `app`.
2. **Security job:** build the Docker image and scan it with Trivy for configured HIGH/CRITICAL findings.
3. **Deploy job:** after successful preceding jobs, publish Docker images for allowed branch pushes. Pull requests and feature branches do not publish images.

Configure GitHub repository **Settings → Secrets and variables → Actions**:

| Type | Name | Description |
|---|---|---|
| Variable | `DOCKERHUB_USERNAME` | Docker Hub username |
| Secret | `DOCKERHUB_TOKEN` | Docker Hub access token with permission to push |

Image tagging strategy:

- Push to `assignment13`: `YOUR_DOCKERHUB_USERNAME/assignment13:assignment13` and a commit-SHA tag.
- Push to `main`: `YOUR_DOCKERHUB_USERNAME/assignment13:latest` and a commit-SHA tag.

The deploy job runs only when prior tests and the security scan succeed. Review the actual GitHub Actions run to confirm deployment status; local test success alone does not prove the remote workflow passed.

## Docker Hub

**Docker Hub repository:** [aby3989/assignment13](https://hub.docker.com/r/aby3989/assignment13)


After a successful `assignment13` deployment, pull the branch-tagged image:

```bash
docker pull aby3989/assignment13:assignment13
```

After the final merge to `main` and successful deployment:

```bash
docker pull aby3989/assignment13:latest
```
