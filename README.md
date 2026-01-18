# FastAPI Authentication & Authorization

A small FastAPI application demonstrating JWT-based authentication with access and refresh tokens, PostgreSQL-backed storage for refresh tokens, and role-based authorization for protected routes.

- Access tokens: JSON Web Tokens (HS256) signed with SECRET_KEY, 3-minute expiry.
- Refresh tokens: random URL-safe tokens (32 bytes), stored hashed in DB, expire after 7 days and can be revoked.
- Database: PostgreSQL accessed via SQLAlchemy. Tables are created automatically on app startup (Base.metadata.create_all).

## Table of Contents
- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Environment configuration (.env)](#environment-configuration-env)
- [Running the app](#running-the-app)
- [API Reference](#api-reference)
  - [Authentication](#authentication)
  - [Projects (protected)](#projects-protected)
- [Database models](#database-models)
- [Authentication & Security notes](#authentication--security-notes)
- [Common troubleshooting](#common-troubleshooting)
- [Contributing](#contributing)
- [License](#license)

## Features
- User registration and login
- JWT access tokens and refresh tokens
- Refresh token revocation
- Role-based authorization (admin vs user) on protected endpoints
- SQLAlchemy models with UUID primary keys
- Simple example Projects controller demonstrating protected endpoints

## Requirements
- Python 3.9+
- PostgreSQL database
- Recommended packages (used by project):
  - fastapi
  - uvicorn
  - sqlalchemy
  - psycopg2-binary
  - python-dotenv
  - pyjwt

You can install these via pip (example provide a requirements file below).

Example `requirements.txt`:
```
fastapi
uvicorn[standard]
SQLAlchemy
psycopg2-binary
python-dotenv
PyJWT
```

Install:
```bash
python -m pip install -r requirements.txt
```

## Installation
1. Clone the repository:
```bash
git clone https://github.com/jayanthct/fastAPI_Authentication_Authorization.git
cd fastAPI_Authentication_Authorization
```

2. Create a `.env` file in the project root (see next section).

3. Install dependencies:
```bash
python -m pip install -r requirements.txt
```

## Environment configuration (.env)
This project uses python-dotenv to load environment variables. Create a `.env` file with at least these variables:

```
# PostgreSQL connection
user=your_db_user
password=your_db_password
host=localhost
port=5432
dbname=your_db_name

# JWT secret
secret_key=your_super_secret_key
```

Notes:
- The code loads `SECRET_KEY` from `os.getenv("secret_key")`. Keep this secret safe (do not commit to source control).
- If the database specified does not exist, create it (via psql or your DB admin tool) before running the app.

## Running the app

Start the app using uvicorn (development):
```bash
uvicorn main:app --reload
```

On startup:
- The app will attempt to connect to the Postgres database.
- `Base.metadata.create_all(bind=engine)` is called in `main.py`, so the tables (`users`, `refresh_tokens`) will be created if they do not exist.

Visit the interactive API docs:
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## API Reference

Base URL: `http://127.0.0.1:8000`

### Authentication

All auth routes are under `/auth`.

1) Register
- Endpoint: POST /auth/register
- Description: Create a new user.
- Request JSON:
```json
{
  "username": "alice",
  "password": "s3cr3t"
}
```
- Response (201 Created):
```json
{
  "message": "User registered successfully"
}
```
- Errors:
  - 409 Conflict: Username already exists

Curl:
```bash
curl -X POST "http://127.0.0.1:8000/auth/register" \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"s3cr3t"}'
```

2) Login
- Endpoint: POST /auth/login
- Description: Authenticate user and receive access token + refresh token. Existing refresh tokens for the user are removed on login.
- Request JSON:
```json
{
  "username": "alice",
  "password": "s3cr3t"
}
```
- Response (200 OK):
```json
{
  "message": "Login successful",
  "data": {
    "access_token": "<JWT access token>",
    "refresh_token": "<raw refresh token>",
    "token_type": "bearer"
  }
}
```
- Errors:
  - 401 Unauthorized: Invalid username or password

Curl:
```bash
curl -X POST "http://127.0.0.1:8000/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"s3cr3t"}'
```

3) Refresh access token
- Endpoint: POST /auth/refresh
- Description: Exchange a valid (non-revoked, non-expired) refresh token for a new access token.
- Request JSON:
```json
"your-refresh-token-string"
```
Note: the endpoint expects a raw string body parameter named `refresh_token`. Example using JSON:
```json
{
  "refresh_token": "<your-refresh-token>"
}
```
- Response (200 OK):
```json
{
  "access_token": "<new JWT access token>",
  "token_type": "bearer"
}
```
- Errors:
  - 401 Unauthorized: Invalid or expired refresh token

Curl:
```bash
curl -X POST "http://127.0.0.1:8000/auth/refresh" \
  -H "Content-Type: application/json" \
  -d '{"refresh_token":"<your-refresh-token>"}'
```

4) Logout (revoke refresh token)
- Endpoint: POST /auth/logout
- Description: Revoke the provided refresh token so it can no longer be used.
- Request JSON:
```json
{
  "refresh_token": "<your-refresh-token>"
}
```
- Response (200 OK):
```json
{
  "message": "Logout successful"
}
```
- Errors:
  - 400 Bad Request: Invalid refresh token

Curl:
```bash
curl -X POST "http://127.0.0.1:8000/auth/logout" \
  -H "Content-Type: application/json" \
  -d '{"refresh_token":"<your-refresh-token>"}'
```

### Projects (protected)
All project routes are protected via the HTTP Bearer dependency using the access token (JWT). Include the access token in the Authorization header: `Authorization: Bearer <access_token>`

Example header:
```
-H "Authorization: Bearer <access_token>"
```

Project endpoints are under `/projects`.

1) Get all projects
- GET /projects/
- Response:
```json
[
  {
    "id": 1,
    "name": "Project Alpha",
    "description": "First project",
    "owner_id": 1
  },
  ...
]
```

Curl:
```bash
curl -X GET "http://127.0.0.1:8000/projects/" \
  -H "Authorization: Bearer <access_token>"
```

2) Get project by id
- GET /projects/{project_id}
- Response:
```json
{ "id": 1, "name": "...", "description": "...", "owner_id": 1 }
```
- 404 or {"error":"Project not found"} if missing

3) Create a project
- POST /projects/
- Request JSON:
```json
{
  "id": 3,
  "name": "Project Gamma",
  "description": "Third project",
  "owner_id": 2
}
```
- Response: Created project JSON

4) Update a project
- PUT /projects/{project_id}
- Request JSON: same shape as project
- Response: Updated project or {"error":"Project not found"}

5) Delete a project (admin-only)
- DELETE /projects/{project_id}
- Note: Deleting a project requires admin access. The router enforces admin check by reading the `sub` claim from the access token, looking up the user and checking `user.role`.
- Response: {"message":"Project deleted"} or {"error":"Project not found"} or 403 Forbidden if not admin.

Curl example for a protected route:
```bash
curl -X DELETE "http://127.0.0.1:8000/projects/2" \
  -H "Authorization: Bearer <access_token>"
```

## Database models

- users table (UserDBModel)
  - id: UUID primary key (default uuid.uuid4)
  - username: string (unique)
  - hashed_password: string (SHA-256 output in current code)
  - role: Enum (admin | user) — default is user
  - is_active: boolean
  - created_at: datetime

- refresh_tokens table (RefreshToken)
  - id: UUID primary key
  - user_id: UUID foreign key to users.id
  - token_hash: string (SHA-256 of the raw refresh token)
  - expires_at: datetime
  - revoked: boolean

On app startup, SQLAlchemy's Base.metadata.create_all(...) is invoked in main.py so tables will be created automatically if the DB is reachable and the schema does not exist.

## Creating an admin user
The `register` endpoint creates users with the default role. To make a user admin, update the DB directly (psql or any DB client). Example SQL:
```sql
UPDATE users SET role = 'admin' WHERE username = 'alice';
```
Note: role is stored as an Enum. Make sure the value matches the enum in the DB.

## Authentication & Security notes
- Access token lifetime is short (3 minutes) to encourage use of refresh tokens.
- Refresh tokens are stored hashed in DB and expire after 7 days (see router.py where expires_at = now + 7 days).
- Password hashing currently uses SHA-256 (Auth/security.py -> hash_item). For production, prefer a slow password hashing algorithm (bcrypt, argon2) and a proper password hash library.
- Keep `secret_key` safe and never commit it. Use a secrets manager in production.
- Always use HTTPS in production to protect tokens in transit.
- Refresh tokens are single-use in this implementation because login deletes existing tokens and issued refresh tokens are stored; however, rotating refresh tokens is not implemented here. Consider implementing refresh token rotation for added security.

## Common troubleshooting
- Database connection error on startup:
  - Ensure Postgres is running and accessible at the host:port you provided.
  - Ensure the database named in `dbname` exists.
  - Confirm credentials in `.env` are correct.

- Token-related errors:
  - 401 Token has expired: access tokens expire after 3 minutes; use the refresh endpoint to get a new access token.
  - 401 Invalid or expired refresh token: ensure you pass the exact refresh token string returned at login. If you logged in again, previous refresh tokens may have been deleted.

- Role checks:
  - If a user can't perform admin actions, verify their `role` value in the DB.

## Recommended improvements (for production)
- Replace SHA-256 password hashing with bcrypt/argon2 (passlib).
- Use HTTPS and secure cookie storage or Authorization header with TLS.
- Store secrets (secret_key, DB credentials) in a secrets manager.
- Implement refresh token rotation to reduce replay risks.
- Add tests and CI.
- Add database migrations (Alembic) instead of create_all for schema evolution.

## Contributing
Contributions are welcome. Please open an issue or pull request. Add tests and follow standard Python packaging and linting practices.

## License
This repository does not include a license file. Add a LICENSE if you want to make the code open source.
