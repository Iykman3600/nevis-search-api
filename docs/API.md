# API

Base URL: `http://localhost:8000`. Swagger UI at `/docs`, OpenAPI schema at `/openapi.json`.

Errors always have a `detail` field: a message for 404/409, or FastAPI's list of field errors for 422.

## `POST /clients`

| Field | Type | Rules |
|---|---|---|
| `first_name` | string | required, 1–100 chars (trimmed) |
| `last_name` | string | required, 1–100 chars (trimmed) |
| `email` | string | required, valid email, stored lowercase, unique |
| `description` | string \| null | optional |
| `social_links` | string[] | optional, default `[]` |

**201**
```json
{
  "id": "b944ed70-13fe-494f-b4d8-155e3f73df69",
  "first_name": "Emma",
  "last_name": "Weber",
  "email": "emma.weber@example.ch",
  "description": "Doctor saving for a home purchase.",
  "social_links": ["https://www.linkedin.com/in/emmaweber"],
  "created_at": "2026-11-26T12:50:50.608801Z"
}
```

**409**: the email is already registered (case-insensitive)
```json
{"detail": "A client with email john.doe@neviswealth.com already exists"}
```

**422**: invalid or missing fields.

## `POST /clients/{client_id}/documents`

| Field | Type | Rules |
|---|---|---|
| `title` | string | required, 1–200 chars (trimmed) |
| `content` | string | required, non-blank |

**201**: the response includes the generated `summary` (first two sentences, at most ~300 chars)
```json
{
  "id": "3e984927-032e-4842-8e60-2bf7671f068c",
  "client_id": "b944ed70-13fe-494f-b4d8-155e3f73df69",
  "title": "Mortgage pre-approval",
  "content": "Pre-approval letter from Zurich Cantonal Bank for a mortgage of up to CHF 900,000. Valid for six months from 1 November 2024. Subject to property valuation and final credit review.",
  "summary": "Pre-approval letter from Zurich Cantonal Bank for a mortgage of up to CHF 900,000. Valid for six months from 1 November 2024.",
  "created_at": "2026-11-26T12:50:50.755959Z"
}
```

**404**: no client has this id
```json
{"detail": "Client 00000000-0000-0000-0000-000000000000 not found"}
```

**422**: `client_id` is not a UUID, or the body is invalid.

## `GET /search?q=<text>`

`q` is required, 1–200 chars after trimming. The response is one array: matching **clients** first, then matching **documents**, best first. There are at most `MAX_RESULTS` (default 10) of each.

| `type` | `score` |
|---|---|
| `client` | `1.0` if the name or email matches, `0.5` if only the description matches |
| `document` | cosine similarity to the query (0–1); only results ≥ `MIN_SIMILARITY` (default 0.5) |

**200** (`q=NevisWealth`)
```json
[
  {
    "type": "client",
    "score": 1.0,
    "client": {
      "id": "0604fd3a-9f26-4fde-b747-0190e1fd1bea",
      "first_name": "John",
      "last_name": "Doe",
      "email": "john.doe@neviswealth.com",
      "description": "Senior executive planning for early retirement; prefers low-risk funds.",
      "social_links": ["https://www.linkedin.com/in/johndoe"],
      "created_at": "2026-11-26T12:50:31.431052Z"
    }
  }
]
```

**200** (`q=address proof`, one of the results)
```json
{
  "type": "document",
  "score": 0.527,
  "document": {
    "id": "97381e85-cbfd-4672-a932-c1ea3198ffc8",
    "client_id": "0604fd3a-9f26-4fde-b747-0190e1fd1bea",
    "title": "Utility bill",
    "content": "Electricity bill from City Power for March 2024, issued to John Doe at 12 Lake Road, Zurich. Amount due: CHF 84.20, payable by 30 April.",
    "summary": "Electricity bill from City Power for March 2024, issued to John Doe at 12 Lake Road, Zurich. Amount due: CHF 84.20, payable by 30 April.",
    "created_at": "2026-11-26T12:50:31.459717Z"
  }
}
```

No matches return `[]`. A missing or blank `q` returns **422**.

## `GET /health`

**200** `{"status": "ok"}`

## Configuration

Environment variables (see `.env.example`):

| Variable | Default |
|---|---|
| `DATABASE_URL` | `postgresql+psycopg://nevis:nevis@localhost:5432/nevis` |
| `EMBEDDING_MODEL` | `BAAI/bge-small-en-v1.5` |
| `MIN_SIMILARITY` | `0.5` |
| `MAX_RESULTS` | `10` |
