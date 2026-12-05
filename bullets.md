# STAR and resume bullets - Agent Deployment Factory

Use only the numbers on this page. Every number here comes from a real
run of this project. Do not add numbers from anywhere else.

## STAR (for interview answers)

**Situation:** A forward-deployed engineer gets a new client with a
messy folder of help docs and a table, and has to ship a working AI
agent fast, with proof it works.

**Task:** Build a factory that takes any client folder and returns a
deployed, tested agent, not a one-off chatbot for one dataset.

**Action:** Built the factory in Python with LangGraph, LlamaIndex,
FastAPI and Docker. It reads the folder and detects the domain, builds
a RAG index over the docs, adds a lookup tool over the client's table
and a structured ticket tool, writes its own golden eval questions
from the docs, and runs a faithfulness gate at 0.60. The API is secured
with an API key, validated with Pydantic, rate limited, and returns
safe errors. The factory only deploys when the gate passes.

**Result:** Proved it on two different real client packs: Bluebird
Travel, 4 GOV.UK docs and 7,698 airports, and Harbour Library, 4
Wikipedia docs and 10,000 books. Both passed the gate with mean
faithfulness 1.0, 8 eval questions each, and were deployed. 33 tests
pass. The factory runs in about 3 seconds per client.

## Resume bullets (plain words, no brackets)

- Built a factory that turns a client folder of docs and a table into a
  deployed AI agent, with discovery, RAG, tools, eval and deployment
  run by a LangGraph workflow.
- Proved the factory on two real client packs, a travel agency with
  7,698 airports and a library with 10,000 books, and both passed the
  faithfulness gate with a score of 1.0 on 8 eval questions each.
- Shipped the agent as a secure FastAPI with API key auth, Pydantic
  validation and rate limiting, plus Docker and GitHub Actions CI,
  with 33 tests passing.
- Added a lookup tool and a structured ticket tool to each built agent,
  with retries and safe error messages, so the agent acts instead of
  only answering.

## What not to claim

- Do not say a hosted embedding model or a generative LLM was used.
  The embedding is a local word-hash and the answerer is extractive.
- Do not say the Docker image was built and run in this VM. The build
  was blocked here by the VM, and the full build runs in CI.
- Do not say this was client work or employment. Bluebird Travel and
  Harbour Library are demo names for public data.
- Do not say CI has run. The workflow file is real, but it runs on the
  first push to GitHub.
