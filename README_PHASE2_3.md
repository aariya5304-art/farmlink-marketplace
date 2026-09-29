# Phase 2 + 3 additions

## Where files go
`backend_phase2_3/` files were uploaded flat; restore them to:
- app/services/: order_service.py, route_optimizer.py, payment.py, demand_forecaster.py
- app/routers/: orders.py, routes.py, forecasts.py, admin.py
- root: seed_data.py   - tests/: conftest.py, test_orders.py, test_payments.py, test_routing.py

## Not included (Phase 1 files I never received)
models.py / schemas.py / main.py / dependencies.py / farmers.py / buyers.py etc. Phase 2/3 code
depends on updated models/schemas and on main.py including the orders, routes, forecasts and admin routers.

## Frontend
    cd frontend && npm install && npm run dev      # http://localhost:5173
Set VITE_API_URL (see .env.example). The backend must allow CORS from the frontend origin.
Login has a role selector because the login response's role is unknown to the client.

## Status
Backend files: py_compile only; pytest not run (no network/deps here).
Frontend: NOT built or run (npm registry unreachable in this environment). Run `npm run build` first.
