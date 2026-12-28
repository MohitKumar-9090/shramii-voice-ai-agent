# Submission deliverables

Audited on 28 December 2026 against the assignment PDF attached to the original HR email. The email attachment matches the local assignment PDF by SHA-256. All customer records used in the demonstration and trace fixtures are fictional.

| Deliverable | Evidence | Status |
|---|---|---|
| Public code and setup | [Repository](https://github.com/MohitKumar-9090/shramii-voice-ai-agent), [README](../README.md) and [.env.example](../.env.example) | Available |
| Three-minute narrated English demo | [Download MP4](https://github.com/MohitKumar-9090/shramii-voice-ai-agent/releases/download/v1.2.0/Shramii-Demo-Final.mp4), [transcript](demo-script.md) and [subtitles](demo.srt) | Available |
| Successful hosted LangSmith workflow trace | [Trace runner](../scripts/traces.py) confirms a visit after a policy lookup · [Public trace](https://aws.smith.langchain.com/public/8446e4f8-6b79-4606-87dd-d3309f2929d6/r) | Verified without authentication |
| Failed hosted LangSmith workflow trace | The trace runner submits fictional visit 999 and expects `UnknownVisit` · [Public trace](https://aws.smith.langchain.com/public/7617128c-deeb-444e-a82e-dfa626058518/r) | Verified without authentication |
| Agent flow diagram | [Compiled LangGraph routes](agent-flow.md) | Available |
| One-page integration design | [Integration PDF](integration.pdf) | Available, one page |
| All eight mandatory scenarios | [Results](scenarios.md) and [turn-by-turn execution records](scenario-log.json) | Eight passed |
| At least ten valid JSONL examples | [Training examples](../datasets/training_examples.jsonl) | Fifteen English, Hindi and Hinglish examples |
| PostgreSQL schema and technician query | [Schema](../supabase/migrations/20261227152316_dispatch.sql), [query](../database/tomorrow.sql) and [returned rows](schedule-result.json) | Available |
| MongoDB document and human handoff query | [Saved document](mongo-document.json) and [query](../database/handoffs.js) | Available |

The [live application](https://shramii-voice-ai-agent-xi.vercel.app) reads the Supabase fixture and replays customer actions in isolation. Its health endpoint reports PostgreSQL connected and MongoDB unconfigured. The saved MongoDB document and persistent PostgreSQL results come from the local database session shown in the video. [Verification details](verification.md) record this distinction and the 83 passing automated tests.

## LangSmith requirement

`python -m scripts.traces --share` ran on 28 December 2026 with `LANGSMITH_ENDPOINT=https://aws.api.smith.langchain.com` and published both fictional runs. It checked the actual run states before sharing: the successful run ended with the visit confirmed, and the failed run recorded `UnknownVisit: Visit 999 is not on the board`.

- [Successful workflow trace](https://aws.smith.langchain.com/public/8446e4f8-6b79-4606-87dd-d3309f2929d6/r): three turns confirm fictional visit 1 after a grounded inspection-fee answer. The public API replies with `Confirmed visit with policy lookup`, a recorded end time and no error.
- [Failed workflow trace](https://aws.smith.langchain.com/public/7617128c-deeb-444e-a82e-dfa626058518/r): the graph rejects fictional visit 999 before contact. The public API replies with `Rejected visit reference` and the `UnknownVisit` error from the validate node.

Both pages and their public run records were fetched without authentication after sharing. The keys stay in the private `.env` and are not committed.

The submission deliverables are now complete.
