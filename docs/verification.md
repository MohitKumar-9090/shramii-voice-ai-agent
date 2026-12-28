# Verification record

Local review on 28 December 2026 with Python 3.12, PostgreSQL 17 and MongoDB 8. All records are fictional.

| Check | Observed result |
|---|---|
| Clean installation | Installed [development dependencies](../requirements-dev.txt) in a new environment. `pip check` found no dependency conflicts. The TypeScript and Vite build passed after `npm ci`. |
| Backend | 83 tests passed in 25.44 seconds, including 15 extraction examples and real database tests. Ruff passed. |
| Three agents | All [eight mandatory scenarios](scenarios.md) passed through the compiled LangGraph. The [event log](scenario-log.json) includes the messages and route taken for each turn. |
| Scheduling | Three concurrent moves competed for two free 16:00 windows. Two succeeded and one retained its original booking. The database rejected duplicate and off-grid appointments. |
| Transaction recovery | An injected event write failure rolled back the schedule. A retry with the same UUID returned the original response. Reusing that UUID with different content returned 409. |
| Supabase | The restricted login confirmed a visit, escalated an unknown repair price and cancelled a visit. Promotion reduced the queue from four to three. Rollback restored ten reservations and four waiting customers. |
| Permissions | Checked denied updates to customer ownership and stored response data. The public reader cannot modify the calendar or select call responses. |
| MongoDB | Found a handoff by event UUID with its transcript and completion log. A simulated connection failure left the response queued. A later export succeeded. |
| Model | A local Qwen2.5 0.5B model ran through LangChain and llama.cpp. Four graph runs exercised the optional model with English, Hindi and Hinglish inputs. The agent accepted exact fault descriptions, rejected an invented appliance in the Hindi example and replied in English in all four runs. Original customer text and raw model fields are retained in the record. [Captured outputs](model-run.json) |
| Local tracing | [Three successful turns and one failed turn](local-traces.json) captured with the LangChain run collector. The failure came from submitting visit 999 to the graph. |
| Hosted tracing | `python -m scripts.traces --share` published two traces to the AWS US region. Both public pages and run records answered without authentication. The [successful trace](https://aws.smith.langchain.com/public/8446e4f8-6b79-4606-87dd-d3309f2929d6/r) confirmed visit 1 after a policy lookup. The [failed trace](https://aws.smith.langchain.com/public/7617128c-deeb-444e-a82e-dfa626058518/r) recorded `UnknownVisit` for visit 999. |
| Browser | Chrome exercised all eight pages at 320, 360, 390, 768, 1024, 1280 and 1440 px. Checks covered overview filters, the keypad, English, Hindi and Hinglish replies, rescheduling, cancellation, no answer, policy search, review resolution, opt-out, separate diagnostics, structured JSON and the test center. No horizontal overflow or console errors were detected. The test checks that the browser receives English speech synthesis settings while Hindi input is selected. |

## Reproduce

Use a new empty PostgreSQL database for `TEST_DATABASE_URL` and a test MongoDB instance for `MONGODB_URI`. The database fixture installs migrations and seeds records. It refuses an existing dispatch schema. Without `TEST_DATABASE_URL` the database module skips.

```sh
python -m pip check
ruff check backend tests scripts api
ruff format --check backend tests scripts api
python -m pytest -q
python -m scripts.report
python -m scripts.traces
LANGSMITH_ENDPOINT=https://aws.api.smith.langchain.com python -m scripts.traces --share
npm --prefix frontend ci
npm --prefix frontend run build
python scripts/browser_check.py https://shramii-voice-ai-agent-xi.vercel.app
```

The browser check requires Chrome. Against a local URL it changes reservations, so use a fresh disposable seed. [GitHub Actions](https://github.com/MohitKumar-9090/shramii-voice-ai-agent/actions/workflows/ci.yml) runs the Python checks and frontend build with PostgreSQL and MongoDB services.

## Scope

The [narrated demo](https://github.com/MohitKumar-9090/shramii-voice-ai-agent/releases/download/v1.2.0/Shramii-Demo-Final.mp4), [schedule](schedule-result.json) and [MongoDB handoff](mongo-document.json) come from the same persistent session. The three-minute export scales the original 1440 × 810 screen capture into a 1920 × 1080 frame with a separate caption area. It includes synthetic English narration and chapter markers. The [transcript](demo-script.md), [English subtitles](demo.srt) and [original silent video](https://github.com/MohitKumar-9090/shramii-voice-ai-agent/releases/download/v1.2.0/Shramii-visit-demo-v1.2.mp4) are available separately.

Hosted LangSmith links use the AWS US region and were verified without authentication. Atlas, Docker Compose startup, microphone recognition and audible playback quality were not verified. The live demo reads Supabase and replays actions in memory.

## Final submission audit

The original email and its three-page PDF were checked on 28 December 2026. The email attachment and local PDF have the same SHA-256. The integration design is one page. The [submission checklist](submission.md) links the required code, diagram, design, narrated video, scenario records, training examples and database evidence.

The public health endpoint returned PostgreSQL connected, MongoDB unconfigured and isolated mode. The persistent database evidence is from the local session. `python -m scripts.traces --share` published and verified two public hosted traces: [successful](https://aws.smith.langchain.com/public/8446e4f8-6b79-4606-87dd-d3309f2929d6/r) and [failed](https://aws.smith.langchain.com/public/7617128c-deeb-444e-a82e-dfa626058518/r). Both links were checked without authentication.
