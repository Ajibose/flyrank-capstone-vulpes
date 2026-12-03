# Vulpes — Design

## 1. Problem
Publishers  that publish content massively always have to match images to the articles they intend to post. Matching by hand could take a lot of time that could have been used to do something more and using keyword matcching won't be able to work well. For example, an article about gray wolf but in the article, it is refered to by its scientific name as canis lupus, a simple keyword match won't be able to effectively match the image to image to the article since there is no keyword match between them. Another approach could be to use a plain AI match, but that also has its downside.  A plain AI match fails differently: it is usually confidently wrong. In my experiments, the vision model reported0.95 confidence on nearly every image, and a fox beat a Shiba Inu by only 0.003 in
similarity which shouldn't be

Vulpes do this differently by understanding what's in each image, matches by meaning, and refuses with a reason when no image is good enough, instead of guessing.

## 2. Non-goal
Vulpes is not designed for large scale. It targets only a small corpus size of about 50 images and compares every candidate directly. Scaling to millions of images is out of scope.

## 3. How it works (layer sketch)
**Part A**
when images comes in, it follows this flow
image registered -> tagging job -> vision model ->  ImageTags (validated)
Vulpes flag if visibility is not clear -> embed image text from vision mode -> store tags + vector

**Part B**
When a post is uploaded -> Text model extract the post subject -> embed the post -> store the embedding

**PartC**
When someone request `which image fits the post`
GET /posts/{id}/images -> ranks all images by similarity
                       -> guard: threshold? same subject? visibility clear?
                       -> ranked suggestions with reasons, OR "no confident match"
                       -> human approves / rejects (review API)

## 4. Tag schema
Every image is tagged by the vision model into one validated object, an `ImageData` (Pydantic modle). The same class is sent to the model as the JSON Schema and used to validate the reply, so the rules dont drift apart.

| Field | Type / rule | Why (evidence) |
|---|---|---|
| `subject` | text: lowercase, singular common name, as specific as the model is sure of | Compared by the guard. Free-text subjects drifted between runs ("Red Fox"/"Fox", "pizza"/"mini pizza") (exp 02, 02b) |
| `category` | one of `animal`, `food`, `landscape`, `vehicle`, `other` | Free text gave 11+ spellings for 2 real categories (exp 02); an enum makes drift impossible (exp 03) |
| `attributes` | list of 3–6 short strings | The prompt-only version returned sometimes a string, sometimes a list (exp 02) |
| `caption` | one sentence, less than or equal 20 words (in the description only) | Embedded for matching. Length isn't enforced by the schema: Gemini ignores string `maxLength`, so validation would reject replies the model was never told to avoid |
| `subject_visibility` | one of `clear`, `partial`, `poor` | The only signal that reacted to a genuinely hard image: night photo `partial` 3/3, all others `clear` (exp 03b) |
| `confidence` | number 0.0–1.0 | Kept for the record, **not used for decisions**: 0.95–1.0 on nearly every image, including the night photo (exp 03, 03b) |

Extra fields are rejected (`extra="forbid"`).

**Enforcement:** the schema is passed with `response_mime_type: application/json` and  `response_json_schema`. With prompt instructions alone, 18/18 replies were wrapped in code fences; with the schema, 0/18 (exp 02b vs 03).

**Validation:** every reply goes through `ImageData model_validate_json`. An invalid reply is never stored. It is retried or flagged

**Low-confidence flag:** an image is flagged for review when `subject_visibility` is not `clear`. This rule was revised after seeing the 03b results (originally `poor` only), so it will be re-checked against the eval set in later(module 5).

## 5. Matching and the mismatch guard

### Ranking
- Each image is represented by its **caption**, embedded with `gemini-embedding-001` (768 dims, `SEMANTIC_SIMILARITY`). Each post is embedded the same way.
- For a post, every tagged image is scored by cosine similarity and sorted, highest first. With about50 images, every image is compared directly.
- Evidence: captions ranked the correct image first for 4/4 answerable posts, including one with no shared keyword ("Vulpes vulpes") (exp 04b).

### Post subject
When a post is created, a background job sends its text to the model with a small schema (`PostSubject`: `subject`, `category`), validated exactly like image tags. The `subject` field uses **the same description and rules** as `ImageData.subject` (lowercase, singular, common name), so post and image subjects come out in the same style. Example: "Vulpes vulpes is moving into our cities…" → `red fox` / `animal`.
Chosen over author-entered subjects because Vulpes exists to remove manual work, and the model maps alternative names to common ones.

