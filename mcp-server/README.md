# Twiggy MCP

The `/mcp` endpoint is served by the official MCP Python SDK over Streamable HTTP. It is mounted into the FastAPI app and uses a stateless JSON response transport. Tool calls authenticate through `Authorization: Bearer <token>` and the MCP request context.

Create a challenge token with `POST /api/eval/token` as shown in the main README. The eight tools share the commerce policy functions with REST and Genie. `place_order` requires an unexpired user/cart-bound confirmation ID; orders over Rs 2,000 require a second user approval.

Run `python evaluation/integration_smoke.py` with the API running to verify the real SDK HTTP client, tool discovery and authenticated search.
