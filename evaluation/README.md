# Evaluation runner

Run `python evaluation/run_evals.py` with the local API running. The runner uses the first 30 challenge intents, provisions a fresh eval profile for each, searches the real loaded catalogue, and checks returned candidates against diet, allergens and the stated budget. It does not add items or place orders. Timing and tool count are measurements of this limited search workflow; cost is zero because the deterministic implementation has no model calls. This is not an end-to-end order success score.
