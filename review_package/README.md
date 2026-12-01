# PulseFlow AI

Hospital IT support ticket management backend built with FastAPI,
SQLAlchemy and PostgreSQL.

## Implemented backend features

- JWT authentication and active-user checks.
- Administrator-managed users.
- Role-based ticket access.
- Ticket creation, editing, search and filters.
- Validated ticket status transitions.
- Department assignment and assignment history.
- Ticket audit events.
- Department, category and location lookup endpoints.

AI workflow and human-review API integration are not yet complete.

## Run with Docker

Requirements: Git, Docker Desktop and Docker Compose.

1. Copy `.env.docker.example` to `.env.docker`.
2. Replace the example database password and JWT secret.
3. Ensure `DOCKER_DATABASE_URL` matches the database credentials.
   Use `db` as the database hostname inside Docker.
4. Generate a JWT secret:

   ```powershell
   python -c "import secrets; print(secrets.token_hex(64))"
   ```

5. Start the services:

   ```powershell
   docker compose --env-file .env.docker up -d --build
   ```

Database migrations run before the API starts.

- API documentation: http://127.0.0.1:8000/docs
- Application health: http://127.0.0.1:8000/health
- Database health: http://127.0.0.1:8000/health/db

Create the initial administrator interactively:

```powershell
docker compose --env-file .env.docker exec api python -m pulseflow.database.create_admin
```

View service status and logs:

```powershell
docker compose --env-file .env.docker ps -a
docker compose --env-file .env.docker logs --tail 100 migrate api
```

Stop services while retaining database data:

```powershell
docker compose --env-file .env.docker down
```

The Docker database is separate from an existing host PostgreSQL database.
Existing host data is not copied automatically. Raw ticket datasets are
not included in the image.

Ollama runs separately on the host. Model downloads and knowledge-base
ingestion are separate setup steps.

## Tests

Run unit tests in the configured local development environment:

```powershell
python -m pytest tests/unit -q
```

PostgreSQL integration tests require a migrated, separate database named
`pulseflow_test` and a `TEST_DATABASE_URL` pointing to it.

```powershell
python -m pytest tests/integration -q
```

Integration tests are skipped when `TEST_DATABASE_URL` is absent.

Never commit real environment files, passwords or JWT secrets.