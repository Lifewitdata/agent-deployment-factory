# Agent Deployment Factory

A factory that builds a production AI agent for a new client, from that
client's own messy folder, and deploys it as a secure API.

Give it a folder with help docs and a table. It reads the folder, works
out what kind of business it is, builds a RAG index over the docs, adds
two tools, writes its own eval questions, tests itself, and only deploys
if the eval gate passes. Then it hands you a working FastAPI you can call.

This is a portfolio project for a Forward Deployed AI Engineer role. It
is not client work and it is not employment at any company.

## How it works

```
client folder (docs + table)
        |
        v
  1. DISCOVER   read the files, detect the domain, list topics and gaps
        |
        v
  2. PLAN       write the build plan for this client
        |
        v
  3. BUILD INDEX  LlamaIndex over the docs (local hash embedding, no API key)
        |
        v
  4. BUILD TOOLS  lookup tool over the client's table
                  + structured ticket tool
        |
        v
  5. GENERATE EVAL  2 golden questions per doc, written from the docs
        |
        v
  6. TEST EVAL  local grounded judge scores faithfulness and relevance
        |              |
        |  pass        |  fail (once: rebuild with wider retrieval)
        v              v
  7. DEPLOY     write the deployment report
        |
        v
  FastAPI: POST /ask with an API key, GET /health, POST /ticket
```

The workflow in steps 1 to 7 is a real LangGraph graph
(`factory/graph.py`). If the eval fails twice, the factory stops and
marks the build NOT DEPLOYED. It never ships a build that failed the gate.

## The two demo clients

The factory is proven on two different real client packs, not one
dataset. Both packs were downloaded with `python scripts/fetch_packs.py`
and every file names its source. See `data/*/SOURCES.md` for the URLs.

| | Bluebird Travel | Harbour Library |
|---|---|---|
| What it is | European travel agency (demo) | Public library / bookshop (demo) |
| Docs | 4 real GOV.UK guidance pages | 4 real Wikipedia articles |
| Doc text | 17,254 characters | 24,314 characters |
| Table | airports.csv, 7,698 rows (OpenFlights) | books.csv, 10,000 rows (Goodbooks-10k) |
| Domain found | travel | library |

No old project data is used here. The e-commerce policy docs and the
Banking77 intents from earlier projects are not in these packs.

## Verified numbers

Every number below comes from a real run in this project, not from a
plan. Runs were repeated and gave the same numbers each time.

| Check | Bluebird Travel | Harbour Library |
|---|---|---|
| Docs found | 4 | 4 |
| Chunks indexed | 13 | 16 |
| Eval questions (2 per doc) | 8 | 8 |
| Mean faithfulness (floor 0.60) | 1.0 | 1.0 |
| Mean relevance | 0.5729 | 0.8125 |
| Eval gate | passed | passed |
| Tool smoke test | passed | passed |
| Deployed | yes | yes |
| Factory run time | about 3 seconds | about 3 seconds |

Other runs, all real:
- Tests: **33 passed, 0 failed** (`python -m pytest tests/ -q`, about 6 seconds).
- Live API test with uvicorn: `GET /health` returned ok with 4 docs and
  13 chunks; `POST /ask` without a key returned 401; with the right key
  it returned 200 with an answer and a citation from
  `03-foreign-travel-insurance.md`; `POST /ask` with `create_ticket`
  made ticket `T-bluebird-travel-001`.
- Tool checks: lookup "LHR" returned London Heathrow Airport;
  lookup "London" returned London airports; lookup "Hunger Games"
  returned the book; lookup "zzzz-no-such-book" returned a clear
  "No match" note instead of crashing.
- Docker: the base image `python:3.12-slim` (119 MB) pulls fine and the
  build runs through the COPY steps. The build stops at the first RUN
  step in this VM only, because this VM blocks containers from creating
  network and mount namespaces ("operation not permitted"). The full
  `docker build` is in the CI workflow, which runs on GitHub Actions
  where containers can run. See Limits below.

## How to run it

Three commands, from the project folder:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python run_factory.py --pack data/bluebird-travel
```

That prints the brief, the eval scores and the report path
(`deployments/bluebird-travel/report.md`). Use
`data/harbour-library` for the second client.

Run the API:

```bash
FACTORY_API_KEY=demo-key-123 CLIENT_PACK=data/bluebird-travel \
  .venv/bin/uvicorn app.main:app --port 8000
