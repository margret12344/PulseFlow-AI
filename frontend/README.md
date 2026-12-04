# PulseFlow AI frontend

The React workspace for the PulseFlow AI hospital IT service desk. It uses the existing FastAPI application and can run alongside Streamlit.

## Run locally

Use Node.js 22.12 or newer (or Node.js 20.19+ in the 20.x series) and npm. Start the existing backend stack using the [repository setup](../README.md). With a local `.env.docker` already configured, the commands from the repository root are:

```sh
docker compose --env-file .env.docker up -d
curl -fsS http://127.0.0.1:8000/health/db
cd frontend
npm ci
npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173) and sign in with your existing PulseFlow account. Vite forwards `/api/*` to FastAPI at `http://127.0.0.1:8000`, stripping `/api`. This avoids needing to add the React origin to the local API’s CORS settings. For a different backend, set `PULSEFLOW_API_PROXY_TARGET` in `frontend/.env.local` or in the shell before starting Vite. [`frontend/.env.example`](.env.example) lists defaults. The frontend does not connect to PostgreSQL; the local Docker database remains on host port `5434`.

## Build and serve

```sh
cd frontend
npm ci
npm run typecheck
npm run lint
npm test
npm run build
npm run preview
```

Vite’s local preview is at [http://127.0.0.1:4173](http://127.0.0.1:4173) and uses the same `/api` proxy by default. For deployment, serve `frontend/dist/` over HTTPS, fall back to `index.html` for client-side routes such as `/tickets/{id}`, and proxy `/api/*` to FastAPI with the prefix stripped. If deploying to a separate API origin, set `VITE_API_BASE_URL` to its public HTTPS URL **at build time** and configure FastAPI to allow the exact frontend origin. `VITE_*` variables are visible to browsers; keep credentials, JWT signing keys and database URLs out of them.

## Pages and permissions

| Page | Administrator | IT Support | Requester |
| --- | --- | --- | --- |
| `/login` | Sign in | Sign in | Sign in |
| `/` | Service desk overview | Department overview | Personal overview |
| `/tickets` | All tickets | Department-assigned tickets | Own tickets |
| `/tickets/new` | Report an issue | Report an issue | Report an issue |
| `/tickets/:id` | Edit eligible tickets; assign departments, transition status, review AI | Edit, transition and review visible tickets | Edit own Open tickets |
| `/reviews` | Review queue across departments | Department review queue | — |
| `/users`, `/users/new` | List, provision, activate and deactivate accounts | — | — |
| `/directory` | Browse departments, categories and locations | — | — |

Ticket detail includes activity and assignment history for every visible ticket. Administrators cannot be deactivated through the API. Support users without a department have empty queues. Support can submit a ticket but it will only be visible to them once routed to their department. The backend checks permissions for every protected API request. See [API contract](docs/API.md) for all endpoints, schemas, status transitions and errors.

## Architecture

- `src/App.tsx`, `src/routes.tsx`, `src/components/Shell.tsx`: React Router routes, role checks, mobile navigation and lazy-loaded pages.
- `src/features/auth/`: OAuth2 password-form sign-in and verification through `/users/me` and `/users/me/roles`. JWTs are kept in memory, so signing out, reloading or closing the tab clears the session. Expiry or an authenticated `401` returns the user to sign-in. `src/main.tsx` scopes TanStack Query caches to the session.
- `src/api/`: Axios client, sanitized API errors, typed endpoint contracts, reference data queries and ticket cache invalidation. The ticket list stores search, filters and pagination in the URL.
- `src/features/`: Role-specific pages and React Hook Form + Zod validation. `src/components/ui/` contains the shadcn/ui-style Button and Alert Dialog sources; Tailwind CSS and Lucide provide styling and icons. Logical CSS properties and bidirectional text markup prepare the layout for later RTL work; the current interface is English.
- `src/test/`: Vitest and Testing Library checks for authentication, authorization, expiry, navigation, forms, errors and components. `e2e/workspace.spec.ts` exercises the production build in Chromium against FastAPI.

## Live verification

Use a **disposable migrated and seeded database** with AI analysis enabled. The Playwright test creates two accounts and a ticket, writes an analysis review, and changes account and ticket status; the API does not offer deletes for these test records. To run against a disposable stack you already have, provision an administrator using `python -m pulseflow.database.create_admin` and export these variables for the test process only:

| Variable | Value |
| --- | --- |
| `PULSEFLOW_E2E_API_TARGET` | Disposable FastAPI base URL, e.g. `http://127.0.0.1:18000` |
| `PULSEFLOW_E2E_ADMIN_EMAIL` | Disposable administrator email |
| `PULSEFLOW_E2E_ADMIN_PASSWORD` | Disposable administrator password |

```sh
cd frontend
npm ci
npm exec -- playwright install chromium --only-shell
npm run build
npm run test:e2e
unset PULSEFLOW_E2E_ADMIN_EMAIL PULSEFLOW_E2E_ADMIN_PASSWORD PULSEFLOW_E2E_API_TARGET
```

Playwright starts a separate preview on `127.0.0.1:15173`. It checks real sign-in for all roles; user provisioning, deactivation and reactivation; ticket visibility, search, editing, assignments and status changes; AI analysis and human review; and desktop, tablet and mobile layout. Screenshots are saved in the ignored `frontend/test-results/` directory.

From the repository root, the following starts a disposable FastAPI instance and a fresh in-memory PostgreSQL database. Only model chat responses are supplied by a deterministic Ollama fixture, so the browser suite checks the real job, persistence and human-review paths without depending on model inference speed. The subshell generates throwaway credentials and removes its containers on exit:

```sh
(
  set -e
  export POSTGRES_PASSWORD="$(openssl rand -hex 32)"
  export DATABASE_URL="postgresql+psycopg://postgres:$POSTGRES_PASSWORD@pulseflow-react-check-db:5432/pulseflow_verify"
  export JWT_SECRET_KEY="$(openssl rand -hex 48)"
  docker run -d --rm --name pulseflow-react-check-db --network pulseflow-ai_default \
    --tmpfs /var/lib/postgresql/data -e POSTGRES_PASSWORD -e POSTGRES_DB=pulseflow_verify postgres:16-alpine
  trap 'docker stop pulseflow-react-check-db >/dev/null' EXIT
  ready=0
  for attempt in $(seq 1 30); do
    if docker exec pulseflow-react-check-db pg_isready -q -h 127.0.0.1 -U postgres -d pulseflow_verify; then
      ready=1
      break
    fi
    sleep 1
  done
  test "$ready" = 1
  docker run --rm --network pulseflow-ai_default -e DATABASE_URL pulseflow-api:dev \
    sh -c 'alembic upgrade head && python -m pulseflow.database.seed_reference_data'
  docker run -d --rm --name pulseflow-react-check-model --network pulseflow-ai_default \
    --entrypoint python --mount "type=bind,src=$PWD/frontend/e2e/ollama_fixture.py,dst=/ollama_fixture.py,readonly" \
    pulseflow-api:dev /ollama_fixture.py
  trap 'docker stop pulseflow-react-check-model pulseflow-react-check-db >/dev/null' EXIT
  docker run -d --rm --name pulseflow-react-check-api --network pulseflow-ai_default \
    -p 127.0.0.1:18000:8000 -e DATABASE_URL -e JWT_SECRET_KEY \
    -e LLM_BASE_URL=http://pulseflow-react-check-model:11434 -e AI_ANALYSIS_ENABLED=true \
    -e HF_HUB_OFFLINE=1 -e OMP_NUM_THREADS=1 -e OPENBLAS_NUM_THREADS=1 pulseflow-api:dev
  trap 'docker stop pulseflow-react-check-api pulseflow-react-check-model pulseflow-react-check-db >/dev/null' EXIT
  export PULSEFLOW_E2E_API_TARGET=http://127.0.0.1:18000
  export PULSEFLOW_E2E_ADMIN_EMAIL="verify-admin-$(openssl rand -hex 4)@example.test"
  export PULSEFLOW_E2E_ADMIN_PASSWORD="$(openssl rand -hex 24)"
  printf '%s\n%s\n' "$PULSEFLOW_E2E_ADMIN_EMAIL" "$PULSEFLOW_E2E_ADMIN_PASSWORD" | \
    docker exec -i pulseflow-react-check-api python -c '
import sys
import pulseflow.database.create_admin as cli
email = sys.stdin.readline().strip()
password = sys.stdin.readline().strip()
cli.input = lambda prompt: email if prompt.startswith("Email") else "Verification Admin"
cli.getpass = lambda prompt: password
cli.create_admin()
'
  unset POSTGRES_PASSWORD DATABASE_URL JWT_SECRET_KEY
  cd frontend
  npm ci
  npm exec -- playwright install chromium --only-shell
  npm run build
  npm run test:e2e
)
```

## Current backend limits

- Dashboard counts describe the latest 20 visible tickets. The API does not provide total counts, statistics, or a separate ticket title; the UI uses a description excerpt as the heading.
- Reference data is read-only. There is no API to change a user’s role or department, list other users’ roles, or create administrators through the UI.
- AI needs the configured backend and model. A queued request can take time, and may return partial or failed suggestions. There is no job status API; the UI checks for a new result after a manual request and offers refresh if it is still unavailable. Only submitting a human review can apply an AI suggestion to a ticket.
- The backend has no token refresh or revocation and no server-side logout. Full Arabic translation, cross-browser accessibility auditing, and production hosting are outside the current implementation.
