# Visual Agent Builder

[![CI](https://github.com/sgogula727/AIAgentBuilder/actions/workflows/ci.yml/badge.svg)](https://github.com/sgogula727/AIAgentBuilder/actions/workflows/ci.yml)

An open-source visual workflow builder for Mistral-powered agents. The MVP supports Input, Prompt, LLM, Calculator, HTTP GET, Condition, and Output nodes with PostgreSQL persistence, Redis temporary state, immutable deployments, and API invocation.

## Requirements

- Docker Desktop with Docker Compose
- A Mistral API key
- Node.js 22 and Python 3.12 only when running services outside Docker

## Start with Docker

Create a local environment file:

```bash
cp .env.example .env
```

Set `MISTRAL_API_KEY`, `MISTRAL_MODEL`, and a long random `AUTH_SECRET` in `.env`, then start the stack:

```bash
docker compose up --build
```

The migration service applies Alembic migrations before the backend starts. Open:

- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000`
- API schema: `http://localhost:8000/docs`

Stop the services with:

```bash
docker compose down
```

PostgreSQL data remains in the `postgres_data` volume. Remove that volume only when you intentionally want to erase local database data.

## Build a workflow

1. Open the dashboard and create an agent.
2. Add nodes to the canvas and connect them from Input to one or more Output nodes.
3. Select each node and complete its configuration.
4. Save the workflow.
5. Open Test workflow and submit an input.
6. Review the final output and node execution history.
7. Return to the builder and select Deploy.

LLM nodes use only Mistral. The model field must contain a model available to the configured Mistral account.

The MVP workspace login uses an email and a signed HTTP-only session cookie. It separates user data but does not verify email ownership, so replace it with a production identity provider before exposing the builder publicly. Set `AUTH_COOKIE_SECURE=true` when serving over HTTPS.

On the first login after upgrading from the pre-authentication MVP, the submitted email claims the legacy local workspace so existing agents remain accessible.

## Invoke a deployment

Deploying creates an immutable agent version and a unique deployment key. The deployment page displays both the endpoint and a built-in invocation form.

```bash
curl --request POST \
  --header "Content-Type: application/json" \
  --data '{"input":"User message"}' \
  http://localhost:8000/api/deployments/DEPLOYMENT_KEY/invoke
```

Successful response:

```json
{
  "executionId": "execution-id",
  "output": "Agent response",
  "status": "completed"
}
```

Workflow runs and deployment invocations share a Redis-backed per-client rate limit. Configure it with `RATE_LIMIT_REQUESTS` and `RATE_LIMIT_WINDOW_SECONDS`.

## Backend development

Start PostgreSQL and Redis, then install and run the backend:

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload
```

For host-based backend development, use database and Redis URLs that point to `localhost` instead of Docker service names.

## Frontend development

```bash
cd frontend
npm ci
npm run dev
```

Set `BACKEND_API_URL=http://localhost:8000` when the frontend runs on the host.

## Validation

GitHub Actions runs the backend, frontend, Docker, and Chromium checks for every push and pull request. The same checks can be run locally below.

Backend:

```bash
cd backend
ruff format --check app benchmarks tests
ruff check app benchmarks tests
mypy app benchmarks tests
pytest
```

Frontend:

```bash
cd frontend
npm run lint
npx tsc --noEmit
npm run build
npm audit --audit-level=high
npx playwright install chromium
npm run test:e2e
```

Docker Compose:

```bash
docker compose config --quiet
docker compose up --build --wait
docker compose ps
```

## Deployment

Build the frontend and backend images from their Dockerfiles, provide production PostgreSQL and Redis URLs, run `alembic upgrade head` as a release step, and then start the backend and frontend containers. Use a secret manager for `MISTRAL_API_KEY` and database credentials. Do not place credentials in images, source control, or frontend environment variables.

Terminate TLS at the hosting platform or reverse proxy. Restrict public access to PostgreSQL and Redis. The included Compose file is intended for local development and exposes database ports for convenience.

## Performance benchmarking

The benchmark runner creates a temporary calculator deployment, measures health and persisted deployment requests at multiple concurrency levels, verifies every response, and deletes the temporary agent with its executions afterward.

Run it against a backend with a test-only raised rate limit so the production limiter does not distort capacity measurements:

```bash
cd backend
python -m benchmarks.deployment_load \
  --base-url http://localhost:8001 \
  --health-requests 200 \
  --workflow-requests 100 \
  --concurrency 1 5 10 25
```

Results report requests per second, error rate, and minimum, mean, p50, p95, p99, and maximum latency. These numbers measure the specific machine and container configuration used for the run and are not production guarantees.

See the [local Apple Silicon benchmark](docs/benchmarks/local-apple-silicon.md) for the measured MVP baseline, methodology, and limitations.

## Security behavior

- Mistral credentials remain backend-only.
- Agent, deployment, and execution management is scoped to the signed-in user.
- Session cookies are signed, HTTP-only, same-site, and time-limited.
- Calculator expressions cannot execute Python or JavaScript.
- HTTP tools accept only HTTP and HTTPS, block non-public destinations, revalidate redirects, limit redirects, enforce timeouts, and cap response size.
- Workflow execution is limited to 20 executed nodes.
- Redis is required for execution state and rate limiting.
- PostgreSQL is the permanent source of truth.
- Deployments always invoke their immutable saved version.
