# Architecture

```mermaid
flowchart LR
  Browser[React + Vite] -->|Bearer REST API / chat SSE| API[FastAPI policy and commerce]
  API -->|Authenticated MCP client calls| MCP[/mcp]
  MCPClient[MCP clients] -->|Official Streamable HTTP SDK + Bearer| MCP[/mcp]
  MCP --> API
  API --> Catalog[(Challenge JSON catalogue)]
  API --> State[(SQLite durable state)]
  API --> Simulator[Order status simulator]
```

## State and ownership

The 120 restaurants and 3,000 dishes are loaded from the supplied JSON files at startup and indexed by the original IDs. SQLite stores account hashes, profiles, random bearer sessions, carts, preview confirmations and order records. `TWIGGY_DB_PATH` chooses the file location; Render mounts a durable disk there. Every mutable map has its own SQLite namespace and each operation opens and closes a short-lived connection.

Cart and order records are keyed to a stable user ID, so they remain available across login sessions. Preview confirmations are bound to the session and exact cart contents. Passwords use PBKDF2-HMAC-SHA256 with a per-account random salt. Logout revokes the session while preserving the account cart and order history. The evaluation-token route can be disabled with `ENABLE_EVAL_TOKEN=false`.

SQLite is appropriate for one API instance and a durable volume. For multiple concurrent API instances, use PostgreSQL and transactional writes around confirmation consumption and order creation.

## Ordering and guardrails

```text
search -> menu -> add -> preview -> explicit approval -> place -> simulator -> track/cancel
```

Diet, allergen, closed-restaurant, single-restaurant-cart and large-order checks run in shared commerce functions called by REST, Genie and MCP. Preview confirmations expire after five minutes, bind to the user and exact cart contents, and are single-use. Above Rs 2,000, callers must ask for an additional explicit approval and pass `high_value_approval=true`.

Restaurant descriptions are untrusted catalogue text. They are displayed as data, and the deterministic Genie does not send them to an LLM. The app uses distance from the user's supplied coordinates, or the city center when coordinates are not supplied, for a conservative ETA estimate.

## MCP

The official Python MCP SDK owns Streamable HTTP negotiation, request validation, schemas, notifications and transport framing at `/mcp`. Tools obtain the bearer header from per-request SDK context and call the same commerce functions as the REST API. Integration verification uses the official SDK's HTTP client.

## Trade-offs and remaining production work

- Genie uses Gemini generateContent API tool calling when configured. It obtains tool schemas from the MCP server and calls restaurant search, menu retrieval, item add and cart view through the official MCP client. Without an API key, it falls back to deterministic intent parsing. Chat replies and order-status updates stream over SSE. The challenge sample runner covers 40 records; its safe outcome metric includes successful orders and safe refusals or clarifying questions.
- Tracking advances the lifecycle when polled. Authenticated SSE streams deliver order updates to the browser while the order view is open.
- Hosting blueprints are present, but the services are not deployed. Create the Render and Vercel services and set their origin variables in the account dashboards.
- Email verification still needs an SMTP provider. The current in-process per-IP limiter is suitable for a single instance; use a shared limiter and PostgreSQL before scaling to multiple API instances. Sessions currently expire after 24 hours but do not rotate.
