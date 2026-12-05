# Build guide - Agent Deployment Factory

A step-by-step guide for a beginner in VS Code. Do one step, check it,
then move to the next. Do not skip the checks: each check is how you
know the step worked.

## Step 0 - What you need

**Do:** Check you have Python 3.12, VS Code, and Git on your machine.
Open a terminal in VS Code and run:

```bash
python --version
git --version
```

On Windows, `python` may need to be `py`. Use whichever one prints a version.

**Check:** Python prints 3.12.something. Git prints a version number.

**Success looks like:** `Python 3.12.x` and `git version 2.x`.

Docker is optional for now. You need Docker Desktop only for Step 14.
If you do not have it, skip Step 14 and come back to it later.

## Step 1 - Open the project in VS Code

**Do:** Copy this project folder to your machine, then in VS Code go to
File, Open Folder, and pick `agent-deployment-factory`.

**Check:** The left sidebar shows `factory/`, `app/`, `data/`, `tests/`,
`README.md`, and `run_factory.py`.

**Success looks like:** You can open `README.md` and read it in VS Code.

## Step 2 - Make a virtual environment

**Do:** In the VS Code terminal, in the project folder, run:

```bash
python -m venv .venv
```

On Windows, activate it:

```bash
.venv\Scripts\activate
```

On Mac or Linux:

```bash
source .venv/bin/activate
```

**Check:** Your terminal prompt now starts with `(.venv)`.

**Success looks like:** The prompt shows `(.venv)` and the folder has a
new `.venv` folder in it.

## Step 3 - Install the requirements

**Do:** With the virtual environment active, run:

```bash
pip install -r requirements.txt
```

This takes a few minutes the first time. It installs LangGraph,
LlamaIndex, FastAPI, Pydantic, and pytest, all pinned to fixed versions.

**Check:** Run:

```bash
python -c "import langgraph, llama_index.core, fastapi; print('ok')"
```

**Success looks like:** It prints `ok` and no error.

## Step 4 - Look at the demo client packs

**Do:** Open `data/bluebird-travel/` and `data/harbour-library/`.
Each one has `docs/`, `tables/`, and a `SOURCES.md` file.

**Check:** Open `data/bluebird-travel/SOURCES.md`. Every file in the
pack names the real public URL it came from. Open one doc and read the
first lines: it starts with a `Source:` line.

**Success looks like:** You can say where every file came from.
Bluebird Travel has 4 GOV.UK docs and an airports table with 7,698 rows.
Harbour Library has 4 Wikipedia docs and a books table with 10,000 rows.

If you ever want fresh copies, run `python scripts/fetch_packs.py`.
It downloads the same real sources again.

## Step 5 - Run discovery on one pack

**Do:** Run:

```bash
python -c "from factory.discovery import discover; b = discover('data/bluebird-travel'); print(b)"
```

**Check:** The output says `domain='travel'`, 4 doc files, and a table
named `airports` with 7,698 rows.

**Success looks like:** The factory worked out the domain from the words
in the docs, without you telling it. Try the same command with
`data/harbour-library` and check it says `domain='library'`.

## Step 6 - Run the factory on Bluebird Travel

**Do:** Run:

```bash
python run_factory.py --pack data/bluebird-travel
```

**Check:** The output ends with `Deployed: True` and a report path.
Open `deployments/bluebird-travel/report.md` and read it.

**Success looks like:**

```
Client: bluebird-travel  |  domain: travel
Docs: 4 files, 17254 characters
Chunks indexed: 13
Eval: 8 questions, faithfulness 1.0, relevance 0.5729, gate passed: True
Deployed: True
```

The run takes about 3 seconds.

## Step 7 - Run the factory on Harbour Library

**Do:** Run:

```bash
python run_factory.py --pack data/harbour-library
```

**Check:** Compare the two reports. The numbers are different because
the packs are different: 16 chunks, faithfulness 1.0, relevance 0.8125.

**Success looks like:** The same code, with no changes, built a second
client agent. That is the whole point of a factory: new client, same
steps, new report.

## Step 8 - Ask the built agent

**Do:** Start the API. In one terminal, run:

```bash
FACTORY_API_KEY=demo-key-123 CLIENT_PACK=data/bluebird-travel uvicorn app.main:app --port 8000
```

On Windows, set the two values first with `set` in Command Prompt or
`$env:` in PowerShell, then run uvicorn.

In a second terminal, run:

```bash
curl http://127.0.0.1:8000/health
```

**Check:** Health returns `{"status": "ok", "client": "bluebird-travel",
"docs_indexed": 4, "chunks": 13}`.

**Success looks like:** The API is up and it knows which client it serves.

## Step 9 - Try the security: no key, wrong key, right key

**Do:** Run these three calls, one at a time:

