# Design decisions

Each entry gives the decision, the alternatives, why I chose it, and when I would change it.

## Storage and search engine

### PostgreSQL + pgvector for everything
- **Alternatives:** Elasticsearch/OpenSearch; a dedicated vector DB (Qdrant, Pinecone) next to Postgres.
- **Why:** one datastore covers relational data, substring matching and vector search. Documents and their embeddings commit in the same transaction, so there's nothing to sync, and `docker compose up` starts just two containers.
- **Change when:** the data reaches tens of millions of documents, or needs advanced full-text features (stemming, BM25 tuning, facets). Then a search engine fed from Postgres makes sense.

### Exact vector scan, no ANN index
- **Alternatives:** an HNSW or IVFFlat index on `documents.embedding`.
- **Why:** at this size an exact scan is fast and returns exact results. An ANN index is approximate and needs tuning.
- **Change when:** there are ~100k+ documents. Add `CREATE INDEX … USING hnsw (embedding vector_cosine_ops)`.

### `create_all()` at startup instead of migrations
- **Alternatives:** Alembic.
- **Why:** there is one schema version and no existing data to migrate. Alembic would add files and concepts without adding behaviour.
- **Change when:** the schema changes after the first deploy.

## Client search

### Normalized substring match
- **How:** both sides are lowercased and stripped of everything except `a-z0-9`: `normalize()` in Python, `regexp_replace(lower(…))` in SQL. Each is matched with `LIKE %query%` against `first_name‖last_name`, `email` and `description`. So `NevisWealth`, `nevis wealth` and `neviswealth.com` all match `john.doe@neviswealth.com`, and `john doe` matches "John" + "Doe".
- **Alternatives:** `pg_trgm` fuzzy similarity; Postgres full-text search; embedding the client profile.
- **Why:** it's predictable and easy to explain, and it covers the example in the spec exactly. Because the query only contains `[a-z0-9]` after normalizing, `%` and `_` can't act as wildcards, and every value is a bound parameter.
- **Trade-offs:** no typo tolerance (`Nevis Welth` won't match), and non-ASCII letters are dropped on both sides (`José` → `jos`, still a consistent match). The query scans the table.
- **Change when:** advisors need typo tolerance. Use `pg_trgm` with a GIN index on a generated normalized column.

### Scores: 1.0 for name/email, 0.5 for description only
- **Why:** a match on who the client *is* matters more than a passing mention in their description. Two fixed levels are easy to reason about and to test.

## Document search

### Local embedding model: `BAAI/bge-small-en-v1.5` via fastembed
- **Alternatives:** hosted embeddings (OpenAI, Voyage, Cohere); larger local models.
- **Why:** no API key, no network at runtime (the model is baked into the Docker image), 67 MB, fast on CPU, and the best separation of the models I measured (see below).
- **Change when:** multilingual documents are needed, or quality has to be higher than a small local model can give.

### Similarity cutoff calibrated from measurements: `MIN_SIMILARITY = 0.50`
I scored 5 queries against 3 address documents (utility bill, water bill, rental agreement) and 5 unrelated ones, with four models. For `address proof`:

| Model | Size | Utility bill | Passport | Bank statement | Investment policy |
|---|---|---|---|---|---|
| **bge-small-en-v1.5** | 67 MB | **0.532** | 0.622 | 0.516 | 0.489 |
| bge-base-en-v1.5 | 210 MB | 0.396 | 0.452 | 0.413 | 0.320 |
| snowflake-arctic-embed-m | 430 MB | 0.135 | 0.207 | 0.167 | 0.058 |
| mxbai-embed-large-v1 | 640 MB | 0.489 | 0.570 | 0.483 | 0.370 |

- Bigger models did **not** separate better. With bge-base and arctic, the utility bill scored below unrelated documents.
- bge's optional query instruction prefix lowered both the scores and the separation, so it isn't used.
- A cutoff of 0.50 keeps every address document and drops the investment policy, meeting notes and tax return. The passport and bank statement still pass. The bank statement is a standard KYC proof of address, so that one is a fair match.
- **Trade-off:** absolute cosine cutoffs depend on the query and the corpus. A new document can land just above the line, as an unrelated mortgage letter did at 0.535 in my testing. The cutoff is configurable, and results are ranked, so the best matches come first.
- **Change when:** precision matters. Add hybrid keyword + vector ranking or a cross-encoder re-ranker (see FOLLOW_UPS.md).

### Embed `title + "\n" + content` once, at create time, synchronously
- **Alternatives:** a background queue; embedding the content only; chunking.
- **Why:** embedding a short document takes milliseconds. It's simplest when the document is searchable as soon as `201` returns. The title often carries the strongest signal ("Utility bill").
- **Change when:** documents get long (chunk them) or uploads arrive in bulk (use a queue and track an `embedding_status`).

### Clients first, then documents, in one array
- **Alternatives:** interleave by score; two separate arrays.
- **Why:** substring scores (1.0/0.5) and cosine similarities are on different scales, so merging them by score would be meaningless. One array with a `type` discriminator matches "a list of results" in the spec and is easy to consume.

## Summaries

### Extractive: first two sentences, capped at ~300 characters
- **Alternatives:** an LLM summary; TextRank.
- **Why:** deterministic, instant, free, and testable, with no API key. It's computed once and stored, so search never pays for it.
- **Change when:** documents are long or unstructured. Generate an LLM summary asynchronously and keep the extractive one as the fallback.

## API behaviour

| Decision | Why |
|---|---|
| **409** for a duplicate email | It's a conflict with existing state, not malformed input. |
| Duplicate detection relies on the **unique index**, not a pre-check | No race between check and insert; less code. |
| Email stored **lowercase** | Makes uniqueness and search case-insensitive. |
| **404** for an unknown client id, **422** for a non-UUID id | Keeps "doesn't exist" separate from "invalid input". |
| Blank or whitespace-only `q` → **422** | An empty search is a client error, not "return everything". |
| **UUID** ids | Not guessable or enumerable, and safe to generate anywhere. |
| No update/delete endpoints | Not in scope. The FK cascades on delete, ready for them. |
| Spec's `request_body` treated as OpenAPI `requestBody` | Typo in the brief. The generated schema uses the standard key. |

## Code structure and testing

- **Layers:** `api` (HTTP) → `services` (rules) → `repositories` (SQL). Each piece can be read and changed on its own, and routes contain no logic. *Alternative:* a single `main.py`, which is shorter but mixes HTTP, rules and SQL.
- **Dependencies on `app.state`, built by `create_app(settings, embedder)`:** tests pass a test database and a fake embedder directly, with no monkey-patching or global overrides.
- **Tests use real Postgres (`nevis_test`), not SQLite:** pgvector and `regexp_replace` behaviour must be tested for real. Tables are truncated between tests.
- **Fake embedder (hashed bag-of-words) for the fast suite**, plus one `@pytest.mark.semantic` test with the real model (`make test-all`). The fast suite runs in about 1.5 s. The real model is still checked on the case that matters.
- **Tooling:** ruff (lint + format) and `mypy --strict`, all through `make check`.
