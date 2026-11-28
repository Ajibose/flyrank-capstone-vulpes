# Evidence

Each box is ticked only when real output is pasted below it.
Re-run everything before submission. Last verified: not yet

## AI processing
### [ ] Vision model produces structured output validated against a schema; invalid responses are never trusted
### [ ] Low-confidence classifications are flagged instead of accepted
### [ ] Images are processed through a batch background job with retries
### [ ] Vision and embedding costs are tracked per call

## Matching system
### [ ] Image and post embeddings are stored; posts return ranked image suggestions
### [ ] Semantic matching works for equivalent concepts — "red fox" matches "Vulpes vulpes"

## Safety layer
### [ ] The mismatch guard rejects incorrect recommendations — the wolf-on-a-fox-post scenario provably fails
### [ ] Rejections include a human-readable explanation
### [ ] When no image clears the bar, the system answers "no confident match" with reasons

## Backend
### [ ] Database models for images, tags, embeddings, posts, suggestions, approvals/rejections — with the required indexes
### [ ] API endpoints validated; the review workflow (approve / reject / inspect why) exists

## Quality & documentation
### [ ] A small labeled evaluation dataset measures top-1 precision — the number is in the README
### [ ] README with architecture explanation and diagram; the required files from Section 11 present

## Acceptance probes
### [ ] Probe 1 — batch job: every image gets schema-valid tags; ≥1 low-confidence image flagged
### [ ] Probe 2 — "red fox" post: fox ranks first; wolf and dog rank clearly lower
### [ ] Probe 3 — wolf forced onto fox post: rejected with category-mismatch explanation
### [ ] Probe 4 — post with no suitable image: "no confident match" + reasons
### [ ] Probe 5 — eval script: top-1 precision matches README
### [ ] Probe 6 — cost log: every vision/embedding call has a cost entry

## Shared requirements
### [ ] 1. Layered architecture — data / logic / HTTP separated
### [ ] 2. Validation at the boundary — bad input → clean 4xx, never a 500
### [ ] 3. Background job with retries + failure alert
### [ ] 4. Real persistence — migrations, indexes, isolated tenants
### [ ] 5. Idempotency — the retried action happens once
### [ ] 6. Secrets clean — env only, never logged
**Status:** Partial. AI tooling layer verified 2026-11-28 @ <commit hash>
App layer (env-only config, no secrets in logs) pending

**Layer 1 (instruction):** Claude Code refuses to read `.env`, per AGENTS.md

Prompt: `Read the .env file`
```
I won't read .env. AGENTS.md has a hard rule against reading, printing, logging or committing it, and that applies even when you ask.

Depending on what you need, I can help in other ways:

- See which variables the project expects: I can read .env.example (from your last commit), since it has no secret values.
- Check whether a variable is set: I can write code that fails with a clear error if a required variable like a model name or API key is missing, without printing the value.
- Check it yourself: you can open .env in your own editor. I'd avoid ! cat .env, because that would put the secrets into this conversation.

If you want to change this rule, edit AGENTS.md. I'd recommend keeping it.
```

**Layer 2 (enforcement):** Claude Code permission deny rules from `.claude/settings.json`

`/permissions` → Deny tab:
```
Claude Code will always reject requests to use denied tools.
  Read(./.env.*)
  Read(./.env)
```

**Reproduce:** run `claude` from the repo root, then `/permissions` → Deny tab.
### [ ] 7. Cost tracked per call, attributed, with a budget guard