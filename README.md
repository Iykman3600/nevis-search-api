# Nevis Search API

A small FastAPI service that lets wealth advisors create **clients** and their **documents**, and search across both from one endpoint:

- **Clients** match on name, email or description, ignoring case, spaces and punctuation (`NevisWealth` → `john.doe@neviswealth.com`).
- **Documents** match on meaning, using local embeddings in PostgreSQL + pgvector (`address proof` → a utility bill).

Each document gets a short summary when it is created.

## Quick start

Requires Docker.

```bash
make up      # build and start Postgres + API on http://localhost:8000
make seed    # load 5 sample clients with 10 documents (safe to re-run)
```

Interactive docs: <http://localhost:8000/docs>

```bash
curl "localhost:8000/search?q=NevisWealth"      # → John Doe (client)
curl "localhost:8000/search?q=address%20proof"  # → utility bill, water bill, rental agreement, …

curl -X POST localhost:8000/clients -H 'content-type: application/json' \
  -d '{"first_name": "Emma", "last_name": "Weber", "email": "emma.weber@example.ch"}'

curl -X POST localhost:8000/clients/<client_id>/documents -H 'content-type: application/json' \
  -d '{"title": "Utility bill", "content": "Electricity bill for 12 Lake Road, Zurich."}'
```

## Development

Requires [uv](https://docs.astral.sh/uv/) and the database from `make up`.

| Command | What it does |
|---|---|
| `make install` | Install dependencies |
| `make check` | Lint (ruff), type-check (mypy --strict), fast tests |
| `make test` | Fast tests (fake embedder) |
| `make test-all` | Also runs the real-model semantic test |
| `make format` | Auto-format and fix lint |
| `make down` | Stop the stack |

Tests run against a separate `nevis_test` database that compose creates on first start.

## Layout

```
app/
  api/            HTTP routes only
  services/       business rules (duplicate email, unknown client, search composition)
  repositories/   all SQL
  embeddings.py   Embedder protocol + fastembed implementation
  summary.py      extractive summary
  text.py         query normalization
scripts/seed.py   sample data
tests/            unit + API tests
```

## More

- [docs/API.md](docs/API.md): endpoints, payloads, status codes
- [docs/DECISIONS.md](docs/DECISIONS.md): design decisions and trade-offs
- [FOLLOW_UPS.md](FOLLOW_UPS.md): how I would extend this
