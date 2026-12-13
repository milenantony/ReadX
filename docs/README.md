# ReadX project documentation

ReadX helps developers and computer science students keep up with the technology industry, including emerging tools, AI and IT incidents, company news, hiring, and layoffs.

| Document | Contents |
| --- | --- |
| [Roadmap](roadmap.md) | Completed work, the Day 11–20 plan, MVP milestones, and post-MVP ideas |
| [Architecture](architecture.md) | Application structure, database, and planned ingestion and AI processing |
| [Architecture diagrams](diagrams.md) | Full system context, runtime, authentication, data pipelines, database relationships, and deployment |
| [MVP specification](product-spec.md) | Product scope, user journeys, access rules, and MVP acceptance criteria |
| [Coverage plan](news-coverage.md) | News categories, source selection, attribution, and treatment of LinkedIn links |
| [Delivery plan](delivery-plan.md) | Phase dependencies, work packages, release checks, and open decisions |
| [API and data plan](api-data-plan.md) | Implemented and planned API contracts, data ownership, and consistency rules |
| [News ingestion runbook](news-ingestion.md) | Feed sources, import and scheduler commands, API examples, and troubleshooting |
| [Intelligence runbook](intelligence.md) | Article enrichment, Gemini setup, coverage scoring, trend reports, and background jobs |
| [Deployment runbook](deployment.md) | Production settings, HTTPS staging, worker operation, backups, and release checks |
| [Technology stack](technology-stack.md) | Tools in use, proposed additions, and deployment decisions |

**Current milestone:** Days 61–70 cover the local production rehearsal. ReadX has a searchable news feed, an Explore catalog, account preferences, bookmarks, cached article enrichment, and a coverage dashboard. The release stays local by choice. Live Gemini generation requires a configured credential.

See the [main README](../README.md) for local startup. See [local development](local-development.md) for WSL, tests, and publishing briefs.
