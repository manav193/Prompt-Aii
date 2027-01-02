# PromptAI Frontend

React + Tailwind CSS + CRACO frontend for **PromptAI (`Prompt-Aii`)**.

For full-stack setup (including the FastAPI backend, MongoDB, and NIMO-CORE integration), see the root [README.md](../README.md).

## Environment Setup

```bash
cp .env.example .env
```

Environment variables:

- `REACT_APP_BACKEND_URL` — PromptAI FastAPI backend URL (defaults to `http://localhost:8000`)
- `REACT_APP_NIMO_CORE_URL` — NIMO-CORE gateway URL used by Reverse Prompt Engineering and NIMO Chat (defaults to `http://localhost:8787` in `.env.example`)

## Scripts

Install dependencies:

```bash
npm install --legacy-peer-deps
```

Run the development server (`http://localhost:3000`):

```bash
npm start
```

Run Jest unit tests:

```bash
CI=true npm test -- --watchAll=false
```

Create a production build (outputs to `build/`):

```bash
CI=true npm run build
```
