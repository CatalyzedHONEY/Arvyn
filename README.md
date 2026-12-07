
# Arvyn

**Evidence-driven regulatory compliance and audit MVP**

Arvyn is a prototype for organizing regulatory requirements, linking them to source locations, recording evidence descriptions, and routing assessments for human review.

> **Status:** Development MVP. Extracted regulatory clauses are candidates, not legally verified obligations. Arvyn does not make automated legal or compliance decisions.

## Current capabilities

- Extract and review regulatory text from an RBI KYC Master Direction PDF.
- Store regulatory documents and requirement candidates in PostgreSQL.
- Trace requirements to source page and line.
- Expose requirements and compliance checks through a FastAPI API.
- Record evidence descriptions and route assessments for manual review.
- Generate preliminary clause-review classifications.
- Run automated tests with pytest.

## Technology stack

- Python
- FastAPI and Uvicorn
- PostgreSQL and SQLAlchemy
- Pydantic Settings
- PyMuPDF
- pytest
- React and Vite for the web interface

Additional dependencies are listed in `requirements.txt`.

## Project structure

```text
app/
  api/          API endpoints
  compliance/   Evidence assessment logic
  core/         Application configuration
  db/           Database models and connection
  ingestion/    Regulatory extraction and review scripts
data/
  regulatory/   Source document and generated audit files
frontend/
  src/          React application
  streamlit_app.py  Previous Streamlit interface, retained as fallback
  package.json  Frontend scripts and dependencies
scripts/        Utility scripts
tests/          Automated tests
README.md
requirements.txt
```

## Prerequisites

- Python 3.13 or a compatible supported Python version
- PostgreSQL
- Git

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/CatalyzedHONEY/Arvyn.git
cd Arvyn
```

### 2. Create and activate a virtual environment

Windows Git Bash:

```bash
python -m venv .venv
source .venv/Scripts/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure PostgreSQL

Create a PostgreSQL database named `compligraph`, or configure another database name.

Create a `.env` file in the project root:

```dotenv
APP_NAME=Arvyn
APP_VERSION=0.1.0
ENVIRONMENT=development

DB_USER=postgres
DB_PASSWORD=your_local_database_password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=compligraph
```

Replace the example password with your local PostgreSQL password. Never commit `.env` or real credentials to GitHub.

The current application expects the database tables to exist. Follow the project's database setup steps before starting the API.

## Run the API

From the project root, with the virtual environment activated:

```bash
python -m uvicorn app.api.main:app --reload
```

Open the interactive API documentation at:

http://127.0.0.1:8000/docs

Useful endpoints include:

- `GET /health`
- `GET /requirements`
- `GET /requirements/{requirement_id}`
- `GET /compliance-checks`
- `POST /compliance-checks`
- `POST /compliance-checks/{check_id}/assess`

Use `/docs` to inspect the current request and response schemas.

## Run the web interface

In a second terminal, from the repository root:

```bash
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite (normally `http://localhost:5173`). During local development, Vite proxies API requests to `https://arvyn-gflo.onrender.com`. To use another API, set `VITE_API_PROXY_TARGET` before starting Vite.

For a production build:

```bash
cd frontend
npm run build
npm run preview
```

Before building for production preview, create `.env.production` from `.env.example` and set `VITE_API_BASE_URL` to the FastAPI service URL. When hosting the built frontend separately, set that same variable in the host's build environment. Set `FRONTEND_ORIGINS` on the API service to a JSON array containing the exact frontend origin, for example `["https://your-arvyn-site.example"]`, plus any local origins you need. The API only allows browser requests from those origins.

The backend is currently configured in the frontend proxy for `https://arvyn-gflo.onrender.com`. The root `netlify.toml` deploys `frontend/dist` as a static site. In Netlify, set `VITE_API_BASE_URL` to the FastAPI service URL. After the site is created, add its assigned origin to `FRONTEND_ORIGINS` on the API service and redeploy the API.

## Run tests

```bash
python -m pytest -q
```

## Important limitations

- Extracted clause text can contain OCR or PDF extraction artifacts.
- Preliminary classifications are heuristic suggestions, not legal interpretations.
- Requirements remain unverified until manually checked against the source document.
- Evidence descriptions alone cannot prove compliance.
- Assessments require human review.
- This prototype is not a substitute for professional legal or compliance review.

## Development status

Arvyn is an evolving MVP. The current focus is reliable source traceability, evidence review, testing, documentation, and a usable demonstration workflow.
