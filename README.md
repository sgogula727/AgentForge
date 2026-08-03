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

The backend suite currently contains 97 passing tests. GitHub Actions also validates the frontend production build and the Dockerized browser workflow.

## Performance

Two local Docker trials completed 800 persisted calculator workflow invocations with no measured errors. Peak observed throughput was 139 requests per second, with sequential median workflow latency of 8 to 9 milliseconds. These figures measure local orchestration and persistence performance without Mistral generation latency and are not production capacity guarantees.

See the [benchmark report](agent-builder/docs/benchmarks/local-apple-silicon.md) for the workload, full results, and limitations.

## Security

Mistral credentials remain backend-only. Workflow execution is limited to 20 node steps, arbitrary code execution is not supported, and HTTP tools block private, loopback, link-local, localhost, and cloud metadata destinations.

The MVP login separates user workspaces but does not verify email ownership. Replace it with a production identity provider before exposing the application publicly.

## License

No license has been added yet.
