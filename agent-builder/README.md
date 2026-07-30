# Visual Agent Builder

An open-source project for building visual Mistral workflows.

## Environment

```bash
cp .env.example .env
```

Replace the Mistral API key placeholder in `.env`. Never commit `.env`.

## Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

The backend runs at `http://localhost:8000`.

## Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend runs at `http://localhost:3000`.

Docker and deployment instructions will be added when those features are available.
