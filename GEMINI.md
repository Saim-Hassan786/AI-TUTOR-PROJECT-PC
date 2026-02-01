# Project: ai-teacher-project

An AI-powered educational automation system for teaching, evaluation, and task orchestration.

## Core Instructions

- You are working on a full-stack application with FastAPI backend and Next.js frontend
- Always use Python 3.11+ with strict typing—avoid `Any` unless absolutely necessary
- Use `uv` for all Python package management (`uv add`, `uv pip install`)
- Follow async-first patterns throughout the backend
- Use Pydantic v2 for all data validation and schemas
- Use LiteLLM for LLM-agnostic integrations (Gemini is the primary model)
- Backend must be fully built with FastAPI

## Code Style

### Python (Backend)

- Strict type hints on all functions, parameters, and return values
- FastAPI for exposing all backend API routes
- Use `async/await` for all I/O operations
- Prefer dataclasses or Pydantic models over plain dicts
- Use ruff for linting, black for formatting
- Follow PEP8 and PEP257 (docstrings)
- Small, composable functions (max 40 lines)
- Max file size: 300 lines—split if larger

### TypeScript (Frontend)

- Use TypeScript strict mode
- Prefer functional components with hooks
- Use TailwindCSS + shadcn/ui for styling
- Type all props and API responses

## File Organization

```
src/backend/app/
├── api/          # FastAPI route handlers
├── services/     # Business logic layer
├── agents/       # OpenAI Agents SDK workflows
│   ├── tools/    # Agent tool definitions
│   └── workflows/# Multi-step agent flows
├── db/           # Supabase database operations
├── auth/         # JWT validation, Supabase Auth
├── models/       # Pydantic models
├── schemas/      # Request/response schemas
├── mcp/          # MCP server integrations
└── utils/        # Shared utilities

src/frontend/src/
├── components/   # Reusable UI components
├── features/     # Feature-specific modules
├── services/     # API and Supabase clients
├── hooks/        # Custom React hooks
└── routes/       # Page components
```

## Testing Requirements

- Framework: pytest + pytest-asyncio
- Location: `src/backend/tests/unit/` and `src/backend/tests/integration/`
- Coverage target: 85-90% minimum
- **Always mock external services**: Supabase, LLM APIs, MCP servers
- Tests must pass before any commit
- No `@pytest.mark.skip` in production branches

When writing tests:

```python
# Use fixtures for common setup
@pytest.fixture
async def mock_supabase():
    with patch("app.db.client.supabase") as mock:
        yield mock

# Name tests descriptively
async def test_create_lesson_returns_lesson_id_on_success():
    ...
```

## Database (Supabase)

- Use `supabase-py` for all backend database operations
- Always use parameterized queries—never string interpolation
- Implement Row Level Security (RLS) policies for all tables
- Validate JWT tokens in middleware before database access
- Use Supabase Storage buckets for file uploads (lessons, submissions)

## Agent Development

When creating or modifying agents:

- Define tools in `agents/tools/` with clear docstrings
- Workflows go in `agents/workflows/`
- Always include error handling and retry logic
- Log agent actions for debugging
- Use structured outputs (JSON) for agent responses

## Key Commands

```bash
# Backend
uvicorn src.backend.app.main:app --reload  # Start server
pytest -q                                   # Run tests
ruff check . && black .                    # Lint and format

# Frontend
npm run dev                                 # Start dev server
npm run test                               # Run tests

# Agents
python src/backend/app/agents/main.py      # Run agent workflows
```

## Do NOT

- Commit `.env` files or expose secrets
- Use shared mutable global state
- Skip type hints or use `Any` loosely
- Write functions longer than 40 lines
- Make database queries without parameterization
- Store passwords outside Supabase Auth
- Import with wildcards (`from x import *`)
- Introduce new dependencies without justification

## Error Handling

- Use custom exception classes in `app/core/exceptions.py`
- Always return structured error responses from FastAPI endpoints
- Log errors with context (user_id, request_id, operation)
- Wrap external API calls in try/except with retries

## When Adding New Features

1. Create schema in `models/` or `schemas/` first
2. Implement service layer logic in `services/`
3. Add API endpoint in `api/`
4. Write unit tests before integration tests
5. Update relevant documentation

---

@.gemini/architecture.toml
@.gemini/database.toml
@.gemini/agents.toml
@.gemini/frontend.toml
