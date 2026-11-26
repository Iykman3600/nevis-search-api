# How I would extend this

Likely next steps, with the approach and the code that would change.

| Topic | Approach | Where |
|---|---|---|
| **Typo-tolerant client search** | `pg_trgm` `similarity()` on a generated normalized column with a GIN index; keep substring matches scored first | `repositories/clients.py`, `models.py` |
| **Better document precision** | Hybrid ranking: Postgres full-text (`ts_rank`) + vector similarity combined with reciprocal rank fusion; or a cross-encoder re-ranker on the top 20 | `repositories/documents.py`, `services/search.py` |
| **LLM summaries** | Generate asynchronously after create; store with the model name; keep the extractive summary as fallback | `summary.py`, `services/documents.py` |
| **Pagination / limits** | `limit` + `offset` (or a cursor) query params per result type | `api/search.py`, repositories |
| **Filter by client or type** | Optional `client_id` / `type` params → extra `WHERE` clauses | `api/search.py`, repositories |
| **Update / delete** | `PATCH`/`DELETE` endpoints; re-embed and re-summarize when the title or content changes | new routes + services |
| **Auth & per-advisor isolation** | OAuth2/JWT; an `advisor_id` on clients; every query scoped by it (or Postgres row-level security) | `api/deps.py`, models, repositories |
| **Long documents** | Split into ~500-token chunks, one embedding each; a document's score = its best chunk | new `document_chunks` table |
| **Scale (millions of docs)** | HNSW index; embedding in a worker queue; read replicas; later a dedicated search engine | `models.py`, `services/documents.py` |
| **Multilingual** | Swap to `intfloat/multilingual-e5-*` and re-calibrate `MIN_SIMILARITY`; unaccent for client search | `config.py`, `text.py` |
| **Schema migrations** | Alembic, starting from the current models | new `migrations/` |
| **Observability** | Structured logs with request ids; latency metrics for embedding and search; `/health` checks the DB | `main.py` |
| **CI** | GitHub Actions: `make check` with a pgvector service container | `.github/workflows/` |

## Questions I would expect

- **Why not Elasticsearch?** One datastore and transactional consistency matter more than advanced text features at this size. See DECISIONS.md.
- **Why is the passport returned for "address proof"?** A small model sees both as "documents proving identity details". The cutoff was calibrated on measurements, and the fix is hybrid ranking or a re-ranker, not a stricter threshold.
- **Why do clients come before documents?** Their scores are on different scales, so interleaving them by score would be misleading.
- **How would you test semantic quality over time?** A small labelled query→document set, checked in CI against precision@k and recall@k whenever the model or cutoff changes.
