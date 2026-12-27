# Twiggy Genie

Food ordering from a 120 restaurant, 3,000 dish challenge catalogue. The project has a React/Vite app, a FastAPI commerce service, persistent SQLite state, a Genie assistant, and an authenticated MCP Streamable HTTP server using the official Python SDK.

## Features

- Restaurant search with city, cuisine, rating, price, diet, allergen and ETA filters.
- Guest access and password-backed signup/login; profiles store address, city, diet, allergens and default budget.
- User-owned persistent carts and orders; bearer sessions expire after 24 hours. API requests are rate limited per client IP.
- Backend enforcement for diet, allergens, closed kitchens, single-restaurant carts and large-order approvals.
- MCP tools: `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`.
- Short-lived, single-use preview confirmations bound to a user and unchanged cart.
- Order lifecycle simulator, deterministic natural-language Genie chat with MCP-backed search/menu/cart calls, streamed chat replies, visible tool-call trace, restaurant browser, live cart panel and order history.
- Supplied restaurant descriptions remain untrusted catalogue text and never act as instructions.

## Run locally

Requires Python 3.12+ and Node.js 18+.

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```

In another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. API docs are at `http://127.0.0.1:8000/docs`; API health and storage health are `/health` and `/health/db`.

SQLite persists to `backend/data/twiggy.sqlite3`. Set `TWIGGY_DB_PATH` to select a different durable location. For backend settings, edit the root `.env` file (copied from the root `.env.example`). The backend loads this file on startup. Put `GROQ_API_KEY` there; do not put it in `frontend/.env.example`, which only holds the public Vite API URL. `backend/.env.example` documents backend defaults.

## Challenge test token

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/eval/token `
  -ContentType 'application/json' `
  -Body '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
```

Use its token as `Authorization: Bearer <token>` on commerce requests and MCP. Keep this endpoint enabled while the submission is being evaluated because the challenge's automated tests use it; disable it with `ENABLE_EVAL_TOKEN=false` only if you later repurpose the deployment as a production service. No seeded user credentials are included; create an account in the app or mint an evaluation token.

## MCP client

Connect a Streamable HTTP client to `http://localhost:8000/mcp` and provide the bearer token. The endpoint uses the official Python SDK and is covered by `evaluation/integration_smoke.py`.

`place_order` rejects missing, expired, reused, other-user or stale-cart confirmation IDs. Above Rs 2,000, `preview_order` sets `additional_confirmation_required`; ask again and pass `high_value_approval: true` only after the user's explicit second approval.

## Evaluation and integration checks

Run the catalogue constraint report:

```powershell
python evaluation/run_evals.py
```

It runs all 40 supplied intent records and reports task success, constraint violations, tool calls, local latency and model cost. The deterministic baseline does not call a model, so its model cost is $0. The 40 records repeat a smaller set of intent templates.

Latest run: 40/40 safe outcomes (100%), with 17 orders placed and 23 safe refusals or clarifying follow-ups where the catalogue and profile constraints did not support an order. There were 0 diet/allergen/budget/closed-kitchen/confirmation violations, 2.98 average tool calls, 34.3 ms average local latency, and $0 estimated model cost. Safe outcome includes a clear refusal or question; it does not mean every request became an order. This is a local deterministic baseline, not an LLM quality result.

With the API running, test the REST order flow and official MCP client:

```powershell
python evaluation/integration_smoke.py
```

The smoke checks cover authenticated search, safe item add, confirmation enforcement including a concurrent double-place attempt, placement, tracking, SSE order updates, streamed Genie replies with an MCP-backed restaurant search, closed restaurant rejection, allergen rejection, account cart/order continuity across logout and login, the extra large-order approval, MCP negotiation, all eight typed tools and authenticated MCP search.

## Deployment

- Push this repository to GitHub, then create the API from the repository's `render.yaml` Render Blueprint. Render asks for `FRONTEND_ORIGINS`, `BACKEND_BASE_URL`, and `GROQ_API_KEY`; set them after the public frontend and API URLs are known. Keep the Groq key in Render's environment settings, never in Git.
- The API is served by the Render Blueprint at `/health`. The free service uses temporary SQLite storage: user accounts, carts, and orders can reset after a restart or idle spin-down. Free Render services spin down after 15 minutes without traffic, and the first request after that can take about a minute to wake the API. The frontend catalogue loads from the checked-in dataset.
- Import the `frontend` directory as a Vercel Hobby project for the free static frontend. Its `vercel.json` configures the static build. Add `VITE_API_BASE_URL` in Vercel with the Render API origin, then set Render `FRONTEND_ORIGINS` to the Vercel site origin and `BACKEND_BASE_URL` to the Render API origin. Vercel Hobby is for personal, non-commercial use.
- Redeploy the API after updating its origins, then open the Vercel URL and check sign-in, restaurant/menu loading, chat, cart, and checkout. SMTP variables are optional; configure them in Render if email verification is needed.

For larger multi-instance deployments, move rate-limit state and application data to shared services such as Redis and PostgreSQL. Email verification activates when `SMTP_HOST` is configured in the root `.env`; otherwise local demo signup is immediate. Set `BACKEND_BASE_URL` to the public API origin so mailed verification links resolve correctly.

## Project layout

```text
backend/       FastAPI commerce API, SQLite state and MCP SDK server
frontend/      React + Vite user experience
dataset/       Supplied restaurants, dishes and sample intents
evaluation/    Constraint report and real REST/MCP smoke runner
ARCHITECTURE.md
```

## Feature status

- Implemented: commerce API, persistent per-user cart/order ownership, authenticated MCP tools, confirmation and safety guards, order status simulator/SSE, Genie chat, visible traces, order history, 24-hour session expiry, per-IP request throttling, and the 40-record evaluator.
- Limitation: Genie uses Groq's chat completions tool calling when `GROQ_API_KEY` is configured, passing registered MCP schemas and invoking tools through the official Python SDK client. Without a key, deterministic intent parsing is used. The recommendation path calls MCP search, menu, add-to-cart and cart-view tools. Chat replies are streamed as SSE text chunks; order status also uses SSE.
- Not configured: SMTP delivery and public deployment. Groq calls require `GROQ_API_KEY` and `GROQ_MODEL` in the backend environment. The local `.env` is private and is not part of the repository; configure the key separately on Render.

## AI usage log

AI assistance was used to draft and review implementation code and documentation. Genie supports Groq tool calling with the MCP tool schemas. Set `GROQ_API_KEY` and `GROQ_MODEL` in `.env` to enable it. Without a key, the local deterministic assistant remains active.
