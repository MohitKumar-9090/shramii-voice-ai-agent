from pathlib import Path
import json
from datetime import datetime, timezone
from backend.scenarios import scenario
from backend.workflow import graph

docs = Path("docs")
docs.mkdir(exist_ok=True)
rows = [scenario(i) for i in range(1, 9)]
lines = [
    "# Scenario execution",
    "",
    datetime.now(timezone.utc).isoformat(timespec="seconds")
    + " · Fresh in-memory booking fixture per case. Each event invokes the compiled graph.",
    "",
    "| Case | Input | Expected | Observed | Result |",
    "|---|---|---|---|---|",
]
for r in rows:
    actions = " → ".join(x["turn"]["text"] or x["turn"]["kind"] for x in r["events"])
    lines.append(
        f"| {r['id']} | {actions} | {r['expected']} | {r['actual']} | {'Pass' if r['passed'] else 'Fail'} |"
    )
for r in rows:
    lines += ["", f"## {r['id']}. {r['name']}", ""]
    for e in r["events"]:
        lines += [
            e["message"],
            "",
            e["reason"],
            "",
            " → ".join(x["node"] for x in e["logs"]),
            "",
        ]
(docs / "scenarios.md").write_text("\n".join(lines), encoding="utf8")
(docs / "scenario-log.json").write_text(
    json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf8"
)
(docs / "agent-flow.md").write_text(
    "# LangGraph routes\n\nGenerated from the compiled graph by `python -m scripts.report`. Dashed arrows represent conditional routes.\n\n```mermaid\n"
    + graph.get_graph().draw_mermaid()
    + "\n```\n",
    encoding="utf8",
)
assert all(r["passed"] for r in rows)
print("8 scenarios passed")
