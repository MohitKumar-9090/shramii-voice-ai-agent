# Shramii Voice AI Agent

[Live demo](https://shramii-voice-ai-agent-xi.vercel.app) · [API reference](https://shramii-voice-ai-agent-xi.vercel.app/api/docs) · [Narrated demo (MP4, 3 minutes)](https://github.com/MohitKumar-9090/shramii-voice-ai-agent/releases/download/v1.2.0/Shramii-Demo-Final.mp4) · [CI](https://github.com/MohitKumar-9090/shramii-voice-ai-agent/actions)

Shramii simulates calls to confirm, change or cancel appliance repair visits. Ten of twelve two-hour windows are booked across three technicians. Four customers are waiting. Times use Asia/Kolkata.

The [walkthrough transcript](docs/demo-script.md) follows a visit from the call simulator to the database records and all eight test results. [English subtitles](docs/demo.srt) are also available separately.

[Submission checklist](docs/submission.md) lists the deliverables and verification status. Hosted LangSmith traces: [successful visit confirmation](https://aws.smith.langchain.com/public/8446e4f8-6b79-4606-87dd-d3309f2929d6/r) and [rejected visit 999](https://aws.smith.langchain.com/public/7617128c-deeb-444e-a82e-dfa626058518/r).

Open **Call simulator**, choose Aanya and start the call. Press **1** and enter `My AC is not cooling. I live near the temple. Tomorrow at 9 AM works for me.` Then ask for the inspection fee and the total repair cost. The agent cites the inspection policy and sends the repair estimate to **Human review**.

Customers can reply in English, Hindi or Hinglish. Their words stay in the transcript. The agent answers in English and reads its latest reply in English, even when the microphone is set to Hindi. Speech features depend on browser support.

For the routing path, execution log or complete JSON response, open **Developer → Diagnostics** and choose a turn. **Test center** runs the eight required scenarios on separate fixtures.

## How a turn works

The React, TypeScript and Tailwind dashboard sends one event to FastAPI. [LangGraph](backend/workflow.py) routes validated [Pydantic inputs](backend/schemas.py) through three agents.

| Agent | Responsibility |
|---|---|
| [Calling](backend/calling.py) | Offer 1 to confirm, 2 to cancel and 3 to move. Escalate after three unanswered attempts or three invalid keys. |
| [Detail collection](backend/detail.py) | Parse English, Hindi and Hinglish. Gather appliance, fault, landmark, date and time. Prioritize safety and contact preferences. |
| [Decision](backend/dispatch.py) | Check authorization and availability, retain the original slot until a move succeeds and offer the released slot to the first eligible waiting customer. |

Questions use [extractive RAG](backend/rag.py). TF-IDF vectors rank [ten policies](knowledge_base/policies.json) by cosine similarity. A topic check and minimum score guard the answer. Unsupported questions go to a coordinator.

[PostgreSQL](backend/store.py) commits the schedule, response and any escalation together. A transaction lock serializes changes. An availability foreign key and unique technician, date and time constraint prevent conflicting bookings. After commit, MongoDB receives a transcript and decision log keyed by event UUID. Failed exports remain queued for the next call.

PostgreSQL provides the relationships and transactional constraints needed for bookings. MongoDB keeps the variable conversation, extracted fields and decision history together in one document for review.

[System and data model](docs/architecture.md) · [Generated routes](docs/agent-flow.md) · [Platform integration design](docs/integration.pdf) · [Schedule query](database/tomorrow.sql) · [MongoDB query](database/handoffs.js)

## Run locally

**Docker Compose** requires a new `.env` with separate alphanumeric passwords in `LOCAL_PG_PASSWORD` and `LOCAL_APP_PASSWORD`. Copy [.env.example](.env.example), fill those fields and run `docker compose up --build`. On first startup PostgreSQL applies the migrations, seeds the calendar and creates a restricted application login. Open [the dashboard](http://127.0.0.1:5173) or [Swagger](http://127.0.0.1:8000/api/docs).

**Native setup** uses Python 3.12, Node 24, PostgreSQL 17 or Supabase, and MongoDB 8.

1. In an empty database, apply [the migrations](supabase/migrations) in filename order as an administrator. Run [seed.sql](database/seed.sql) once. Give a dedicated server login membership in `dispatch_app`.
2. Set `DATABASE_URL` to that login's connection string and `MONGODB_URI` to a dedicated MongoDB instance in the private root `.env`. Use TLS for hosted databases. The exporter writes to `shramii.workflows`.
3. Create and activate a virtual environment, then run the following from the repository root.

```sh
python -m pip install -r requirements-dev.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

# Second terminal
npm --prefix frontend ci
npm --prefix frontend run dev
```

Keep this dashboard on loopback. The optional `DEMO_TOKEN` requires a Bearer token for private API writes. Leave it blank for the local UI. The seed creates seven days of availability. Persistent dates stay fixed, so use a fresh database for a later demonstration.

## API and configuration

For a local call, send the same `event_id` on retries. Reusing it for different input returns HTTP 409.

```sh
curl http://127.0.0.1:8000/api/calls -H "Content-Type: application/json" \
  -d '{"visit_id":1,"event_id":"2874ab88-b7e7-4a8a-8a43-59b7f5512b6b","kind":"key","text":"1"}'
```

- `GET /api/board` returns current bookings, availability, waiting customers and review state. `GET /api/health` reports database status and queued exports.
- `POST /api/escalations/{event_id}/resolve` accepts a JSON `note`. Closing a case preserves opt-outs.
- Vercel uses a Supabase login with `dispatch_reader` privileges. `POST /api/session` replays up to 32 actions on a disposable copy with dates shifted to tomorrow. Reset clears the session. Persistent writes are disabled. Set `PUBLIC_DEMO=true` to run this mode elsewhere.
- The default parser runs offline. In persistent mode, set `MODEL_NAME`, `MODEL_BASE_URL`, `MODEL_METHOD` and, for remote HTTPS models, `MODEL_API_KEY`. The optional LangChain prompt uses structured output to fill missing appliance, fault or landmark text quoted from the reply. Scheduling and consent stay in code. [Local Qwen examples](docs/model-run.json) show accepted and rejected extractions.
- `python -m scripts.traces` captures [local runs](docs/local-traces.json). With a private `LANGSMITH_API_KEY` and `LANGSMITH_PROJECT`, add `--share` to publish and check two fictional traces. Set `LANGSMITH_ENDPOINT` to the API URL of your LangSmith region. The verified [successful](https://aws.smith.langchain.com/public/8446e4f8-6b79-4606-87dd-d3309f2929d6/r) and [failed](https://aws.smith.langchain.com/public/7617128c-deeb-444e-a82e-dfa626058518/r) traces use the AWS US region. Keep `LANGSMITH_TRACING=false` during ordinary use.

## Verification and limits

**83 tests passed**, including all [eight required scenarios](docs/scenarios.md), [15 extraction examples](datasets/training_examples.jsonl), database permissions, concurrent moves, retries and rollback. [Verification details](docs/verification.md) include the browser checks and reproduction commands.

The simulator makes no phone calls. Language coverage is limited, and the small lexical index can miss synonyms. Hosted LangSmith links use the AWS US region. MongoDB was tested locally.
