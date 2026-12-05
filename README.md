# Agent Deployment Factory 🏭

**Give me a messy client folder. I'll hand you back a deployed AI agent in about 3 seconds.**

No chatbot demo. No single PDF Q&A. This is a factory: it reads a new client's docs and table, works out what business it is, builds a RAG agent for that client, writes its own test questions, tests itself, and only deploys if it passes.

If it fails the test, it tries once more. If it fails again, it says **NOT DEPLOYED** and stops. It never ships a broken agent.

[![CI](https://github.com/Lifewitdata/agent-deployment-factory/actions/workflows/ci.yml/badge.svg)](https://github.com/Lifewitdata/agent-deployment-factory/actions)
![Tests](https://img.shields.io/badge/tests-34%20passed-brightgreen)
![Python](https://img.shields.io/badge/python-3.12-blue)
![LangGraph](https://img.shields.io/badge/LangGraph-agentic%20workflow-orange)
![LlamaIndex](https://img.shields.io/badge/LlamaIndex-RAG-purple)
![FastAPI](https://img.shields.io/badge/FastAPI-secure%20API-teal)

> Built for a Forward Deployed AI Engineer role. This is a portfolio project, not client work and not employment at any company.

---

## Try it in 30 seconds

```bash
python -m venv .venv
# Windows:
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python run_factory.py --pack data/bluebird-travel

# Mac / Linux:
.venv/bin/pip install -r requirements.txt
.venv/bin/python run_factory.py --pack data/bluebird-travel
```

You will see this:

```
Client: bluebird-travel  |  domain: travel
Docs: 4 files, 17254 characters
Chunks indexed: 13
Eval: 8 questions, faithfulness 1.0, relevance 0.5729, gate passed: True
Deployed: True
Report: deployments/bluebird-travel/report.md
```

Then run the API:

```bash
# Windows PowerShell:
$env:FACTORY_API_KEY="demo-key-123"
$env:CLIENT_PACK="data/bluebird-travel"
.\.venv\Scripts\uvicorn app.main:app --port 8000

# Mac / Linux:
FACTORY_API_KEY=demo-key-123 CLIENT_PACK=data/bluebird-travel \
  .venv/bin/uvicorn app.main:app --port 8000
```

Open http://127.0.0.1:8000/docs in your browser.

`GET /health` returns:
```json
{"status": "ok", "client": "bluebird-travel", "domain": "travel", "docs_indexed": 4, "chunks": 13}
```

`POST /ask` without a key returns **401**. With `X-API-Key: demo-key-123` it returns **200**, with an answer and a citation from `03-foreign-travel-insurance.md`.

---

## How it works

```
messy client folder (docs + table)
        |
        v
  1. DISCOVER  read the files, find the domain, topics, gaps
        |
        v
  2. PLAN  write the build plan for this client
        |
        v
  3. BUILD INDEX  LlamaIndex over the docs
        |
        v
  4. BUILD TOOLS  lookup tool + structured ticket tool
        |
        v
  5. GENERATE EVAL  2 golden questions per doc, from the docs
        |
        v
  6. TEST  local judge scores faithfulness + relevance
        |              |
        |  pass        |  fail -> rebuild once, then stop
        v              v
  7. DEPLOY  write the report, hand you a secure FastAPI
```

Steps 1-7 are a real LangGraph graph in `factory/graph.py`. Not a diagram, real code that loops back on failure.

---

## It works for a new client, not just one dataset

Most RAG projects prove one dataset. This one proves two very different clients, with real public data:

|  | ✈️ Bluebird Travel | 📚 Harbour Library |
|---|---|---|
| **What it is** | European travel agency (demo) | Public library (demo) |
| **Docs** | 4 real GOV.UK guidance pages | 4 real Wikipedia articles |
| **Doc text** | 17,254 characters | 24,314 characters |
| **Table** | airports.csv, 7,698 rows (OpenFlights) | books.csv, 10,000 rows (Goodbooks-10k) |
| **Domain found** | travel | library |

Every file names its source. See `data/*/SOURCES.md` for the URLs. Download them again with `python scripts/fetch_packs.py`.

No old project data is used here.

---

## Verified numbers — all from real runs

| Check | Bluebird Travel | Harbour Library |
|---|---:|---:|
| Docs found | 4 | 4 |
| Chunks indexed | 13 | 16 |
| Eval questions | 8 | 8 |
| Mean faithfulness (floor 0.60) | **1.0** | **1.0** |
| Mean relevance | 0.5729 | 0.8125 |
| Eval gate | passed | passed |
| Tool smoke test | passed | passed |
| Deployed | yes | yes |
| Factory run time | ~3 sec | ~3 sec |

More real runs:
- **Tests: 34 passed, 0 failed** — `pytest tests/ -q`
- **Live API:** `/health` ok, `/ask` no key = 401, wrong key = 401, right key = 200 with citation. `/ask` with `create_ticket` made ticket `T-bluebird-travel-001`.
- **Tools:** `LHR` → London Heathrow Airport, `London` → London airports, `Hunger Games` → the book, `zzzz-no-such-book` → clear "No match", no crash.
- **Gate failure, tested for real:** floor raised to 1.01 → eval ran twice, exit 1, report said NOT DEPLOYED. Floor restored → deployed again.
- **Run on Windows too:** both packs were run on a Windows machine in PowerShell, `/health` and `/ask` both worked there, same numbers as above.

---

## What this proves for a Forward Deployed role

| The job asks for | This project shows it |
|---|---|
| LLMs, agentic workflows | LangGraph workflow with plan, build, eval, loop-back, deploy |
| RAG, strong retrieval | LlamaIndex, citations on every answer |
| Tool calling, structured outputs | Lookup + ticket tools, Pydantic models, JSON answers |
| Error handling | Retries, fallback, safe errors, no crash on bad input |
| LangChain, LangGraph, LlamaIndex | LangGraph + LlamaIndex, in real code |
| Secure API design | API-key auth, Pydantic validation, rate limit 30/min, 401 / 429 |
| Docker, CI/CD, Git | Dockerfile, docker-compose, GitHub Actions CI — **CI passed** |
| Own delivery end-to-end | Discovery → deployment report, in one run |

---

## Add a new client in 5 steps

1. Make `data/<client-name>/` with `docs/` and `tables/` inside
2. Put the client's help docs in `docs/` as `.md` or `.txt`
3. Put one table in `tables/` as `.csv`
4. Add `SOURCES.md` with where every file came from, URL + row count
5. Run `python run_factory.py --pack data/<client-name>`

No code change needed. The factory detects the domain, builds the index and tools, and writes `deployments/<client-name>/report.md`.

---

## What's inside

| Path | What it does |
|---|---|
| `factory/discovery.py` | Reads a client folder, finds domain, topics, gaps |
| `factory/embeddings.py` | Local word-hash embedding for LlamaIndex, no API key |
| `factory/rag.py` | LlamaIndex index, retrieval, answers with citations |
| `factory/tools.py` | Lookup + ticket tools, retries, safe errors |
| `factory/eval.py` | Golden questions, local judge, 0.60 faithfulness gate |
| `factory/graph.py` | LangGraph workflow |
| `factory/deploy.py` | Writes the deployment report |
| `factory/models.py` | Pydantic models |
| `app/main.py` | Secure FastAPI: API key, validation, rate limit |
| `run_factory.py` | Command line entry point |
| `scripts/fetch_packs.py` | Downloads both demo packs from real public sources |
| `tests/` | 34 pytest tests |
| `Dockerfile`, `docker-compose.yml` | Container build and run |
| `.github/workflows/ci.yml` | CI: tests, both factory runs, Docker build |
| `GUIDE.md` | Step-by-step build guide for a beginner in VS Code |
| `bullets.md` | STAR + resume bullets, verified numbers only |

---

## Honest limits — read this before you show it to anyone

- **CI has passed, live.** The CI file runs on every push. It ran on the first push and passed: [Run 47555280073, 2026-12-05 18:42 UTC, success](https://github.com/Lifewitdata/agent-deployment-factory/actions/runs/47555280073).
- **Docker is blocked in the builder VM only, not in this project.** The Dockerfile is valid, base image `python:3.12-slim` (119 MB) pulls fine. The VM that built this project blocks containers from creating network/mount namespaces, so `docker build` stops at the first RUN step there. Run `docker build -t agent-deployment-factory .` on your own machine, or let CI build it — CI is set up to do that.
- **The embedding is local, not a hosted model.** It hashes words into a 256-number vector and ranks by word overlap. Good enough for small demo packs, runs offline. In a real deployment you would swap this one class for a hosted embedding model. Nothing else changes.
- **The answerer is extractive, not a generative LLM call.** Answers are sentences taken from the retrieved chunks, with citations. That is why faithfulness is 1.0. A generative LLM step would go on top of the same retrieval.
- **The judge is local, not an LLM judge.** Faithfulness is the share of answer sentences backed by the retrieved text, relevance is word overlap with the question. Deterministic and re-runnable, not the same as a human or LLM judge.
- **No real client, no production deployment.** Bluebird Travel and Harbour Library are demo names for public data. Nothing here is client work or employment.
