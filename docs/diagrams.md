# ReadX architecture diagrams

The full MVP diagrams show the intended architecture. [The roadmap](roadmap.md) tracks which part is implemented.

## Full MVP system

```mermaid
flowchart LR
    Reader["Developer or CS student"] --> UI["React web app"]
    UI -->|"HTTPS REST and session cookie"| API
    Operator["ReadX operator"] -->|"Configure sources and trigger imports"| Jobs
    subgraph ReadX["ReadX backend"]
        API["FastAPI REST API"]
        Accounts["Accounts and sessions"]
        News["News and search"]
        Tech["Technology catalog and personalization"]
        Bookmarks["Bookmarks"]
        Trends["Trend queries"]
        Jobs["Scheduled jobs and manual commands"]
        Import["RSS ingestion"]
        AI["Article classification and summaries"]
        TrendJob["Daily trend aggregation"]
        API --> Accounts & News & Tech & Bookmarks & Trends
        Jobs --> Import & AI & TrendJob
    end
    Import -->|"Fetch RSS"| Publishers["Technology publishers"]
    AI -->|"Request structured output"| Gemini["Gemini API"]
    Accounts & News & Tech & Bookmarks & Trends --> DB[("PostgreSQL")]
    Import & AI & TrendJob --> DB
    UI -->|"Open original article"| Publishers
```

## Current local runtime

```mermaid
flowchart LR
    Browser["Browser on Windows"]
    subgraph WSL["Ubuntu WSL"]
        Vite["Vite dev server"]
        Postgres[("PostgreSQL development and test databases")]
    end
    subgraph Windows["Windows workspace"]
        API["Uvicorn and FastAPI in .venv"]
        Env["Local .env"]
        Migrations["Alembic"]
    end
    Browser -->|"127.0.0.1:5173"| Vite
    Vite -->|"/api through the Windows WSL adapter"| API
    Env -->|"DATABASE_URL"| API
    Env --> Migrations
    API -->|"127.0.0.1:55432"| Postgres
    Migrations --> Postgres
```

## Account and session flow

```mermaid
sequenceDiagram
    actor Reader
    participant UI as React app
    participant API as FastAPI
    participant DB as PostgreSQL
    Reader->>UI: Register
    UI->>API: POST /api/auth/register
    API->>DB: Save account and Argon2 password hash
    API-->>UI: 201 and public account fields
    Reader->>UI: Sign in
    UI->>API: POST /api/auth/login
    API->>DB: Load account and stored password hash
    Note over API: Verify password with Argon2
    API->>DB: Store session token hash and expiry
    API-->>UI: Set HTTP-only session cookie
    UI->>API: GET /api/auth/me with cookie
    API->>DB: Look up session and check expiry
    API-->>UI: Account data or 401
    Reader->>UI: Sign out
    UI->>API: POST /api/auth/logout
    API->>DB: Revoke the session
    API-->>UI: Clear cookie
```

## Article lifecycle

```mermaid
flowchart TD
    Trigger["Manual import or scheduled run"] --> Fetch["Fetch enabled RSS feeds"]
    Fetch -->|"Fetch succeeds"| Parse["Parse and validate individual entries"]
    Fetch -->|"Timeout or invalid feed"| Failure["Record source failure and continue with other feeds"]
    Parse --> Normalize["Normalize URLs, dates, and article metadata"]
    Normalize --> Upsert["Persist article using canonical URL uniqueness"]
    Upsert --> Feed["Available through the news API"]
    Upsert -->|"New article"| Rules["Apply rules-based technology tagging"]
    Rules --> AI["Generate and cache AI enrichment when enabled"]
    Rules --> Personalized["Use tags for personalized results"]
    Rules --> Daily["Compute daily coverage snapshots"]
    Daily --> Charts["Serve historical trend charts"]
```

## MVP data relationships

The account, session, news source, article, tag, enrichment, trend, and bookmark tables exist today.

```mermaid
erDiagram
    USERS ||--o{ LOGIN_SESSIONS : opens
    USERS ||--o{ BOOKMARKS : saves
    USERS ||--o{ USER_TAGS : selects
    NEWS_SOURCES ||--o{ ARTICLES : publishes
    ARTICLES ||--o{ ARTICLE_TAGS : has
    TAGS ||--o{ ARTICLE_TAGS : classifies
    TAGS ||--o{ USER_TAGS : follows
    ARTICLES ||--o{ BOOKMARKS : appears_in
    ARTICLES ||--o| ARTICLE_ENRICHMENTS : has
    TAGS ||--o{ TREND_SNAPSHOTS : measured_by
```

## Public deployment topology

```mermaid
flowchart LR
    Browser["Reader browser"] -->|"HTTPS"| Web["Frontend host"]
    Web -->|"Same-origin /api routing"| API["FastAPI host"]
    API --> DB[("Managed PostgreSQL")]
    Scheduler["One active scheduler"] --> DB
    Scheduler --> RSS["Publisher RSS endpoints"]
    Scheduler --> AI["Gemini API"]
    Deploy["Deployment workflow"] -->|"Alembic upgrade before rollout"| DB
    API & Scheduler --> Logs["Application logs and job status"]
```

The same-origin route preserves the current cookie-based browser flow. Production provider selection and the scheduler's hosting arrangement are decisions for Phase 7.
