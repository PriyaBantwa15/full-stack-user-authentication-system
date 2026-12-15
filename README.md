# Full-Stack User Authentication System

A production-structured user authentication system built with **Next.js (App Router, TypeScript, Zustand)**, **FastAPI (Python, Clean Architecture)**, and **PostgreSQL (SQLAlchemy + Alembic + SQL schema)**.

---

## Implemented Features

### Core Authentication
- **User Registration (`POST /api/v1/auth/register`)**: Validates name, normalized email, and strong password; checks uniqueness (`409 Conflict` on duplicate); hashes passwords with **Argon2id** (`argon2-cffi`).
- **User Login (`POST /api/v1/auth/login`)**: Issues a short-lived **JWT access token (15 min)** and a long-lived **database-backed refresh token (7 days)**, delivered both in `httpOnly` cookies and JSON response.
- **Token Refresh & Rotation (`POST /api/v1/auth/refresh`)**: Validates hashed refresh tokens against PostgreSQL, rotates the refresh token on every refresh, and detects token reuse (revoking all sessions for that user if a previously rotated token is replayed).
- **Logout (`POST /api/v1/auth/logout`)**: Marks the refresh token as revoked in PostgreSQL and clears `httpOnly` cookies. Subsequent refresh attempts fail with `401 Unauthorized`.
- **Protected Frontend Routes**:
  - `/dashboard` — User dashboard showing session status, email verification banner, and verified-workspace test.
  - `/profile` — User profile page displaying name, email, role, verification status, and account creation date.
  - `/admin/users` — Role-protected user directory for administrators.

### Bonus Security Features
- **Password Reset Flow**: `/forgot-password` and `/reset-password` backed by single-use, time-limited hashed tokens (`auth_action_tokens`). Password reset revokes all active refresh tokens. Outbound emails are mocked and logged to backend stdout.
- **Email Verification**: Registration sends a mocked verification link (`/verify-email?token=...`). Unverified accounts have limited access (`GET /api/v1/users/verified-workspace` returns `403 EMAIL_NOT_VERIFIED`).
- **Role-Based Access Control (RBAC)**: `user` and `admin` roles. `GET /api/v1/users` and `/admin/users` are restricted to `admin` users (`403 Forbidden` for regular users).
- **Brute-Force Rate Limiting**: Sliding-window rate limiter on `POST /api/v1/auth/login` tracking failed attempts per client IP and normalized email (`429 Too Many Requests` with `Retry-After` header).

---

## Project Architecture

```text
.
├── docker-compose.yml              # PostgreSQL + FastAPI + Next.js
├── .env.example                    # Root environment reference
├── backend/
│   ├── alembic/                    # Alembic migration configuration & versions
│   ├── migrations/
│   │   └── 001_initial_schema.sql  # Standalone PostgreSQL schema + updated_at triggers
│   ├── scripts/
│   │   └── create_admin.py         # CLI helper to create/promote an admin user
│   ├── app/
│   │   ├── main.py                 # FastAPI factory, CORS, global exception handlers
│   │   ├── core/                   # Settings, DB session, Argon2/JWT security, rate limiter, errors
│   │   ├── models/                 # SQLAlchemy ORM models with created_at/updated_at mixin
│   │   ├── schemas/                # Pydantic v2 request/response DTOs
│   │   ├── repositories/           # Data-access layer (User, RefreshToken, AuthActionToken)
│   │   ├── services/               # Business logic (AuthService, UserService, EmailService)
│   │   └── api/                    # HTTP dependencies, cookie helpers, v1 routers
│   └── tests/                      # Pytest integration & security tests
└── frontend/
    └── src/
        ├── middleware.ts           # Edge route protection (/dashboard, /profile, /admin/*)
        ├── store/auth-store.ts     # Zustand global auth state (no tokens stored in JS/localStorage)
        ├── lib/api-client.ts       # Credentials fetch client with transparent 401 refresh & retry
        ├── lib/validators.ts       # Zod form schemas
        ├── services/auth-service.ts
        ├── components/             # Navbar, AuthInitializer, AuthGuard
        └── app/                    # Next.js App Router pages
```

---

## Quick Start (Under 10 Minutes)

### Option 1: Docker Compose (Recommended)

1. Copy the environment template:
   ```bash
   cp .env.example .env
   ```
2. Start PostgreSQL, FastAPI, and Next.js:
   ```bash
   docker compose up --build
   ```
3. Open the application:
   - Frontend: http://localhost:3000
   - Backend Swagger / OpenAPI Docs: http://localhost:8000/docs

---

### Option 2: Run Locally Without Docker

#### Prerequisites
- Python 3.11+
- Node.js 20+ and npm
- PostgreSQL 15+

#### 1. Database Setup
Create a PostgreSQL database named `auth_db`:
```sql
CREATE DATABASE auth_db;
```
You can apply the schema using **either** Alembic (recommended) or the raw SQL file:
- Raw SQL: `psql -U postgres -d auth_db -f backend/migrations/001_initial_schema.sql`
- Or via Alembic in step 2 below.

#### 2. Backend Setup (FastAPI)
```bash
cd backend
cp .env.example .env
# Update DATABASE_URL and JWT_SECRET_KEY in backend/.env if needed

python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

**(Optional) Create an Admin Account for RBAC testing:**
```bash
python -m scripts.create_admin --email admin@example.com --name "Admin User" --password "AdminPassword123"
```

#### 3. Frontend Setup (Next.js)
```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```
Visit http://localhost:3000.

---

## Environment Variables

See `.env.example`, `backend/.env.example`, and `frontend/.env.example` for defaults.

| Variable | Description | Default |
|---|---|---|
| `DATABASE_URL` | SQLAlchemy PostgreSQL connection string | `postgresql://postgres:postgres@localhost:5432/auth_db` |
| `JWT_SECRET_KEY` | Signing secret for HS256 JWT access tokens (use 32+ random chars in prod) | Dev placeholder |
| `JWT_ALGORITHM` | JWT signing algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Short-lived access token TTL | `15` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Long-lived refresh token TTL | `7` |
| `COOKIE_SECURE` | Set `true` in HTTPS production environments | `false` |
| `COOKIE_SAMESITE` | Cookie SameSite attribute (`lax`, `strict`, `none`) | `lax` |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins | `http://localhost:3000` |
| `FRONTEND_URL` | Base frontend URL used in verification/reset links | `http://localhost:3000` |
| `LOGIN_RATE_LIMIT_MAX_ATTEMPTS` | Failed logins allowed per window before `429` | `5` |
| `LOGIN_RATE_LIMIT_WINDOW_SECONDS` | Sliding window duration in seconds | `300` |
| `INTERNAL_API_URL` | Backend base URL used by Next.js `/api/v1/*` rewrites | `http://localhost:8000` |

---

## Testing & Linting

### Backend
```bash
cd backend
pytest -v
ruff check .
```

### Frontend
```bash
cd frontend
npm run typecheck
npm run lint
npm run build
```