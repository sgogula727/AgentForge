# AgentForge

AgentForge is an open-source visual builder for creating, testing, and deploying Mistral-powered agent workflows. Users connect configurable nodes on a canvas, inspect each execution step, and expose immutable workflow versions through REST API endpoints.

## Features

- Visual workflow editing with React Flow
- Input, Prompt, LLM, Tool, Condition, and Output nodes
- Mistral-only language-model integration (for now, more models to come)
- Calculator and restricted HTTP GET tools
- LangGraph workflow execution
- Node-level execution history, latency, errors, and token usage
- PostgreSQL persistence and Redis temporary state
- Immutable agent versions and API deployments
- Signed session cookies and per-user workspace isolation
- Dockerized local development and GitHub Actions validation

## Technology

- Next.js, TypeScript, React Flow, and Tailwind CSS
- FastAPI, LangGraph, SQLAlchemy, Alembic, and Pydantic
- Mistral API
- PostgreSQL and Redis
- Docker Compose
- Pytest, Ruff, mypy, ESLint, Playwright, and GitHub Actions

## Run locally

Requirements:

- Docker Desktop with Docker Compose
- A Mistral API key

Clone the repository and create the local environment file:

```bash
git clone https://github.com/sgogula727/AgentForge.git
cd AgentForge/agent-builder
cp .env.example .env
```

Set `MISTRAL_API_KEY`, `MISTRAL_MODEL`, and a long random `AUTH_SECRET` in `.env`. Then start the application:

```bash
docker compose up --build
```

Open:

- Application: `http://localhost:3000`
- Backend API: `http://localhost:8000`
- API documentation: `http://localhost:8000/docs`

Database migrations run automatically before the backend starts. Stop the stack with:

```bash
docker compose down
```

## Try four local agents

From `agent-builder`, run `docker compose exec -T backend python - < demo.py` after startup. Sign in at http://localhost:3000 with `demo@example.com`. The script preserves existing drafts and skips agents with deployment history.

Try **Double a number** with `21`, **Ticket routing** with `urgent delivery` or `general inquiry`, **HTTP status lookup** with `go`, and **Mistral summary** with a paragraph. The last two require outbound access. Summaries use your configured Mistral account.

## Build and deploy a workflow

1. Sign in and create an agent.
2. Add nodes and connect them from Input to Output.
3. Configure and save the workflow.
4. Run a test and inspect the execution steps.
5. Deploy an immutable version.
6. Invoke the generated deployment endpoint.

```bash
curl --request POST \
  --header "Content-Type: application/json" \
  --data '{"input":"User message"}' \
  http://localhost:8000/api/deployments/DEPLOYMENT_KEY/invoke
```

## Validation

Backend:

```bash
cd agent-builder/backend
pip install -r requirements-dev.txt
ruff format --check app benchmarks tests
ruff check app benchmarks tests
mypy app benchmarks tests
pytest
```

Frontend:

```bash
cd agent-builder/frontend
npm ci
npm run lint
npx tsc --noEmit
npm run build
npm run test:e2e
```

The backend suite currently contains 100 passing tests. GitHub Actions also validates the frontend production build and the Dockerized browser workflow.

## Performance

Two local Docker trials completed 800 persisted calculator workflow invocations with no measured errors. Peak observed throughput was 139 requests per second, with sequential median workflow latency of 8 to 9 milliseconds. These figures measure local orchestration and persistence performance without Mistral generation latency and are not production capacity guarantees.

See the [benchmark report](agent-builder/docs/benchmarks/local-apple-silicon.md) for the workload, full results, and limitations.

The [December verification](agent-builder/docs/benchmarks/2026-12-21.md) completed 1,600 measured calculator requests with zero failures and a peak of 67.18 requests per second under mixed local load.

## Deploy to Render

The root `render.yaml` Blueprint provisions the frontend, backend, PostgreSQL, and Redis-compatible Key Value service.

1. Create a [Render](https://render.com) account and connect GitHub.
2. Select **New**, then **Blueprint**.
3. Choose the `sgogula727/AgentForge` repository.
4. Confirm the resources defined in `render.yaml`.
5. Enter `MISTRAL_API_KEY` and `MISTRAL_MODEL` when Render requests them.
6. Apply the Blueprint and wait for both web services to become healthy.
7. Open the `agentforge-web` URL shown by Render.

Render generates `AUTH_SECRET`, keeps PostgreSQL and Redis off the public network, runs database migrations before the API starts, and enables secure authentication cookies. On the free plan, the frontend communicates with the API through its generated HTTPS URL because free web services cannot receive private-network traffic.

The Blueprint uses free instances for an initial demo. Free web services sleep after 15 minutes without traffic, and free PostgreSQL expires after 30 days. Upgrade the service and datastore plans in Render before treating the deployment as persistent or production-ready.

## Security

Mistral credentials remain backend-only. Workflow execution is limited to 20 node steps, arbitrary code execution is not supported, and HTTP tools block private, loopback, link-local, localhost, and cloud metadata destinations.

The MVP login separates user workspaces but does not verify email ownership. Replace it with a production identity provider before exposing the application publicly.

## License

No license has been added yet.
