# Scalable E-Commerce Backend

Production-style FastAPI backend for a resume/interview e-commerce project. It includes JWT auth, refresh tokens, role-based admin APIs, product/category management, cart totals calculated server-side, coupons, transactional orders, mock payments, inventory logs, reviews, Redis-ready caching/rate limiting, Alembic, Docker, Nginx, and CI.

## Run locally

```bash
cp .env.example .env
docker compose up --build
```

API docs: `http://localhost:8000/docs`

The first registered user becomes admin when `ALLOW_FIRST_USER_ADMIN=true`.

## Local dev without Docker

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
set DATABASE_URL=sqlite:///./ecommerce.db
set AUTO_CREATE_TABLES=true
uvicorn app.main:app --reload
```

## Tests

```bash
pytest -q
```

## Migrations

```bash
alembic revision --autogenerate -m "initial schema"
alembic upgrade head
```
