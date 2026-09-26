# Farm-to-Buyer Marketplace API — Phase 1

Connects buyers directly with farmers, cutting out unnecessary intermediaries.
This repo is the **backend foundation**: authentication, farmer/buyer
profiles, product inventory, and a fully working farmer-matching engine
with multi-farmer aggregation.

The full spec is a large multi-service platform (React frontend, Stripe
payments, route optimization, ML demand forecasting, Docker Compose for
everything, full test suite). That's more than fits in one build. This is
**phase 1 of 3** — a real, runnable backend core, built to be extended
rather than thrown away.

## What's implemented (phase 1)

- JWT authentication (register / login / me), bcrypt password hashing
- Role-based access control (farmer / buyer / admin)
- Farmer profile + product/inventory CRUD, ownership-scoped
- Buyer profile management
- **Farmer matching engine** (`app/services/farmer_matching.py`):
  distance filtering (haversine), scoring (quality 40% / distance 30% /
  quantity 20% / price 10%), and multi-farmer aggregation that never
  over-allocates a farmer's stock or the buyer's requested quantity
- Consistent `{"success": false, "error": {...}}` error format
- SQLAlchemy models for the full schema (users, farmers, buyers, products,
  orders, order_items, demand_forecasts) so later phases can build directly
  on them without a schema migration
- Alembic wired up and ready (`alembic revision --autogenerate`)
- Unit tests for the matching engine (`tests/test_matching.py`)
- Docker Compose for Postgres + the API

## What's *not* built yet (planned phases)

- **Phase 2**: `order_service.py` (order lifecycle, transactional inventory
  reservation to prevent overselling), `route_optimizer.py`
  (OpenRouteService integration + delivery pricing), Stripe payment
  integration, seed data, integration tests for the full demand → payment →
  delivery flow
- **Phase 3**: `demand_forecaster.py` (scikit-learn RandomForestRegressor),
  the React frontend, and the combined Docker Compose stack

The `/farmers/orders`, `/farmers/earnings`, `/farmers/forecasts`, and all
`/buyers/orders/*` endpoints exist in the routers as **documented stubs**
that return HTTP 501 with a clear message, rather than fake data — so the
API surface is already there for frontend work to start against.

## Setup

### 1. Environment variables

```bash
cp .env.example .env
```

Edit `.env` and set a real `JWT_SECRET_KEY`. Leave `STRIPE_SECRET_KEY` and
`OPENROUTESERVICE_API_KEY` blank for now — `GET /` reports whether they're
configured, and phase 2 will make the relevant endpoints degrade to a clear
"not configured" response instead of pretending to work.

### 2. Run with Docker (recommended)

```bash
docker compose up --build
```

This starts Postgres and the API. Once it's up, apply migrations:

```bash
docker compose exec backend alembic revision --autogenerate -m "initial schema"
docker compose exec backend alembic upgrade head
```

API docs (Swagger) will be at **http://localhost:8000/docs**.

### 3. Run locally without Docker

```bash
python -m venv .venv
source .venv/bin/activate       # .venv\Scripts\activate on Windows
pip install -r requirements-dev.txt
# point DATABASE_URL in .env at a local Postgres instance
alembic revision --autogenerate -m "initial schema"
alembic upgrade head
uvicorn app.main:app --reload
```

### 4. Run tests

```bash
pytest
```

`tests/test_matching.py` covers the matching engine directly — no database
needed, since the scoring/allocation logic is pure. Phase 2 will add
DB-backed tests for orders and payments (spec section 30).

## Trying it out

1. `POST /auth/register` as a farmer, then `POST /auth/login` to get a token.
2. `POST /farmers/profile` with real latitude/longitude (registration
   creates a placeholder profile at 0,0 — update it before matching will
   find you).
3. `POST /farmers/{farmer_id}/products` to add inventory (e.g. tomatoes).
4. Register/login as a buyer, `POST /buyers/demand` with a category and
   quantity — you'll get back a ranked, allocated list of matching farmers,
   following the same 50kg/30kg+20kg aggregation example from the spec.

## Project structure

```
app/
├── main.py            # FastAPI app + router registration
├── config.py          # Settings from environment variables
├── database.py         # SQLAlchemy engine/session
├── models.py           # All ORM models
├── schemas.py           # Pydantic request/response models
├── dependencies.py      # Auth + role-guard dependencies
├── routers/
│   ├── auth.py
│   ├── farmers.py
│   └── buyers.py
├── services/
│   └── farmer_matching.py
└── utils/
    ├── security.py       # JWT + bcrypt
    ├── validators.py
    └── logger.py
alembic/                  # Migrations (run autogenerate after model changes)
tests/
└── test_matching.py
```

## Security notes

- No secrets are hard-coded; everything comes from `.env` (see
  `.env.example`). `.env` is git-ignored.
- Passwords are bcrypt-hashed, never stored in plain text.
- All farmer/product mutations are scoped to the authenticated farmer's
  own resources.
- The backend recalculates match results server-side — nothing here trusts
  a total computed on the frontend (phase 2's order pricing continues this).

---

**Next step:** tell me which phase-2 piece to build first — order
management + transactional inventory reservation, route optimization, or
Stripe payments — or say "all of phase 2" and I'll build them in sequence.
