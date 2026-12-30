# AGENTS.md

## Project
Vulpes: a backend that tags images with a vision model, matches them to blog
posts via embeddings, and rejects wrong matches with a mismatch guard.
This is a learning project. Correctness and explainability beat speed

## Stack
- Python 3.12, managed with uv (never pip install directly)
- FastAPI + Pydantic v2
- Gemini via `google-genai` (import: `from google import genai`).
  NEVER use the old `google.generativeai` package.
- Model names come from environment variables, never hard-coded
- PostgreSQL + pgvector (Docker), API on port 3000
- Database code is sync SQLAlchemy 2.1: Session, never AsyncSession
- API endpoints that use the database, Gemini, or any other sync library are plain def, never async def (FastAPI runs def endpoints in a thread pool)

## Commands
- Add a dependency: `uv add <pkg>` (you should ask me first)
- Run a script: `uv run python <file>`
- Run tests: `uv run pytest`

## Hard rules
- Never read, print, log, or commit `.env` or any secret
- Never edit or delete tests just to make them pass. If a test seems wrong, you must tell me
- Only touch the files named in the task. One function or file per change
- Never add a dependency without asking
- Never write output into EVIDENCE.md. It must be real command output I paste
- Never choose versions of Docker images or dependencies yourself. Use the versions I give in the task. If none are given, stop and ask me before picking one.

## How I work (learning mode)
- I write these myself: the tag schema, cosine similarity, the mismatch
  guard rules, retry/idempotency logic, and the eval metric.
  Review them if asked, but don't write them unless I explicitly ask.
- After writing code, explain every non-obvious line and list your assumptions
- When I ask for options, give trade-offs and don't recommend one
- Prefer simple, explainable code over clever code

## Known traps
- pgvector `<=>` returns cosine DISTANCE; similarity = 1 - distance
- Embeddings truncated below full size must be normalized before cosine