# Verification record

Local review on 28 December 2026 with Python 3.12, PostgreSQL 17 and MongoDB 8. All records are fictional.

| Check | Observed result |
|---|---|
| Clean installation | Installed [development dependencies](../requirements-dev.txt) in a new environment. `pip check` found no dependency conflicts. The TypeScript and Vite build passed after `npm ci`. |
| Backend | 67 tests passed in 15.18 seconds, including 15 extraction examples and real database tests. Ruff passed. |
| Three agents | All [eight mandatory scenarios](scenarios.md) passed through the compiled LangGraph. The [event log](scenario-log.json) includes the messages and route taken for each turn. |
| Scheduling | Three concurrent moves competed for two free 16:00 windows. Two succeeded and one retained its original booking. The database rejected duplicate and off-grid appointments. |
| Transaction recovery | An injected event write failure rolled back the schedule. A retry with the same UUID returned the original response. Reusing that UUID with different content returned 409. |
| Supabase | The restricted login confirmed a visit, escalated an unknown repair price and cancelled a visit. Promotion reduced the queue from four to three. Rollback restored ten reservations and four waiting customers. |
| Permissions | Checked denied updates to customer ownership and stored response data. The public reader cannot modify the calendar or select call responses. |
| MongoDB | Found a handoff by event UUID with its transcript and completion log. A simulated connection failure left the response queued. A later export succeeded. |
| Model | A local Qwen2.5 0.5B model ran through LangChain and llama.cpp. Both calls produced “rattling”. The graph requested the missing fault for “rattles” and confirmed the exact match for “rattling”. [Captured outputs](model-run.json) |
| Local tracing | [Three successful turns and one failed turn](local-traces.json) captured with the LangChain run collector. The failure came from submitting visit 999 to the graph. |
| Browser | Chrome exercised all eight pages at 360, 390, 768, 1024 and 1280 px. Checks covered overview filters, the keypad, a Hindi reply, rescheduling, cancellation, no answer, policy search, review resolution, opt-out, workflow history and the test center. No horizontal overflow or console errors were detected. |

## Reproduce

Use a new empty PostgreSQL database for `TEST_DATABASE_URL` and a test MongoDB instance for `MONGODB_URI`. The database fixture installs migrations and seeds records. It refuses an existing dispatch schema. Without `TEST_DATABASE_URL` the database module skips.

```sh
python -m pip check
ruff check backend tests scripts api
ruff format --check backend tests scripts api
python -m pytest -q
python -m scripts.report
python -m scripts.traces
npm --prefix frontend ci
npm --prefix frontend run build
python scripts/browser_check.py https://shramii-voice-ai-agent-xi.vercel.app
```

The browser check requires Chrome. Against a local URL it changes reservations, so use a fresh disposable seed. [GitHub Actions](https://github.com/MohitKumar-9090/shramii-voice-ai-agent/actions/workflows/ci.yml) runs the Python checks and frontend build with PostgreSQL and MongoDB services.

## Scope

The [v1.0 recording](https://github.com/MohitKumar-9090/shramii-voice-ai-agent/releases/tag/v1.0.0), [schedule](schedule-result.json) and [MongoDB handoff](mongo-document.json) document the original persistent session. The three-minute video has English captions and no audio. The dashboard layout has since changed.

Hosted LangSmith links require credentials. Atlas, Docker Compose startup, microphone recognition and audible playback quality were not verified. The live demo reads Supabase and replays actions in memory.
