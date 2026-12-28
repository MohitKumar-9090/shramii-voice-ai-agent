# Submission deliverables

Audited on 28 December 2026 against the assignment PDF attached to the original HR email. The email attachment matches the local assignment PDF by SHA-256. All customer records used in the demonstration and trace fixtures are fictional.

| Deliverable | Evidence | Status |
|---|---|---|
| Public code and setup | [Repository](https://github.com/MohitKumar-9090/shramii-voice-ai-agent), [README](../README.md) and [.env.example](../.env.example) | Available |
| Three-minute narrated English demo | [Download MP4](https://github.com/MohitKumar-9090/shramii-voice-ai-agent/releases/download/v1.2.0/Shramii-Demo-Final.mp4), [transcript](demo-script.md) and [subtitles](demo.srt) | Available |
| Successful hosted LangSmith workflow trace | [Trace runner](../scripts/traces.py) confirms a visit after a policy lookup | Pending authentication |
| Failed hosted LangSmith workflow trace | The trace runner submits fictional visit 999 and expects `UnknownVisit` | Pending authentication |
| Agent flow diagram | [Compiled LangGraph routes](agent-flow.md) | Available |
| One-page integration design | [Integration PDF](integration.pdf) | Available, one page |
| All eight mandatory scenarios | [Results](scenarios.md) and [turn-by-turn execution records](scenario-log.json) | Eight passed |
| At least ten valid JSONL examples | [Training examples](../datasets/training_examples.jsonl) | Fifteen English, Hindi and Hinglish examples |
| PostgreSQL schema and technician query | [Schema](../supabase/migrations/20261227152316_dispatch.sql), [query](../database/tomorrow.sql) and [returned rows](schedule-result.json) | Available |
| MongoDB document and human handoff query | [Saved document](mongo-document.json) and [query](../database/handoffs.js) | Available |

The [live application](https://shramii-voice-ai-agent-xi.vercel.app) reads the Supabase fixture and replays customer actions in isolation. Its health endpoint reports PostgreSQL connected and MongoDB unconfigured. The saved MongoDB document and persistent PostgreSQL results come from the local database session shown in the video. [Verification details](verification.md) record this distinction and the 83 passing automated tests.

## LangSmith requirement

The sharing attempt stopped before execution with `Set LANGSMITH_API_KEY in the private environment.` No LangSmith API key is configured in the project environments or current process, and no connected LangSmith plugin is available. Neither required public hosted trace exists yet. Local execution logs do not satisfy this requirement.

When authentication is available, `python -m scripts.traces --share` executes both fixtures, checks their actual success and failure states, shares the runs and verifies the public pages and run data through an independent unauthenticated client. Both resulting links must be added to the README and submission reply only after that verification succeeds.

The submission remains incomplete until both public trace links are verified.
