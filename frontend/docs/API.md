# FastAPI contract

Audited against the running instance's `/openapi.json` and `src/pulseflow/api/`.
All paths are relative to `VITE_API_BASE_URL`. UUIDs are strings, dates are ISO
8601, and optional foreign keys can be null. Authenticated requests use an
OAuth2 Bearer access token. Missing, expired, invalid and inactive sessions
produce 401; insufficient roles produce 403. Unless stated otherwise, malformed
params or payloads return 422, and database failures return 503. JSON errors use
`detail` as a string or a FastAPI validation array.

| Method / URL | Access | Request and pagination | Success / additional errors |
| --- | --- | --- | --- |
| GET `/health` | Public | — | 200 `{status}` |
| GET `/health/db` | Public | — | 200 `{status,database}`; 503 if disconnected |
| POST `/auth/token` | Public | URL-encoded OAuth2 password form: `username` (email), `password`; optional OAuth2 `grant_type` (`password`), `scope`, `client_id`, `client_secret` | 200 `{access_token,token_type:"bearer"}`; 401 bad credentials/inactive |
| GET `/users/me` | Active user | — | 200 `UserRead` |
| GET `/users/me/roles` | Active user | — | 200 `{roles:string[]}` |
| GET `/users` | Admin | Offset/limit, newest first | 200 `UserRead[]` |
| POST `/users` | Admin | `full_name` (1–150, trimmed), `email` (3–255, normalized), `password` (12–128), `role` (`requester` by default, or `support`), optional `department_id` | 201 `UserRead`; 404 department, 409 duplicate/conflict, 422 blank name or invalid email |
| PATCH `/users/{id}/active` | Admin | `{is_active:boolean}` (strict boolean) | 200 `UserRead`; 404 user, 409 self or other administrator deactivation |
| GET `/departments` | Public | Alphabetical; unpaginated | 200 `{id,name,description}[]` |
| GET `/categories` | Active user | Offset/limit; alphabetical | 200 `{id,name,default_department_id}[]` |
| GET `/locations` | Active user | Offset/limit; alphabetical | 200 `{id,name,description}[]` |
| GET `/tickets` | Ticket roles | Offset/limit; exact `status` and `priority` strings (1–30 chars), `category_id`, `department_id`, `location_id`; `search` (literal case-insensitive description substring, 1–200 chars); newest first | 200 `TicketRead[]`; 422 whitespace-only search; no count or cursor |
| POST `/tickets` | Active user | `{description,location_id?}`; trimmed description 1–10000 chars | 201 `TicketRead`; 404 location; may queue automatic AI analysis |
| GET `/tickets/{id}` | Visible ticket | UUID | 200 `TicketRead`; 404 missing or out of scope |
| PATCH `/tickets/{id}` | Visible ticket; admin/support unless closed, requester only Open | `{description?,location_id?}`; at least one field; trimmed non-null description 1–10000 chars; `location_id:null` clears | 200 `TicketRead`; 404 ticket/location, 409 status restriction |
| PATCH `/tickets/{id}/status` | Admin or support on visible ticket | `{status}`; allowed edges below | 200 `TicketRead`; 404 invisible/missing, 409 invalid transition |
| GET `/tickets/{id}/events` | Visible ticket | Offset/limit; oldest first | 200 `TicketEventRead[]`; 404 invisible/missing |
| GET `/tickets/{id}/assignments` | Visible ticket | Offset/limit; oldest first | 200 `TicketAssignmentRead[]`; 404 invisible/missing |
| POST `/tickets/{id}/assignments` | Admin | `{department_id}`; only Open/Assigned | 200 `TicketRead` (`Assigned`); 404 ticket/department, 409 status |
| GET `/tickets/{id}/analysis` | Admin or support on visible ticket | — | 200 latest `AnalysisRead` plus nullable `review`; 404 invisible/missing or no analysis |
| POST `/tickets/{id}/analysis` | Admin or support on visible ticket | No body | 202 `{ticket_id,status:"queued"}`; 404 invisible/missing, 409 Closed, 503 disabled |
| GET `/analyses/pending` | Admin or support | Offset/limit; latest unreviewed analysis per visible non-Closed ticket, newest first | 200 `AnalysisRead[]` |
| POST `/analyses/{id}/review` | Admin or support on visible ticket | `decision` (`approved`, `corrected`, `rejected`), optional `review_notes` ≤5000; only corrected requires one or both `corrected_category_id` / `corrected_priority` (`Low`, `Medium`, `High`, `Critical`) | 201 `ReviewRead`; 404 analysis/category, 409 stale, already reviewed or Closed, 422 approve without a suggestion |

`offset` starts at zero; `limit` defaults to 20 and supports 1–100. The UI requests
one extra row to determine whether there is a next page. Reads are
scope-based: admin sees all tickets; support sees only its own assigned
department (no department means no visible tickets); requester sees only tickets
it created. Same-status writes are no-ops. Transitions are Open or Assigned → In
Progress → Resolved → Closed or Open. Assignment is separate from transition.

- `TicketRead`: `id`, `description`, `status`, `priority`, `category_id`,
  `created_at`, `resolved_at`, `assigned_department_id`, `location_id`. No title,
  requester identity or updated timestamp. Category, priority and department
  are absent from the create/edit body. The display title is an excerpt.
- `TicketEventRead`: `id`, `ticket_id`, `event_type`, `old_values`, `new_values`,
  `created_at`. There is no audit actor field in the response.
- `TicketAssignmentRead`: `id`, `ticket_id`, `department_id`, `assigned_by`
  (nullable UUID), `assigned_at`, `ended_at`. No assignee name lookup.
- `UserRead`: `id`, `full_name`, `email`, `department_id`, `is_active`. Roles
  only via `/users/me/roles` for the current user. No public admin creation,
  user editing, department reassignment for users, or role CRUD.
- `AnalysisRead`: `id`, `ticket_id`, `predicted_category_id`,
  `predicted_priority`, `confidence_score` (0–1), `reasoning`, `extracted_data`,
  `model_name`, `model_version`, `created_at`. The agent may store a partial or
  failed result, reported through its extracted errors/flags. No job status API.
- `ReviewRead`: `id`, `analysis_id`, `reviewer_id`, `decision`,
  `corrected_category_id`, `corrected_priority`, `review_notes`, `reviewed_at`.
  Approval/correction may apply category and priority; rejection records only.

JWTs are signed HS256 access tokens with expiry (30 minutes by default); no
refresh, logout, or revocation endpoint and no auth cookies. FastAPI also serves
public documentation: `GET /openapi.json` (200 JSON contract), `GET /docs`
(200 Swagger UI HTML), `GET /docs/oauth2-redirect` (200 Swagger OAuth callback HTML)
and `GET /redoc` (200 ReDoc HTML). The React application does not call those routes.