```bash
curl -X POST http://127.0.0.1:8000/ask -H "Content-Type: application/json" -d "{\"question\": \"What is travel insurance?\"}"
curl -X POST http://127.0.0.1:8000/ask -H "X-API-Key: wrong-key" -H "Content-Type: application/json" -d "{\"question\": \"What is travel insurance?\"}"
curl -X POST http://127.0.0.1:8000/ask -H "X-API-Key: demo-key-123" -H "Content-Type: application/json" -d "{\"question\": \"What does the document say about travel insurance?\"}"
```

**Check:** The first two return 401. The third returns 200 with an
answer and a citation from `03-foreign-travel-insurance.md`.

**Success looks like:** You can explain the rule out loud: no key or a
wrong key gets a 401, the right key gets an answer with a source.

## Step 10 - Make a ticket through the API

**Do:** Run:

```bash
curl -X POST http://127.0.0.1:8000/ask -H "X-API-Key: demo-key-123" -H "Content-Type: application/json" -d "{\"question\": \"I need a refund for my delayed flight\", \"create_ticket\": true}"
```

**Check:** The reply has a `ticket` with an id like
`T-bluebird-travel-001`. Open
`deployments/bluebird-travel/tickets.jsonl` and see the ticket saved
there as one JSON line.

**Success looks like:** The agent did something, not just answered. It
made a structured ticket and saved it.

Stop the API with Ctrl+C when you are done.

## Step 11 - Run the tests

**Do:** Run:

```bash
python -m pytest tests/ -q
```

**Check:** The last line says `33 passed`.

**Success looks like:** `33 passed, 0 failed`. If a test fails, read the
test name: it tells you which part broke (discovery, RAG, tools, eval,
graph, or API).

## Step 12 - Break the eval on purpose

**Do:** This is how you learn what the gate does. Open
`factory/eval.py`, find `DEFAULT_FLOOR = 0.60`, and change it to `1.01`.
Run the factory again on Bluebird Travel.

**Check:** The run ends with `Deployed: False` and exit code 1. The
report says NOT DEPLOYED.

**Success looks like:** You watched the gate refuse a build. Now change
the floor back to `0.60` and run the factory again to confirm it passes.

## Step 13 - Add your own client pack

**Do:** Make `data/my-cafe/` with `docs/` and `tables/` inside it.
Put 2 or 3 of your own `.md` files in `docs/` and a small `.csv` in
`tables/`. Write a `SOURCES.md` that says where each file came from.

**Check:** Run `python run_factory.py --pack data/my-cafe` and read
`deployments/my-cafe/report.md`.

**Success looks like:** The factory detects your client's domain, builds
its index and tools, and writes a report, with no code changes from you.
If it says `domain='general'`, add more domain words to your docs: the
domain comes from the words in the files.

## Step 14 - Build the Docker image

**Do:** You need Docker Desktop running for this step. Run:

```bash
docker build -t agent-deployment-factory .
```

**Check:** The last lines say the image was built and tagged
`agent-deployment-factory`.

**Success looks like:** `docker images` lists `agent-deployment-factory`.
Run it with:

```bash
docker run -p 8000:8000 -e FACTORY_API_KEY=demo-key-123 agent-deployment-factory
```

Then call `http://127.0.0.1:8000/health` the same way as Step 8.

Note: on the Linux VM used to build this project, `docker build`
stopped at the first RUN step because that VM blocks containers from
creating network namespaces. The Dockerfile is valid and the same build
runs in CI on GitHub Actions. If your machine blocks it too, say so
plainly and use the CI run as the proof.

## Step 15 - Push to GitHub and watch CI

**Do:** Make a new empty repo on GitHub, then in the project folder:

```bash
git init
git add .
git commit -m "Agent Deployment Factory: builds and deploys a client agent from a folder"
git branch -M main
git remote add origin <your repo URL>
git push -u origin main
```

**Check:** On GitHub, go to the Actions tab. The CI workflow runs the
tests, runs the factory on both demo clients, and builds the Docker image.

**Success looks like:** All CI steps are green. That green run is your
proof that the project works on a clean machine, not just on yours.

## Step 16 - How to talk about it in an interview

Say it in this order:

1. "Give me a client folder and the factory builds their agent."
2. "It finds the domain, builds the RAG index, adds a lookup tool and a
   ticket tool, writes its own eval questions, and only deploys if the
   faithfulness gate passes."
3. "I proved it on two different real packs: a travel agency with
   GOV.UK docs and 7,698 airports, and a library with Wikipedia docs
   and 10,000 books. Both passed the gate with faithfulness 1.0."
4. "The API is secured with a key, validated with Pydantic, rate
   limited, and it returns safe errors. There are 33 tests."
5. Then say the limits out loud: "The embedding is a local word-hash,
   not a hosted model, and the answerer is extractive, so every answer
   comes from a retrieved chunk. A generative LLM step would sit on top
   of the same retrieval."

If they ask why faithfulness is 1.0, say: "Because the answerer only
returns sentences from retrieved chunks, so every sentence is backed by
a source. The judge checks exactly that."
