# Verification record

Executed 27 December 2026. The public frontend and API share one Vercel project. The recording uses the persistent local application.

| Check | Observed result |
|---|---|
| Pytest and database integration | 49 passed in 17.88 seconds on Windows with Python 3.12.10, PostgreSQL 17.12 and MongoDB 8.0.17 |
| Mandatory scenarios | [8 of 8 passed](scenarios.md), including input, action, reason and route |
| Dataset | All 15 JSONL examples parsed and matched the offline extractor |
| Failure handling | PostgreSQL unavailable → 503. Mongo unavailable → outbox retained and retried. Model timeout, invalid output and retrieval failure → review |
| Collision | Three concurrent requests for two 16:00 openings produced two moves and one refusal |
| Duplicate | Same UUID and request returned the saved result. A different payload under the same UUID returned 409 |
| Supabase | Queried 10 scheduled visits, 3 technicians, 4 waitlisted customers. Duplicate and off-grid schedule changes rejected. A separate restricted-role test confirmed a visit, escalated an unknown price and cancelled another visit with a waiting-list promotion, then rolled back |
| MongoDB | Verified the actual handoff by UUID and the handoff filter. [Exported event](mongo-document.json) and [schedule](schedule-result.json) are from the recorded session |
| Local model | A quantized Qwen model ran through LangChain against llama.cpp. One direct extraction and a graph invocation used the same input. See [output](model-run.json). The incorrect year and urgency from the direct call illustrate the need for independent checks |
| Browser | Real Chrome against a local disposable instance and [Vercel](https://shramii-voice-ai-agent-xi.vercel.app). Eight pages at 360, 390, 768, 1024 and 1280 px, no horizontal overflow detected and no console errors during scripted checks |
| Interactions | Start, invalid key, confirmation in Hindi, read-aloud button, no answer, reschedule, full slot, cancellation, inspection lookup, unknown price, resolution, contact suppression, filters, workflow history, individual and eight-case runs |
| HTTP | Home, health, board, scenario list and Swagger returned 200. Hosted mode reported connected PostgreSQL and unconfigured MongoDB |
| CI | [Linux test job and frontend build](https://github.com/MohitKumar-9090/shramii-voice-ai-agent/actions/runs/52132947785) passed with PostgreSQL and MongoDB service containers |
| Video | 180.00 seconds, H.264, 1440 × 910, English captions, no audio. The SQL and document panels were rendered from the captured database output with condensed spacing for visibility |

## Reproduce

Run `python -m pytest -q` with a new TEST_DATABASE_URL and test MongoDB, then `python -m scripts.report`. Install Playwright and Chrome to run `python scripts/browser_check.py https://shramii-voice-ai-agent-xi.vercel.app`. See the [setup instructions](../README.md).

## Unverified or pending

No hosted LangSmith trace has been published. The two [local examples](local-traces.json) demonstrate a real success and an exception. No Atlas connection was configured. The local Compose stack was not started because Docker was unavailable. Microphone recognition and audible playback quality were not evaluated. The browser test exercises representative controls, without claiming exhaustive testing of all devices, inputs or assistive technology. The public demo is for fictional data only.
