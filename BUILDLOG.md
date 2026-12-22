# Build log

An honest record of AI usage in this project: where AI helped, where it was
wrong, and what I changed. Every entry is written at the time, not afterwards.

## AI tools used
- Claude: mentoring, concept explanations, design review
- claude code: code drafting

## My workflow (every build step)
1. Spec/tests: written by me BEFORE any AI code
2. AI-generated: I note which parts AI wrote
3. Prediction: what I expected vs what actually happened
4. Critique: what I asked AI to attack, what it found, what I kept
5. BUILDLOG: an entry for the step (below)
6. Commit: small, with a conventional message

## Entry template
```
## <date> · <task>
Asked:    <what I asked AI, summarised>
Got:      <what it produced>
Wrong:    <errors, outdated info, bad assumptions; or "nothing">
Changed:  <what I edited or rewrote>
Verified: <how I checked: test, docs, running it>
```
---

## Entries
## 2026-12-03 · Adversarial review of DESIGN.md (the guard)
Asked:    Asked Claude Code to find false rejects and false accepts for the guard (Section 5). No edits, no fixes.
Got:      10 false rejects (R1–R10) and 16 false accepts (A1–A16).
Wrong:    Some cases were labelled "measured" although post-subject extraction has never been run; it corrected this itself. Several cases are hypothetical (R6, R10, A11–A14, A16).
Changed:  
1. Two-level subjects (subject + subject_group) and a new subject-match rule -> fixes R1–R4, still rejects arctic fox.
2. Flagged images become "needs review" instead of rejected → R5, R6, A16.
3. Guard checks all candidates above the threshold, not only the top 5 → R9.
4. Non-goal: subject-level correctness only → covers R8, A8–A13.
5. Probe 3 note: the rejection comes from the subject rule.
6. R7, R10, A14, A15 → open questions / eval cases.
Verified: Walked each case through the rules by hand, and checked the measured numbers against the 04a/04b results>

## 2026-12-22 . app skeleton, settings and health endpoint
Asked:  Claude code to generarte the  app/ package layout, a pydantic-settings config, a FastAPI app with GET /health and test that the API key never shows up when settings are outputted

Got:    the /app folders, config.py with LRU cached function to get the settings object, the /health endpoint,and two tests: one that checks if a fake key (FAKE_KEY) is in str() and repr() output and another that checks missing key

Wrong:  Nothing in the generated code itself was wrong. But running `uv run pytest` from the repo root also picked up one of my experiment files that ended with `_test.py` which makes it run a real LLM call on every test run

Changed:    added `testpaths=["tests"]` to `pyproject.toml` so pytest only only looks in the tests/ directory

Verified:   Ran `pytest -s experiments/00_smoke_test.py` and the model's reply printed during collection, confirming a real call. Then ran pytest with .env temporarily moved away: both test passed with no API call with test time going from 7.29s to 0.11s