### Guard rules
The guard checks the **top 5** ranked candidates in order and returns the first that passes **every** rule. All failed rules are reported, not just the first.

| Rule | Rejects | Reason text | Evidence |
|---|---|---|---|
| Similarity ≥ threshold | weak matches; posts with no suitable image | "Similarity 0.74 is below the threshold 0.77" | No-match post scored 0.740 vs ≥0.801 for correct matches (04b) |
| Same category | e.g. a food photo on an animal post | "Category mismatch: expected animal, detected food" | Category is an enum, so this is an exact comparison (03) |
| Same subject | the wrong animal in the same category | "Subject mismatch: expected red fox, detected gray wolf" | Similarity can't separate them: fox 0.801 vs dog 0.798 (04b); arctic fox 0.909 vs Vulpes vulpes 0.926 (04a) |
| Image not flagged | images whose tags may be wrong | "Image tags uncertain (visibility: partial), needs review" | Night photo `partial` 3/3 (03b) |

DECIDE: how subjects are compared (exact match after lowercasing? something looser for "pizza" vs "mini pizza"?).

**Outcome:** the first passing candidate is suggested, with its score and the rules it passed. If none of the top 5 pass: **"no confident match"**, with the reasons from the best-scoring candidate.

**Forced candidate (Probe 3):** a specific image can be checked against a post. The same rules apply, and the reasons are returned.

**Threshold:** ~0.77 is a placeholder from 5 posts. The real value is set from the eval set in Module 5.

## 6. Data model (PostgreSQL + pgvector)

Every table has `workspace_id` for tenant isolation. Schema changes are applied as migrations.

| Table | Key columns | Constraints / indexes | Why |
|---|---|---|---|
| `workspaces` | id, name | | Tenant isolation |
| `images` | id, workspace_id, file_path, sha256, source_url, photographer | unique (workspace_id, sha256) | The same file can't be registered twice |
| `image_tags` | id, image_id, subject, category, attributes (text[]), caption, subject_visibility, confidence, flagged, model, prompt_version, raw_response (jsonb) | unique (image_id, model, prompt_version); partial index where flagged = true | Re-running tagging can't duplicate or re-bill; fast lookup of flagged images for review |
| `posts` | id, workspace_id, slug, title, body, subject, category | unique (workspace_id, slug) | Subject and category extracted by the model, used by the guard |
| `image_embeddings` | image_id, model, embedding vector(768), source_text_hash | unique (image_id, model) | No duplicate vectors; re-embed only if the text changed |
| `post_embeddings` | post_id, model, embedding vector(768), source_text_hash | unique (post_id, model) | Same, for posts |
| `suggestions` | id, post_id, image_id, rank, similarity, decision, reasons (jsonb), guard_version | index (post_id) | What the guard decided, and why |
| `reviews` | id, suggestion_id, action (approve/reject), note, created_at | unique (suggestion_id) | Human decisions; one per suggestion |
| `ai_calls` | id, workspace_id, operation (tag_image / extract_subject / embed), model, input_tokens, output_tokens, cost_usd, status, created_at | index (workspace_id, created_at) | A cost entry for every AI call (Probe 6); fast "spend today" for the budget guard |
| `jobs`* | id, type, payload, status, attempts, run_after, last_error, idempotency_key | unique (idempotency_key); index on queued jobs | *Only if the job queue lives in Postgres (see Section 8) |

No vector index: with ~50 images, every image is compared directly (see Non-goal).
![alt text](image.png)

## 7. API surface (FastAPI)
All requests are scoped to a workspace (`X-Workspace-Id` header). Slow AI work runs in the background, so those endpoints return `202 Accepted`.

| Method | Path | Purpose | Probe |
|---|---|---|---|
| POST | `/batches/tagging` | Start tagging all untagged images (background) -> 202 + batch id | 1 |
| GET | `/batches/{id}` | Batch progress: done / failed / flagged | 1 |
| GET | `/images?flagged=true` | List images; filter to flagged (low-confidence) ones | 1 |
| GET | `/images/{id}` | One image with its tags and visibility | 1 |
| POST | `/posts` | Create a post; subject extraction + embedding + suggestions run in the background -> 202 | — |
| GET | `/posts/{id}/images` | Ranked suggestions with guard decisions, or "no confident match" with reasons | 2, 4 |
| POST | `/posts/{id}/check` | Force one image (`{"image_id": ...}`) through the guard and return its decision and reasons | 3 |
| GET | `/suggestions/{id}` | Inspect why: score, rules passed or failed, reasons | review |
| POST | `/suggestions/{id}/approve` | Human approves (safe to retry) | review |
| POST | `/suggestions/{id}/reject` | Human rejects (safe to retry) | review |
| GET | `/costs` | Cost log summary: per call, per operation, spend today | 6 |
| GET | `/health` | Is the service up? | — |

