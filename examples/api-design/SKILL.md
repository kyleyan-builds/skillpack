# API Design

Follow these conventions when designing or modifying REST API endpoints.

## URL Structure

- Use nouns, not verbs: `/users` not `/getUsers`
- Plural resource names: `/orders` not `/order`
- Nest for relationships: `/users/{id}/orders`
- Max 2 levels of nesting — beyond that, use query params or top-level resources
- Lowercase with hyphens: `/order-items` not `/orderItems`

## HTTP Methods

| Method | Purpose | Idempotent | Response |
|--------|---------|------------|----------|
| GET | Read | Yes | 200 with data |
| POST | Create | No | 201 with created resource |
| PUT | Full replace | Yes | 200 with updated resource |
| PATCH | Partial update | No | 200 with updated resource |
| DELETE | Remove | Yes | 204 no content |

## Response Format

Always return consistent JSON:

```json
{
  "data": { ... },
  "meta": { "page": 1, "total": 42 }
}
```

For errors:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Email is required",
    "details": [{ "field": "email", "issue": "required" }]
  }
}
```

## Rules

- Always version your API: `/api/v1/users`
- Use proper HTTP status codes (don't return 200 for errors)
- Paginate list endpoints by default (limit/offset or cursor)
- Accept and return UTC timestamps in ISO 8601 format
- Use consistent error codes across all endpoints
- Filter with query params: `GET /users?role=admin&status=active`
- Return only the fields the client needs — support `?fields=name,email`