```

Then:

```bash
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/ask \
  -H "X-API-Key: demo-key-123" -H "Content-Type: application/json" \
  -d '{"question": "What does the document say about travel insurance?"}'
```

Run the tests:

```bash
.venv/bin/python -m pytest tests/ -q
```

Build the Docker image (needs a machine where containers can run):

```bash
docker build -t agent-deployment-factory .
docker run -p 8000:8000 -e FACTORY_API_KEY=demo-key-123 agent-deployment-factory
```

## How to add a new client pack

1. Make a folder `data/<client-name>/` with `docs/` and `tables/` inside it.
2. Put the client's help docs in `docs/` as `.md` or `.txt` files.
3. Put one structured table in `tables/` as a `.csv` file.
4. Add a `SOURCES.md` in the pack folder that lists where every file
   came from, with the URL and the row count.
5. Run `.venv/bin/python run_factory.py --pack data/<client-name>`.

The factory detects the domain from the words in the docs, builds the
index and the tools, and writes the report to
`deployments/<client-name>/report.md`. You do not change any code to
add a client.

## What is in the project

| Path | What it is |
|---|---|
| `factory/discovery.py` | Reads a client folder, detects the domain, lists topics and gaps |
| `factory/embeddings.py` | Local word-hash embedding for LlamaIndex (no API key, no download) |
| `factory/rag.py` | LlamaIndex index, retrieval, extractive answers with citations |
| `factory/tools.py` | Lookup tool and structured ticket tool, with retries and safe errors |
| `factory/eval.py` | Golden questions, local grounded judge, the 0.60 faithfulness gate |
| `factory/graph.py` | The LangGraph workflow: discover, plan, build, eval, deploy, loop back |
| `factory/deploy.py` | Writes the deployment report |
| `factory/models.py` | The Pydantic models everything shares |
| `app/main.py` | Secure FastAPI: API key auth, validation, rate limit, safe errors |
| `run_factory.py` | Command line entry point |
| `scripts/fetch_packs.py` | Downloads the two demo packs from their real public sources |
| `data/bluebird-travel/` | Demo client pack A (GOV.UK docs + OpenFlights airports) |
| `data/harbour-library/` | Demo client pack B (Wikipedia docs + Goodbooks-10k books) |
| `tests/` | 33 pytest tests: discovery, RAG, tools, eval, graph, API |
| `Dockerfile`, `docker-compose.yml` | Container build and run |
| `.github/workflows/ci.yml` | CI: tests, both factory runs, Docker build |
| `GUIDE.md` | Step-by-step build guide for a beginner in VS Code |
| `bullets.md` | STAR and resume bullets using only the verified numbers above |

## Honest limits

Read this before you show the project to anyone:

- **The embedding is local, not a hosted model.** `HashEmbedding` hashes
  words into a 256-number vector. It ranks by word overlap, which is
  good enough for small demo packs and makes the whole project run
  offline. In a real deployment you would swap this one class for a
  hosted embedding model. Nothing else changes.
- **The answerer is extractive, not a generative LLM call.** Answers are
  sentences taken from the retrieved chunks, with citations. That is why
  faithfulness is 1.0: every answer sentence comes from a source chunk.
  It also means an off-topic question can still get a weak answer when
  one word overlaps, and the fallback only triggers when no sentence
  shares a word with the question. A generative LLM step would be added
  on top of the same retrieval.
- **The judge is local, not an LLM judge.** Faithfulness is the share of
  answer sentences backed by the retrieved text; relevance is word
  overlap with the question. It is deterministic and re-runnable, and it
  is not the same as a human or LLM judge.
- **No live CI run here.** The CI file is real and runs on every push to
  GitHub, but it has not run yet because this project has not been
  pushed to GitHub.
- **Docker build is blocked in this VM.** The Dockerfile is valid and
  the base image pulls, but this VM does not allow containers to create
  network or mount namespaces, so `docker build` stops at the first RUN
  step and `docker run` cannot start. The full build is in CI.
- **No real client, no production deployment.** Bluebird Travel and
  Harbour Library are demo names for public data. Nothing here is
  client work or employment.
