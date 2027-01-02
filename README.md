# PromptAI (`Prompt-Aii`)

PromptAI is a full-stack prompt engineering platform for generating, optimizing, converting, reverse-engineering, and organizing AI prompts across reasoning, coding, and image models (ChatGPT, Claude, Gemini, Cursor, Lovable, Midjourney, Stable Diffusion, Flux, and Adobe Firefly).

## Features

- **AI Prompt Generator (`/generate`)**: Turns plain-English ideas into model-specific prompts with selectable `deep` and `high-level` governed prompt strategies via NIMO-CORE, plus credit accounting, history, library saving, and sanitized feedback signals.
- **Multi-Model Prompt Converter (`/convert`)**: Converts a prompt from one source model into up to 4 target model variants in a single workflow.
- **Reverse Prompt Engineering (`/reverse-prompt`)**: Uploads an image and reconstructs a model-targeted prompt via NIMO-CORE.
- **Promptlets Marketplace & Collections (`/marketplace`, `/collections`, `/promptlets/:slug`)**: Curated prompt library with category/plan/model/difficulty/credit filters, sorting, favorites, ratings/reviews, and creator follows.
- **Authentication, Credits & Admin (`/signin`, `/signup`, `/dashboard`, `/billing`, `/settings`, `/admin`)**: Cookie-based JWT auth with refresh tokens, password reset, email verification, 100-credit free refill cycle vs. Pro tier, and an admin control panel.
- **NIMO-CORE Test Console (`/nimo-chat`)**: Public integration console for verifying connectivity to NIMO-CORE.

## Repository Structure

```text
backend/
  server.py                  # FastAPI API server (auth, promptlets, collections, optimizer, converter, admin)
  promptlets_data.py         # Seeded promptlet catalog
  collections_data.py        # Seeded curated collections & category defaults
  services/
    model_strategy.py        # Deterministic model-family & depth prompt strategy profiles
    prompt_composer.py       # Bounded optimizer instruction & context composer
    nimo_client.py           # Async HTTP client for NIMO-CORE gateway
    feedback.py              # Private feedback persistence + sanitized learning signal emitter
  tests/                     # Pytest unit, route, and live E2E tests
  .env.example               # Backend environment variable template
frontend/
  src/
    App.js                   # React Router routes & auth guards
    contexts/AuthContext.jsx # Session state & auth actions
    lib/api.js               # Axios client & error formatting helpers
    components/              # Navbar, DashboardLayout, PromptletCard, PromptFeedback, landing sections
    pages/                   # Dashboard, Generate, Convert, ReversePrompt, Marketplace, Admin, Auth pages
  .env.example               # Frontend environment variable template
docs/                        # NIMO-CORE integration architecture notes
```

## Prerequisites

- **Python** 3.11+ (tested with Python 3.12)
- **Node.js** 18+ (tested with Node 22) and `npm`
- **MongoDB** 6+ (required to run the full backend server)
- **NIMO-CORE** gateway (optional for browsing/auth; required for live `/api/generate/optimize`, `/api/convert`, `/reverse-prompt`, and `/nimo-chat` LLM calls)

## Setup

### 1. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your MONGO_URL, DB_NAME, JWT_SECRET, and optional NIMO_CORE_URL / NIMO_INTEGRATION_KEY
```

### 2. Frontend

```bash
cd frontend
npm install --legacy-peer-deps
cp .env.example .env
# Edit .env if your backend or NIMO-CORE URLs differ from localhost defaults
```

## Running Locally

Start the FastAPI backend (from `backend/`):

```bash
source .venv/bin/activate
uvicorn server:app --reload --port 8000
```

Start the React frontend (from `frontend/`):

```bash
npm start
```

- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000/api/health`

## Testing & Building

### Backend tests

From `backend/` (with the virtual environment active):

```bash
pytest -v
```

- Unit and FastAPI route tests (`test_model_strategy.py`, `test_prompt_composer.py`, `test_nimo_client_strategy.py`, `test_server_routes.py`) run offline with no external database or LLM dependency.
- Live E2E tests (`backend_test.py`) automatically run when a live backend is reachable at `REACT_APP_BACKEND_URL` (default `http://localhost:8001`) and skip cleanly otherwise.

### Frontend tests & production build

From `frontend/` (uses CRACO):

```bash
CI=true npm test -- --watchAll=false
CI=true npm run build
```

## Security Notes

- Never commit `.env` files, API keys, JWT secrets, or tokens.
- Raw user prompts and feedback stay in the private MongoDB database; only sanitized outcome metadata is emitted to NIMO-CORE when `NIMO_INTEGRATION_KEY` is configured.

## Author

Created by [Manav Agarwal](https://github.com/manav193).
