# GitSprint Production Deployment & Operations Guide

This guide details the procedures for deploying and operating the **GitSprint** platform across cloud environments, container orchestration platforms (Docker Compose), and modern Serverless / PaaS providers (FastAPI Cloud, Neon, Upstash).

---

## 1. System Architecture & Component Roles

```
                      ┌────────────────────────────────────────┐
                      │              Web Client                │
                      │       React (Vite) + Tailwind UI       │
                      └──────────────────┬─────────────────────┘
                                         │
                         HTTPS & SSE     │  /api/v1/sse/subscribe
                                         ▼
                      ┌────────────────────────────────────────┐
                      │             Nginx / Caddy              │
                      │       Reverse Proxy & Static Host      │
                      └──────────────────┬─────────────────────┘
                                         │  Reverse Proxy /api
                                         ▼
                      ┌────────────────────────────────────────┐
                      │          FastAPI API Gateway           │
                      │      JWT Auth, REST, Slowapi Rate      │
                      └──────────────┬──────────────┬──────────┘
                                     │              │
                   SQLModel / Async  │              │  Pub/Sub & Cache-Aside
                                     ▼              ▼
     ┌─────────────────────────────────┐          ┌─────────────────────────────────┐
     │      PostgreSQL 16 Engine       │          │       Redis 7 In-Memory DB      │
     │   (Users, Issues, Sprints, DB)  │          │   (Broker, SSE Pub/Sub, Cache)  │
     └─────────────────────────────────┘          └──────────────┬──────────────────┘
                                                                 │
                                                  Celery Queues  │
                                                                 ▼
                                                  ┌─────────────────────────────────┐
                                                  │       Celery Workers & Beat     │
                                                  │  (Webhooks, Outbox, Burndown)   │
                                                  └─────────────────────────────────┘
```

---

## 2. Environment Secrets & Configuration Reference

Create a production `.env` file in the root directory:

```bash
# General
ENVIRONMENT=production
PROJECT_NAME="GitSprint"
DOMAIN="gitsprint.yourdomain.com"

# Security & Symmetric Encryption
# Generate SECRET_KEY: openssl rand -hex 32
SECRET_KEY="<generate-64-character-hex-string>"
ACCESS_TOKEN_EXPIRE_MINUTES=10080

# Generate FERNET_KEY: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
FERNET_KEY="<generate-urlsafe-base64-key>"

# Primary Database (PostgreSQL 16)
POSTGRES_SERVER="db.your-neon-or-rds-host.com"
POSTGRES_PORT=5432
POSTGRES_DB="gitsprint"
POSTGRES_USER="gitsprint_admin"
POSTGRES_PASSWORD="<strong-database-password>"

# High-Speed Cache, Rate Limiting & Message Broker (Redis 7)
REDIS_URL="rediss://default:<password>@your-upstash-instance.upstash.io:6379"

# GitHub Integration & Webhooks
GITHUB_CLIENT_ID="<github-oauth-app-client-id>"
GITHUB_CLIENT_SECRET="<github-oauth-app-client-secret>"
GITHUB_WEBHOOK_SECRET="<secure-random-webhook-secret>"

# Initial Admin / Superuser
FIRST_SUPERUSER="admin@yourdomain.com"
FIRST_SUPERUSER_PASSWORD="<ultra-secure-initial-password>"
```

---

## 3. Deployment Methods

### Option A: Turnkey Docker Compose (Single Host / VPS)

Ideal for DigitalOcean Droplets, AWS EC2, Hetzner, or bare-metal Ubuntu 22.04+ servers.

1. **Clone the Repository**:
   ```bash
   git clone https://github.com/best2135/GitSprint.git /opt/gitsprint
   cd /opt/gitsprint
   ```

2. **Configure Environment Variables**:
   ```bash
   cp .env.example .env
   nano .env
   ```

3. **Build & Start All 6 Services**:
   ```bash
   docker compose up -d --build
   ```

4. **Run Database Migrations**:
   ```bash
   docker compose exec backend uv run alembic upgrade head
   ```

5. **Verify Running Containers**:
   ```bash
   docker compose ps
   ```
   Expected output:
   - `gitsprint-postgres` (healthy)
   - `gitsprint-redis` (healthy)
   - `gitsprint-backend` (port 8000)
   - `gitsprint-celery-worker` (active)
   - `gitsprint-celery-beat` (active)
   - `gitsprint-frontend` (port 3000 -> 80)

---

### Option B: Cloud PaaS & Managed Services

#### 1. Managed Databases
- **PostgreSQL**: Provision a serverless cluster on [Neon.tech](https://neon.tech) or [Supabase](https://supabase.com). Copy the connection pool string into `POSTGRES_SERVER`, `POSTGRES_USER`, etc.
- **Redis**: Provision an in-memory cluster on [Upstash](https://upstash.com) with TLS enabled. Copy the `rediss://...` connection URI into `REDIS_URL`.

#### 2. Backend & Worker Deployment (FastAPI Cloud / Railway / Render)
Deploy the backend using the multi-stage Dockerfile located at `backend/Dockerfile`:
- **Web API Service**:
  - Command: `uvicorn app.main:app --host 0.0.0.0 --port 8000`
  - Healthcheck: `GET /api/v1/utils/health-check`
- **Celery Worker Service**:
  - Command: `celery -A app.tasks.celery_app worker --loglevel=info -Q webhooks,outbox,analytics,celery`
- **Celery Beat Service**:
  - Command: `celery -A app.tasks.celery_app beat --loglevel=info`

#### 3. Frontend Deployment (Cloudflare Pages / Vercel)
Deploy `frontend/` with root directory set to `frontend`:
- Build Command: `npm run build`
- Output Directory: `dist`
- Environment Variables: `VITE_API_URL=https://api.yourdomain.com/api/v1`

---

## 4. GitHub Webhook Setup

To enable automated two-way synchronization:

1. Navigate to your GitHub repository -> **Settings** -> **Webhooks** -> **Add webhook**.
2. **Payload URL**: `https://api.yourdomain.com/api/v1/webhooks/github`
3. **Content type**: `application/json`
4. **Secret**: Enter the exact value of `GITHUB_WEBHOOK_SECRET`.
5. **Events**:
   - `Pull requests` (triggers automated column moves on PR opened, reviewed, and merged)
   - `Issues` (synchronizes comments and labels)
   - `Pushes` (detects commit messages referencing issue IDs)
6. Check **Active** and click **Add webhook**.

---

## 5. Maintenance & Operations

### Database Migrations
Always test migrations against staging before executing on production:
```bash
# Generate new migration when models change
uv run alembic revision --autogenerate -m "add index to issues"

# Apply migrations
uv run alembic upgrade head
```

### Cache Busting & Inspection
```bash
# Connect to Redis CLI
docker compose exec redis redis-cli

# Check active SSE event channels
PUBSUB CHANNELS "gitsprint:events:*"

# Clear all board caches
EVAL "return redis.call('del', unpack(redis.call('keys', 'gitsprint:cache:*')))" 0
```
