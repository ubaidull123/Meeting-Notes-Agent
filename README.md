<div align="center">

# Meeting Notes Agent

### From transcript to assigned tasks and reviewed follow-ups

A multi-workspace AI collaboration platform that transforms meeting recordings and transcripts into structured summaries, decisions, insights, tasks, and approved follow-up emails.

[**Run the local walkthrough**](#try-the-workflow-without-provider-keys) · [Explore the architecture](#architecture) · [Run locally](#local-development)

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-149ECA?logo=react&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Alembic-4169E1?logo=postgresql&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-111827)

</div>

![Completed pilot meeting and its assigned task in progress](docs/images/done.svg)

*Signed-in local dashboard with fictional data. The walkthrough uses fixed outputs and simulated usage counts.*

## Try the workflow without provider keys

After [installing dependencies and migrating the local database](#local-development),
run the following from the repository root **instead of** the regular API command.

```bash
uv run --locked --group test python tests/demo_server.py
```

Start the [frontend](#4-start-the-frontend) in a second terminal. Use only the
disposable local `meetings_test` database. The demo replaces the processing
graph with an in-memory test double. It supports the following path only.
Keep the server running between steps. Neither a model nor an email provider
is called, and the same example output appears for every transcript.

1. Register a fictional user such as `owner@example.com` and sign in. Open the workspace switcher and create **Orbit Studio**.
2. Under **Projects**, create **Onboarding pilot**. Open **Meetings** and create **Pilot kickoff** in that project. Select yourself as a participant.
3. Choose **Paste transcript**, enter “Start with five teams. Prepare the pilot checklist.” and create the meeting.
4. Choose **Start processing**, then **Review results** and **Submit Approve**. The workflow pauses again for email review.
5. In **Tasks**, assign the checklist to yourself and select **In progress**. Reopen the meeting and choose **Review email → Skip Email → Submit**. The dashboard should show a completed meeting and one task still in progress.

![Reviewing the synthetic pilot summary before approving the notes](docs/images/review.svg)

The [owner-to-member integration test](tests/test_team_e2e.py) registers synthetic
accounts through FastAPI, creates workspace data and checks which actions a
member can take. The [review tests](tests/test_review_flow.py) run the LangGraph
approval paths with simulated model output and a delivery recorder. Approving
the notes alone does not send the email under the default settings.
See [Quality checks](#quality-checks) to run both against a disposable database.

## What it does

Meeting Notes Agent turns raw conversations into a secure, team-scoped workflow:

- Upload audio, upload a transcript, or paste transcript text.
- Generate summaries, decisions, insights, and action items with LangGraph.
- Review and revise AI output before it becomes final.
- Assign structured tasks to project members and track their status.
- Select meeting-specific recipients, review the email, and approve delivery.
- Organize work across multiple isolated teams, projects, and meetings.
- Use personal provider credentials or application credits without exposing secrets.

## Product workflow

```mermaid
flowchart LR
    A[Workspace] --> B[Project]
    B --> C[Project members]
    C --> D[Meeting participants]
    D --> E[Audio or transcript]
    E --> F[AI processing]
    F --> G[Human review]
    G --> H[Tasks and decisions]
    H --> I[Email review]
    I --> J[Selected recipients]
```

Project membership, meeting participation, task assignment, and email recipients are separate relationships. That keeps collaboration flexible without weakening access control.

## Highlights

### Collaborative workspaces

- Create and switch between multiple teams without stale cross-team data.
- Team-scoped Owner, Admin, and Member roles.
- Project membership and participant-restricted meeting access.
- Member dashboards focused on assigned tasks, meetings, projects, and decisions.

### Meeting intelligence

- Draft-first meeting creation with editable metadata and participants.
- Asynchronous transcription and AI processing.
- Structured summaries, decisions, insights, and action items.
- Human approval, revision, rejection, and email-review checkpoints.
- Processing states that remain consistent after refresh.

### Production-minded security

- Backend-enforced team, project, meeting, and task authorization.
- IDOR protection for tenant-scoped resources.
- Platform administration separated from team administration.
- Encrypted user provider credentials with masked API responses.
- Creator-based provider and billing ownership preserved during delegated processing.

## Architecture

| Layer | Technology | Responsibility |
| --- | --- | --- |
| Web application | React 18, TypeScript, Vite, Tailwind CSS | Role-aware workspace, meetings, reviews, tasks, and settings |
| Client data | TanStack React Query, Axios | Team-scoped caching, API requests, and authenticated refresh |
| API | FastAPI, Pydantic | REST endpoints, validation, authentication, and authorization |
| Persistence | SQLAlchemy, PostgreSQL, Alembic | Tenant relationships, transactional data, and schema migrations |
| AI workflow | LangGraph, OpenAI/OpenRouter integrations | Transcription, extraction, summarization, redaction, and task generation |
| Delivery | Mailgun or Resend | Admin-approved meeting follow-up email |
| Hosting | Vercel and Heroku | SPA delivery and API runtime |

```text
User
└── TeamMembership → Team
    └── Project
        ├── ProjectMembership
        └── Meeting
            ├── Participants
            ├── AI results and review state
            ├── Tasks
            └── Email recipients
```

The API is served under `/api/v1`. Authenticated tenant requests carry an `X-Team-ID` header, which is validated against database membership rather than trusted directly.

## Local development

### Prerequisites

- Python 3.13
- [uv](https://docs.astral.sh/uv/)
- Node.js 20+
- PostgreSQL 16 or Docker for the database
- C compiler, Python headers and PostgreSQL client headers (including `pg_config`, provided by `libpq-dev` on Ubuntu)
- FFmpeg for splitting and transcribing longer recordings

### 1. Install the backend

```bash
git clone https://github.com/ubaidull123/Meeting-Notes-Agent.git
cd Meeting-Notes-Agent
uv sync --locked --python 3.13 --group test
```

For a fresh checkout, start a disposable local database and create a private
configuration file. This Bash example uses Docker only for PostgreSQL. The
container loses its data when stopped. For an existing PostgreSQL server,
skip Docker and substitute an empty local database URL.

```bash
docker run --rm -d --name notes-db -p 127.0.0.1:5432:5432 \
  -e POSTGRES_PASSWORD=localonly -e POSTGRES_DB=meetings_test postgres:16
docker exec notes-db pg_isready -U postgres -d meetings_test
```

Wait for “accepting connections” before migrating. Run this once from the
repository root. It refuses to overwrite an existing `.env`.

```bash
(
  umask 077
  set -C
  {
    echo 'DATABASE_URL=postgresql://postgres:localonly@localhost:5432/meetings_test'
    echo 'LANGSMITH_TRACING=false'
    for key in JWT_SECRET_KEY JWT_REFRESH_SECRET_KEY CREDENTIAL_ENCRYPTION_KEY; do
      printf '%s=%s\n' "$key" "$(openssl rand -hex 32)"
    done
  } > .env
)
```

See [the environment template](.env.example) for optional integrations.
Real processing and delivery require configured providers and may incur costs.

Never commit `.env` or real credentials.

### 2. Apply database migrations

```bash
uv run alembic upgrade head
uv run alembic current
```

Alembic owns schema evolution. Application startup verifies connectivity but does not replace migration execution.

### 3. Start the API

```bash
uv run uvicorn meeting_notes_agent.api.main:app --reload --port 8000
```

Useful development endpoints:

- API documentation: `http://localhost:8000/docs`
- Health: `http://localhost:8000/health`
- Readiness: `http://localhost:8000/health/ready`

### 4. Start the frontend

```bash
cd frontend
npm ci
VITE_API_URL=http://localhost:8000/api/v1 npm run dev
```

Then open `http://localhost:5173`.

## Quality checks

Use only a disposable database. Tests write fixture data. With the local
database above migrated, run these commands from the repository root.

```bash
export TEST_DATABASE_URL=postgresql://postgres:localonly@localhost:5432/meetings_test
uv run --locked --group test pytest -q tests/test_team_e2e.py tests/test_review_flow.py
uv run --locked --group test pytest -q
```

Run the frontend checks:

```bash
cd frontend
npm run lint
npm run test
npm run build
```

Validate migrations after model changes:

```bash
uv run alembic check
```

The test suite covers authentication, billing, meeting processing, review and email flows, task behavior, PostgreSQL tenancy constraints, cross-team authorization, participant access, and multi-workspace meeting management.

## Project structure

```text
.
├── alembic/                     # Versioned database migrations
├── frontend/                    # React/Vite application
├── src/meeting_notes_agent/
│   ├── api/                     # FastAPI application and routers
│   ├── auth/                    # Authentication dependencies and security
│   ├── database/                # SQLAlchemy models and repositories
│   ├── services/                # Authorization and domain services
│   ├── Nodes/                   # LangGraph processing nodes
│   └── graph.py                 # Meeting-processing workflow
└── tests/                       # Backend, security, and tenancy tests
```

## Deployment

- The React SPA is deployed to Vercel with its API base URL compiled from `VITE_API_URL`.
- FastAPI exposes liveness and database readiness endpoints. The hosted API returned HTTP 503 on both `/health` and `/health/ready` during verification. Use the local walkthrough for signed-in features.
- PostgreSQL schema changes are applied explicitly with `alembic upgrade head`.
- CORS uses exact frontend origins; application secrets remain server-side.

[Public landing page (frontend only)](https://meeting-notes-agent-eight.vercel.app)

## License

Released under the [MIT License](LICENSE).
