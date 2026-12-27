# Shramii · Voice AI for appliance repair visits

**Mohit Kumar** · AI/ML internship assignment

[Open the demo](https://shramii-voice-ai-agent-xi.vercel.app) · [Swagger](https://shramii-voice-ai-agent-xi.vercel.app/api/docs) · [Release and three-minute recording](https://github.com/MohitKumar-9090/shramii-voice-ai-agent/releases/tag/v1.0.0) · [CI](https://github.com/MohitKumar-9090/shramii-voice-ai-agent/actions)

Ten fictional visits need confirmation for tomorrow. Three technicians can cover four two-hour windows each. Four more customers are waiting. The simulator checks consent, gathers details, answers supported questions and adjusts the schedule without double-booking anyone. There is no outbound telephone integration.

## Try it in two minutes

1. Open **Call simulator**, choose Aanya and start the call. Press **7** to see the invalid key path, then **1**.
2. Send `एसी ठंडा नहीं कर रहा, मंदिर के पास, कल सुबह 9 बजे`. The visit is confirmed. The agent saves AC, the reported fault, the temple landmark, tomorrow and 09:00.
3. Choose Kabir. Press **3** and enter `Tomorrow at 11 am`. That window is full. Enter `Fridge not cooling, near Green Park, tomorrow 4 pm` and inspect the schedule. The first eligible waiting customer now holds Kabir’s old window.
4. Ask `How much is the inspection fee?` and then `How much will the repair cost?`. The first answer cites KB-01. The second opens a review. Record the resolution in **Human review**.
5. Open **Test center** and run all eight. Expand a row for its transcript and node decisions.

Use mock data only. The public application replays up to 32 actions against a read-only Supabase snapshot. Reset or refresh to start over. The local application persists actions to PostgreSQL and MongoDB. The [captioned recording script](docs/demo-script.md) follows the persistent application.

## How the pieces fit

```mermaid
flowchart LR
 UI[React dashboard] --> API[FastAPI]
 API --> G[LangGraph]
 G --> C[Calling]
 C --> D[Detail]
 D --> R[FAQ retrieval]
 D --> A[Decision]
 C --> A
 R --> H[Human review]
 A --> H
 A --> P[Persist]
 R --> P
 H --> P
 P --> SQL[(PostgreSQL)]
 SQL -->|Outbox| M[(MongoDB)]
```

This is a simplified persistent path. See the [generated graph](docs/agent-flow.md) for every edge, [architecture and ER diagram](docs/architecture.md) for the data model and [one-page integration design](docs/integration.pdf) for webhooks and production boundaries.

| Location | Responsibility |
|---|---|
| frontend/src | Responsive React, TypeScript, Tailwind CSS, Lucide, optional browser voice input and playback |
| backend/main.py | Typed REST APIs, error mapping, CORS, public simulation and review resolution |
| backend/workflow.py | LangGraph StateGraph, typed state, branches, per-turn logs and optional in-memory checkpoints |
| backend/detail.py | LangChain prompt, optional chat model, deterministic parsing and Pydantic output |
| backend/dispatch.py | Rules for consent, completeness, conflicts and first-eligible waiting customers |
| backend/rag.py and knowledge_base | TF-IDF embeddings, cosine retrieval and grounded response selection |
| backend/store.py | PostgreSQL transactions and retriable PyMongo document writes |
| supabase/migrations and database | Normalized schema, RLS, grants, mock seed and review queries |
| tests, datasets and scripts | Pytest, 15 bilingual/mixed-language examples, browser QA and evidence generation |

## Quick start with Docker Compose

Use a clean checkout with Docker Compose v2. The Compose services bind their HTTP ports to loopback. The database services are internal. The initialization scripts run on first creation of an empty PostgreSQL volume.

```sh
git clone https://github.com/MohitKumar-9090/shramii-voice-ai-agent.git
cd shramii-voice-ai-agent
python -c "import secrets,pathlib; pathlib.Path('.env').open('x').write('LOCAL_PG_PASSWORD='+secrets.token_hex(24)+chr(10))"
docker compose up --build
```

Open [dashboard](http://127.0.0.1:5173), [API docs](http://127.0.0.1:8000/api/docs) and [health](http://127.0.0.1:8000/api/health). The password command intentionally refuses to overwrite an existing .env. For existing configurations, set LOCAL_PG_PASSWORD to a private alphanumeric value. Use `docker compose down` to stop without removing data. Use a new Compose project name for an independent fresh fixture. Docker was unavailable on the development PC. Native services and containerized database services in GitHub Actions were tested.

## Native setup

Use Python 3.12, Node 24, PostgreSQL 17 and MongoDB 8. The SQL is for a dedicated, empty database with a role allowed to create roles and schemas. Apply the two migrations in lexical order, then seed **once**. The seed computes tomorrow in Asia/Kolkata and creates seven days of availability. Persistent local bookings retain their original calendar dates. Use a fresh database for a later demonstration.

```sh
python -m venv .venv
# Windows PowerShell
.venv/Scripts/Activate.ps1
# macOS or Linux use source .venv/bin/activate instead
python -m pip install -r requirements.txt
npm --prefix frontend ci
```

Copy .env.example to .env and fill the two database variables privately. Use the PostgreSQL administrator connection for setup only. In a dedicated database, the following commands use the connection currently selected by psql. Confirm the target with `psql -c "select current_database()"` first.

```sh
psql -v ON_ERROR_STOP=1 -f supabase/migrations/20261227152316_dispatch.sql
psql -v ON_ERROR_STOP=1 -f supabase/migrations/20261227152951_reviewer.sql
psql -v ON_ERROR_STOP=1 -f database/seed.sql
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
# In a second terminal
npm --prefix frontend run dev
```

The browser uses relative /api requests via Vite. Frontend source never needs a database key. For persistent mode grant a dedicated login membership in dispatch_app. The local Compose example uses the container owner for simplicity. Use separate login roles for hosted environments.

### Supabase and MongoDB

- Create a dedicated Supabase PostgreSQL project and apply the same SQL with its SQL editor or migration tooling. Keep dispatch outside exposed API schemas. RLS is enabled on all nine tables. dispatch_app receives server-only grants. dispatch_reader can only read the seven mock scheduling tables. Use a private connection string from the project's Connect panel, TLS and the correct pooler user. Prepared statements are disabled for transaction pooling.
- For a public demo, set DATABASE_URL to a restricted read-only login with dispatch_reader privileges. Set PUBLIC_DEMO=1 outside Vercel. Vercel sets VERCEL automatically. The deployed project uses this restricted path with the dedicated Supabase database. All ordinary persistent POST routes are forbidden in public mode.
- MongoDB is separate. Configure a local URI or an Atlas database user restricted to the shramii database, allow only the backend network, and store its TLS URI in MONGODB_URI. Atlas credentials were unavailable. A real local MongoDB instance supplied the example and tests. No Atlas or Vercel MongoDB connection is claimed.
- PostgreSQL enforces relationships and atomic schedule changes. A response includes the returned decision so it can be replayed exactly. MongoDB stores flexible transcripts, extracted details, source lists, routing history, reasons and handoff flags in shramii.workflows. The event UUID is its unique _id. Indexed visit/time and handoff/time fields support review.
- Run [tomorrow’s query](database/tomorrow.sql) in PostgreSQL. Run [the handoff query](database/handoffs.js) in mongosh. Inspect the [actual SQL output](docs/schedule-result.json) and [MongoDB document](docs/mongo-document.json) captured during the demo before case resolution.
- A failed document write leaves responses.exported false. The next persistent turn retries outstanding documents. To drain a batch manually run `python -c "from backend.store import export; print(export())"`. A production system needs an independent worker. Resolution notes live in PostgreSQL. The document retains the event-time handoff.

### Environment

| Variable | Purpose |
|---|---|
| DATABASE_URL | Server-only PostgreSQL DSN for native or Vercel operation |
| MONGODB_URI | Server-only MongoDB DSN for persistent documents |
| LOCAL_PG_PASSWORD | Local Compose bootstrap only |
| CORS_ORIGIN | Allowed UI origin for direct API use. Vite uses a same-origin proxy |
| PUBLIC_DEMO | Any nonempty value selects isolated replay. Leave unset locally |
| DEMO_TOKEN | Optional Bearer token for private API clients. Leave blank for loopback dashboard operation |
| MODEL_NAME, MODEL_BASE_URL, MODEL_API_KEY | Optional OpenAI-compatible model settings. Omit MODEL_NAME for the offline parser |
| MODEL_METHOD | function_calling by default. json_schema for the tested llama.cpp server |
| LANGSMITH_TRACING, LANGSMITH_API_KEY, LANGSMITH_PROJECT | Opt-in tracing for fictional events. Keep keys server-side |
| TEST_DATABASE_URL | Empty disposable PostgreSQL database distinct from DATABASE_URL |

### Extraction, retrieval and model limits

The graph validates each turn and checks do-not-call before automation. Pressing 1 or 3 is provisional until the appliance, problem, landmark, date and exact start are known. Unknown notes and urgency stay null. Direct safety, consent and change-of-mind signals take precedence. Review pauses calls. A coordinator can record a resolution. Automated calls remain disabled for opted-out customers.

The default path uses a LangChain prompt, a compact English/Hindi/Hinglish rule parser and Pydantic validation. The optional ChatOpenAI path calls with_structured_output and only accepts missing text fragments found in the reply. The model cannot set consent, price, time, urgency or state transitions. In a [local Qwen experiment](docs/model-run.json) the raw result included a wrong year and unsupported urgency. The graph used the actual customer terms. For a local reproduction serve Qwen2.5-0.5B-Instruct Q4_K_M in llama.cpp with an alias of qwen-local and configure MODEL_NAME=qwen-local, MODEL_BASE_URL=http://127.0.0.1:8093/v1 and MODEL_METHOD=json_schema. The model weights are separate. No model download is required for offline scenarios.

The ten authored records are embedded with binary term frequency and inverse document frequency. Normalized dot products rank them by cosine similarity. An extractive generator uses a minimum score and per-topic checks. Unsupported questions go to humans. Only an exact supported service can yield its mock fee. This lexical retriever can miss synonyms. The parser has limited dialect and date coverage. The example safety copy follows the principle of stopping use and seeking help from [Electrical Safety First](https://www.electricalsafetyfirst.org.uk/safety-advice/products-and-appliances/heating-cooling/dehumidifiers).

### Scheduling and idempotency

A transaction takes a single scheduling advisory lock for this small fixture. A unique key on technician, day and start time and a composite availability foreign key protect the calendar independently. The only starts are 09:00, 11:00, 14:00 and 16:00 IST. A full window returns alternatives and preserves the current reservation. A successful change or cancellation checks waiting position, day, preferred time, contact consent and active bookings before assigning the first eligible customer. Reassigned visits start pending. The original appointment and replacement commit together. Invalid keys and no-answers are recorded separately and capped at three of each before review. Retries are manually simulated. Reusing a UUID with a changed request returns 409.

### REST surface

| Method and route | Role |
|---|---|
| GET /api/health, /api/board | Store status and dashboard state |
| GET /api/customers, /api/visits, /api/technicians | Directory and reservations |
| GET /api/schedule?day=YYYY-MM-DD, /api/availability, /api/waitlist | Dispatch and free windows |
| POST /api/calls | Persistent event with visit_id, kind, text and optional event_id |
| POST /api/session | Public simulation with up to 32 actions |
| GET /api/escalations, POST /api/escalations/{event_id}/resolve | Read queue or store a resolution note |
| GET /api/knowledge?q=inspection, /api/graph | Evidence and graph topology |
| GET /api/scenarios, POST /api/scenarios?case=5 | List and run one case. Omit case to run all eight |

Example persistent turn body is `{"visit_id":1,"kind":"key","text":"1"}`. Supply an event UUID for reliable retries. Follow with `{"visit_id":1,"kind":"text","text":"AC not cooling, near Park, tomorrow 9 am"}`. Expect a 422 for invalid input, 404 for unknown visits, 409 for conflicts and 503 if PostgreSQL is inaccessible.

## Verification

```sh
python -m pytest -q
python -m scripts.report
python -m scripts.traces
npm --prefix frontend run build
```

For the integration module, set TEST_DATABASE_URL to a **fresh empty** PostgreSQL database and MONGODB_URI to a test server. It creates the schema and seed, so use a new database for each run. Without TEST_DATABASE_URL five database tests skip. The CI workflow provisions both databases. For browser checks install Playwright for Python and Chrome, then run `python scripts/browser_check.py https://shramii-voice-ai-agent-xi.vercel.app`. It simulates actions. Use a disposable fixture if running locally.

| Official case | Observed result |
|---|---|
| 7 | Invalid key recorded and valid choices repeated |
| No answer | First attempt saved and retry permitted |
| 1 then unavailable | Confirmation withdrawn and review opened |
| Maybe after lunch | Exact time requested and review opened |
| Full slot | 11 AM refused and 4 PM offered |
| Burning smell | Immediate protective guidance and urgent handoff |
| Unknown cost | No price guessed and human review opened |
| Opt-out | Preference saved and next call blocked |

[Executed case report](docs/scenarios.md) · [Verification record](docs/verification.md) · [Raw scenario logs](docs/scenario-log.json) · [Training examples](datasets/training_examples.jsonl)

## LangSmith and deployment

The two hosted trace links are **pending authentication**. [Local evidence](docs/local-traces.json) includes a confirmed visit after retrieval and an actual validation failure for an unknown visit. With a private LANGSMITH_API_KEY and the intended project, run `python -m scripts.traces --share` to publish only those two fictional examples. The command checks run status and attempts anonymous retrieval before printing URLs. The hosted sharing path has not been executed. Set LANGSMITH_TRACING=true only for approved test sessions. The local CLI uses memory checkpoints, while committed PostgreSQL responses hold completed turns across process restarts.

Vercel serves frontend/dist and api/index.py together. The root vercel.json maps /api requests to FastAPI. Install with npm --prefix frontend ci and build with npm --prefix frontend run build. Set the private reader connection only in production settings. Deployment was done through the Vercel API. CI tests every push and does not hold deployment secrets. No real calls, paid services, user accounts, production platform webhooks or speech-quality guarantees are included.

[Interview guide](docs/interview-guide.md) · [Checklist](docs/submission-checklist.md) · [English captions](docs/demo.srt)

