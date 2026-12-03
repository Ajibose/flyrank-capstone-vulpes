# Vulpes 🦊

**AI image matching that knows a fox from a wolf.**

Vulpes is a backend that understands what is in an image library, matches each article to the right image by *meaning*, and, when no image is good enough, **refuses with a reason instead of guessing**.

> Built as my capstone for the FlyRank Backend AI Engineering internship.
> **Status:** experiments and design complete; backend in progress. See the [Roadmap](#roadmap).

---

## Why this is hard

Publishers that produce content at scale need an image for every article.

- **Keyword matching fails** when the words differ. An article about *Canis lupus* never matches an image tagged "gray wolf".
- **Plain AI matching is confidently wrong.** In my experiments, the vision model reported **0.95+ confidence on nearly every image**, including a dark night photo, and a fox beat a Shiba Inu by only **0.003** in similarity.
- **A wrong match is worse than no match.** A wolf on a red-fox article is embarrassing and erodes trust.

So the core of Vulpes is not finding a match. It is a **mismatch guard** that decides whether the best match is actually good enough.

---

## How it works

```mermaid
flowchart LR
    subgraph BG["Background jobs (Celery + Redis)"]
        I[Image] --> V["Vision model<br/>schema-validated tags"]
        V --> EI[Embed caption]
        P[Post] --> X[Extract post subject]
        X --> EP[Embed post]
    end
    EI --> DB[("Postgres + pgvector")]
    EP --> DB
    Q["GET /posts/{id}/images"] --> R[Rank by cosine similarity]
    DB --> R
    R --> G{Mismatch guard}
    G -->|passes| M[Suggestion]
    G -->|flagged image| NR[Needs review]
    G -->|nothing passes| N["No confident match + reasons"]
    M --> H[Human review API]
    NR --> H
```

Slow, costly AI work (tagging, subject extraction, embedding) runs in background jobs. Answering "which image fits this post?" only compares stored vectors, so no request waits on a model.

### The mismatch guard

Every candidate above the similarity threshold is checked, in rank order:

| Rule | Rejects | Example reason |
|---|---|---|
| Similarity ≥ threshold | weak matches; posts with no suitable image | "Similarity 0.74 is below the threshold 0.77" |
| Same category | a food photo on an animal post | "Category mismatch: expected animal, detected food" |
| Subject match (two levels: `red fox` / `fox`) | a different animal, or a different species in the same group | "Subject mismatch: expected red fox, detected gray wolf" |
| Image visibility | not a rejection: unclear images are routed to a human | "Needs review: subject visibility is partial" |

Full design: [DESIGN.md](DESIGN.md).

---

## What the experiments showed

Before building, I tested how the models actually behave. Every design decision traces back to a measurement. The full log, with predictions, raw results and verdicts, is in [experiments/README.md](experiments/README.md).

| # | Question | Finding | Decision |
|---|---|---|---|
| 01 | What does an image cost? | ~1,080–1,107 input tokens per image, from 204×204 to 6000×4000. The documented tile formula did not apply to this model | Budget ~1,100 tokens/image; resizing doesn't save tokens |
| 02 | Does asking for JSON work? | 0/18 replies machine-readable (all wrapped in code fences); 11+ spellings for 2 categories | Don't rely on prompts for structure |
| 02b | Does a careful prompt fix it? | 18/18 parsed, but only because a fallback stripped the fences. The "JSON only" instruction was ignored 18/18 | Measure raw output: fallbacks hide failures |
| 03 | Does an enforced schema fix it? | 18/18 valid, 0/18 fences, categories from a fixed list | Schema-enforced output + Pydantic validation |
| 03b | Is the model's confidence meaningful? | 0.95–1.0 on nearly every image, including a night photo. A `subject_visibility` field rated the night photo `partial` in 3/3 runs | Confidence is not used for decisions; visibility flags images for review |
| 04a | Do embeddings understand synonyms? | "red fox" ↔ "Vulpes vulpes" 0.926, but ↔ "arctic fox" 0.909, and even "pizza" scored 0.778 | Scores are compressed: thresholds must come from eval data, and similarity alone can't separate close species |
| 04b | Does the right image rank first? | 4/4 correct. A post with no shared keyword won by 0.003; a no-match post's best score was 0.740 vs ≥ 0.801 for real matches | Rank by similarity; a subject check and a threshold decide |

**Design review.** An adversarial AI review of the guard found 10 false-reject and 16 false-accept scenarios. It led to two-level subjects, a "needs review" outcome, and checking every candidate above the threshold (see [BUILDLOG.md](BUILDLOG.md)).

---

## Tech stack

- **Python 3.12**, managed with **uv**
- **Gemini 3.5 Flash-Lite**: vision, with schema-enforced structured output
- **gemini-embedding-001**: 768-dimension text embeddings
- **Pydantic v2**: one schema both sent to the model and used to validate its reply
- **FastAPI · PostgreSQL + pgvector · Celery + Redis · Docker Compose** *(planned)*

---

## Roadmap

| Module | Scope | Status |
|---|---|---|
| 1 | Model-behaviour experiments + design document | Done |
| 2 | Batch tagging job (Celery), retries, cost log, budget guard | Next |
| 3 | Embeddings + similarity ranking | Pending |
| 4 | Mismatch guard | Pending |
| 5 | Labelled eval set + top-1 precision | Pending |
| 6 | Review API, `docker compose up` + seed instructions | Pending |

---

## Repository layout

```
DESIGN.md        One-page design: problem, schema, guard, data model, API
EVIDENCE.md      Proof for every requirement, filled in as it is built
BUILDLOG.md      How AI was used: where it helped, where it was wrong, what I changed
experiments/     Model-behaviour experiments, saved raw results, findings log
AGENTS.md        Rules for AI coding tools working in this repo
```

---

## Running the experiments

You need Python 3.12, [uv](https://docs.astral.sh/uv/), and a free Gemini API key from Google AI Studio (no credit card).

```bash
git clone https://github.com/<your-username>/flyrank-capstone-vulpes.git
cd flyrank-capstone-vulpes
uv sync
cp .env.example .env        # then add your GEMINI_API_KEY
uv run python experiments/03b_schema_json.py
```

The test images are not committed (size and licence). Download them into `experiments/images/` from the links in [experiments/README.md](experiments/README.md).

Run and seed instructions for the full system (`docker compose up`) will be added as the backend is built.

---

## Limitations

- **Small evidence so far:** 7 test images and 5 test posts. Thresholds are placeholders until the labelled eval set exists (Module 5).
- **AI-written test posts:** the posts in experiment 04b were generated, and may score higher against AI-written captions than real articles would. Eval-set posts will be written by hand.
- **One main subject per image and post.** Vulpes does not judge whether the setting, number, colour or tone of an image fits the post (see the non-goal in DESIGN.md).
- **Free tier:** rate-limited, and Google may use free-tier data to improve its products. Fine for public stock photos, not for private data.
- **The low-confidence rule** (flag when visibility isn't `clear`) was chosen on 7 images and will be re-checked on the eval set.

---

## AI-assisted development

Built with Claude Code as a coding assistant and Claude as a mentor. The repo's rules ([AGENTS.md](AGENTS.md)) reserve the core logic for me: the tag schema, cosine similarity, guard rules, retry logic and eval metric. AI contributions to code and design, including where they were wrong, are recorded in [BUILDLOG.md](BUILDLOG.md).

---

## Credits

Test photos from [Pexels](https://www.pexels.com). Photographers are credited in [experiments/README.md](experiments/README.md).

## License
MIT