a script fetches the ~50 photos from Pexels into data/images/
Images are registered by the seed step, not uploaded through the API. An upload endpoint is out of scope for now

## 8. Background jobs and cost

### Job queue
Celery workers with Redis as the broker.
- The API saves to Postgres first, then queues the task after the commit.
- Images and posts carry a `status` (pending / processed / failed). A periodic sweeper task re-queues rows stuck in `pending`, covering a crash between save and queue. Tasks are idempotent (unique constraints), so re-queueing is safe.
- Redis persistence is enabled (appendonly); `acks_late=True` so a crashed task is redone.
- Progress and failures are read from Postgres (`status` counts), not from Celery, so `GET /batches/{id}` and alerts don't depend on Redis.

### Retries
| Failure | Kind | Action |
|---|---|---|
| 429 rate limit, 500, 503 overloaded | Transient | Retry with exponential backoff (e.g. 2s, 4s, 8s…), max 5 attempts |
| 400, 401, 403, 404 | Permanent | No retry; mark the job failed with the error |
| Reply fails `ImageData` validation | Possibly transient (outputs vary between runs) | Retry up to 2 times, then flag the image |
| Still failing after max attempts | — | Job marked failed; logged at ERROR; shown in `GET /batches/{id}`; the batch continues with other images |

Evidence: a real 503 crashed experiment 03b mid-run; the deliberate 404 failed identically every time.
The SDK has its own retry layer (tenacity, seen in tracebacks). It will be configured or disabled so retries don't multiply, and so every real attempt is logged.

### Rate limits
Calls are paced to stay under the free tier's per-minute limit (from AI Studio): one call every 60 / RPM seconds. A 429 still triggers backoff.

### Idempotency
Re-running a batch only tags images without tags for the current model + prompt version (`unique (image_id, model, prompt_version)`), so a crashed batch can be re-run safely,
without duplicates or double cost.

### Cost tracking and budget guard
- Every AI call (tagging, subject extraction, embedding) writes a row to `ai_calls`: operation, model, input/output tokens (from `usage_metadata`), cost, status.
- Cost is computed from a price table in config at paid-tier rates, even on the free tier, so the numbers stay meaningful.
- Expected cost: ~1,100 input tokens per image (exp 01a), so a 50-image batch is ~55k input tokens.
- Budget guard: before each call, check today's request count and spend against limits in config. If either would be exceeded, the call is refused and the batch stops with a clear error.

## 9. Open questions

| Question | Current assumption | Decided when / how |
|---|---|---|
| Similarity threshold value | ~0.77 (placeholder from 5 posts, exp 04b) | Module 5: set from the eval set |
| Low-confidence flag rule | Flag if visibility ≠ `clear` (revised after 03b, 7 images) | Module 5: check against more ambiguous images |
| What text represents an image for embedding | Caption only | Module 3: compare with subject + attributes + caption (margins were as thin as 0.003) |
| Embedding task type | `SEMANTIC_SIMILARITY` | Module 3/5: compare with `RETRIEVAL_QUERY` / `RETRIEVAL_DOCUMENT` |
| SDK's built-in retries (tenacity) | Unknown defaults | Module 2: read the SDK docs; configure or disable to avoid double retries |
| Free-tier rate limits | ~500 requests/day for Flash-Lite (third-party source) | Module 2: confirm in AI Studio; set pacing and budget limits from it |
| Posts about two subjects ("foxes vs wolves") | Model extracts the main subject | Module 5: include one in the eval set and observe |
| Test posts written by AI may inflate similarity | — | Module 5: eval-set posts written by me |
| Field order effect (confidence rose when visibility came first, 03b) | Observation only | Watch in Module 5; doesn't affect decisions, since confidence isn't used |
| Image upload endpoint | Out of scope; images come from the seed step | After the core works, if time allows |
