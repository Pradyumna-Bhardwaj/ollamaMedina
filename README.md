# coordinate-backend

FastAPI backend for a Miden multisig wallet coordination agent, built on LangChain + LangGraph. The agent runs against a local Ollama model and persists per-conversation history in Postgres via a LangGraph checkpointer.

## Prerequisites

- Python 3.9+
- [Ollama](https://ollama.com) running locally on `http://localhost:11434` with the `lfm2.5-thinking` model pulled:
  ```
  ollama pull lfm2.5-thinking
  ```
- PostgreSQL running locally with a `coordinate` database:
  ```
  createdb coordinate
  ```

## Setup

```
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
```

By default the app connects to Postgres as your current OS user (`postgresql://localhost:5432/coordinate` — standard libpq behavior when no user is specified). If your Postgres role has a different name or needs a password, copy `.env.example` to `.env` and set `DATABASE_URL`:

```
cp .env.example .env
```

## Verify connections

Sanity-check the Ollama and Postgres connections before running anything else:

```
./venv/bin/python verify_setup.py
```

Sends "hello" to the model and confirms the LangGraph checkpointer tables exist in Postgres.

## Try tool selection interactively

```
./venv/bin/python test_tool_selection.py
```

Type a sentence and see which of the 5 tools (`send_funds`, `receive_funds`, `add_signer`, `remove_signer`, `change_threshold`) the model picks, if any. None of the tools execute anything — each just returns a JSON description of the action.

## Run the API server

```
./venv/bin/uvicorn main:app --reload --port 8000
```

Drop `--reload` outside of local dev.

### POST /agent

```
curl -X POST http://localhost:8000/agent \
  -H "Content-Type: application/json" \
  -d '{"message": "Send 25 USD to wallet abc123", "thread_id": "some-thread-id"}'
```

Response shape:

```
{ "kind": "action" | "answer" | "unknown", "action": string | null, "text": string }
```

- `action` — the model called one of the 5 tools; `action` is the tool name and `text` is a JSON string describing the (unexecuted) action.
- `answer` — the model answered a platform question directly; `text` is its explanation.
- `unknown` — neither happened (fallback).

Conversation history is scoped per `thread_id` and persisted in Postgres, so reusing the same `thread_id` continues the same conversation. CORS is enabled for `http://localhost:3000` only.

## Project layout

- `main.py` — FastAPI app, LangGraph graph, Postgres checkpointer, `/agent` endpoint.
- `tools.py` — the 5 wallet-action tool stubs.
- `verify_setup.py` — one-off connectivity check for Ollama + Postgres.
- `test_tool_selection.py` — interactive REPL for testing tool selection.
