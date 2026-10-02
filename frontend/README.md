# FarmLink Frontend Redesign

Premium React/Vite frontend redesign for the existing FarmLink FastAPI backend.

## Use in the existing project

1. Back up your current `frontend` directory.
2. Copy the contents of this folder into `frontend`.
3. Run `npm install` inside `frontend`.
4. Run `npm run build`.
5. Run `npm run dev`.

The frontend expects the existing FastAPI server at `http://localhost:8000` by default. Set `VITE_API_URL` when needed.

The redesign preserves the existing backend endpoints and uses real API responses. It does not invent forecast or financial history.
