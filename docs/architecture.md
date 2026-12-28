# System and data flow

```mermaid
flowchart LR
 UI["React · TypeScript · Tailwind"] --> API["FastAPI · Pydantic"]
 API -->|persistent local turn| TX["Transaction + advisory lock"]
 API -->|public replay| D["Disposable board"]
 PG[("PostgreSQL")] -->|fresh snapshot| TX
 SB[("Supabase · read only")] --> D
 TX --> G["LangGraph"]
 D --> G
 G --> E["Rule-based extraction"]
 E -->|missing descriptive text only| M["Optional LangChain structured model"]
 E --> F["Validated facts"]
 M -->|quoted text| F
 F --> S["Scheduling rules"]
 G --> R["TF-IDF cosine retrieval"]
 R --> K[("10 service records")]
 G --> H["Human review"]
 G -->|local commit| PG
 H -->|local references| PG
 PG -->|pending event UUID| X["Retryable exporter"]
 X --> MD[("MongoDB · workflows")]
 G -. opt-in tracing .-> LS["LangSmith"]
```

[Generated agent graph](agent-flow.md) · [Integration design](integration.pdf) · [Database results](schedule-result.json)

## PostgreSQL relationships

```mermaid
erDiagram
    CUSTOMERS ||--|| PREFERENCES : controls
    CUSTOMERS ||--o{ VISITS : requests
    CUSTOMERS ||--o| WAITLIST : queues
    WAITLIST o|--o| VISITS : allocated
    TECHNICIANS ||--o{ AVAILABILITY : offers
    VISITS ||--o| SCHEDULE : reserves
    AVAILABILITY ||--o| SCHEDULE : permits
    VISITS ||--o{ RESPONSES : records
    RESPONSES ||--o| ESCALATIONS : opens
    VISITS ||--o{ ESCALATIONS : requires
    CUSTOMERS {
        int id PK
        text name
        text area
    }
    PREFERENCES {
        int customer_id PK,FK
        bool do_not_call
    }
    VISITS {
        int id PK
        int customer_id FK
        text status
        jsonb details
    }
    TECHNICIANS {
        int id PK
        text name
    }
    AVAILABILITY {
        int tech_id PK,FK
        date day PK
        int slot PK
    }
    SCHEDULE {
        int visit_id PK,FK
        int tech_id FK
        date day FK
        int slot FK
    }
    RESPONSES {
        uuid event_id PK
        int visit_id FK
        jsonb result
        bool exported
    }
    ESCALATIONS {
        uuid event_id PK,FK
        int visit_id FK
        text reason
        bool urgent
        text resolution
    }
    WAITLIST {
        int customer_id PK,FK
        int position UK
        int allocated_visit FK
    }
```

The schedule foreign key consists of all three availability fields. All windows last two hours. We prohibit arbitrary starts. If visits had different lengths, uniqueness of the start alone would be insufficient.

## Failure boundaries

| Failure | Outcome | Recovery |
|---|---|---|
| Unavailable PostgreSQL | 503 and transaction rollback | Retry the same event UUID |
| Duplicate event | Original response, or 409 for changed input | Check the stored event |
| Model timeout or malformed facts | Error reason and human queue | Operator reads source text |
| Empty or failed retrieval | No fabricated price | Coordinator checks the service request |
| MongoDB outage | SQL stays committed with exported=false | Next turn or explicit export retry |
| Operator resolves a review | Return to pending only after all cases close | Ask again for confirmation, respecting opt-out |

The public server uses the same graph with an in-memory board and a list of up to 32 events per request. Replaying the session recreates node timestamps. No durable audit log is claimed for that path. The diagram shows the separate persistent path used in the video.
