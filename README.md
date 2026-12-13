# Enterprise AI Search

**Secure Multi-Agent Enterprise Knowledge Hub**  
Design version: 0.1 | Status: Proposed architecture; implementation in progress

## 1. Business objective

Employees in a large insurance organisation spend time searching across policy documents, technical runbooks, internal knowledge bases and Jira tickets to find reliable information.

Build a single conversational application that helps employees find relevant information, resolve technical issues and retrieve live ticket details while respecting their access permissions.

**Expected business outcomes:**
- Reduce the time employees spend searching for information and resolving issues.
- Provide consistent, traceable answers from authorised sources.
- Reduce repetitive support requests and unnecessary manual work.
- Support multiple departments through a shared platform.

Business success will be measured using task completion rate, time to find a correct answer and employee feedback. Improvement targets will be set after collecting a baseline.

### End users

| User | Use case | Example query |
|---|---|---|
| Claims officer | Search insurance policies and claims procedures | What documents are required for a theft claim? |
| Customer support employee | Answer policy and coverage questions | Does comprehensive insurance cover windscreen damage? |
| Developer | Search technical documents and Jira tickets | Have we seen this API timeout before? |
| IT support engineer | Troubleshoot incidents and check ticket status | What is the status of IT-102? |

### Scope

- **In scope:** Internal document search, IT troubleshooting, read-only Jira integration, public web search, multi-turn conversations and department-specific access control.
- **Out of scope (initial release):** Live customer claims processing, automated claim decisions, Jira write operations and unrestricted cross-department access.

## 2. ML objective

Build a grounded question-answering and retrieval system that identifies the user's intent, selects the appropriate data sources, retrieves authorised evidence and generates an accurate answer with citations. The system should ask for clarification or abstain when evidence is insufficient.

Optimise answer quality, retrieval quality, routing accuracy, inference latency and computational cost without compromising security.

| ML task | Evaluation metric | Initial target* |
|---|---|---|
| Intent / agent routing | Macro F1 (multi-label routing) | ≥ 0.90 |
| Document retrieval | Recall@5 of labelled relevant documents | ≥ 0.85 |
| Answer generation | Correctness on answerable questions | ≥ 85% |
| Grounding | Supported factual claims / factual claims | ≥ 95% |
| Citation quality | Citation precision | ≥ 95% |
| Unanswerable questions | Correct abstention rate | ≥ 90% |
| Multi-turn memory | Follow-up context resolution accuracy | ≥ 90% |
| Jira tool calling | Correct tool and arguments | ≥ 95% |

*Proposed targets, not achieved results. Use labelled evaluation cases, separate development and held-out test sets, and record a baseline before tuning. Report metrics by use case and language. Human-reviewed examples should calibrate automated evaluators.*

## 3. Functional requirements

| ID | Requirement |
|---|---|
| FR-01 | Authenticate employees using an OIDC identity provider. Enforce role, document and Jira project permissions on the server. |
| FR-02 | Ingest and index enterprise documents with source, version, department and access metadata. Support updates and deletion. |
| FR-03 | Retrieve relevant authorised documents and generate grounded answers with source citations. |
| FR-04 | Route queries to Knowledge, Jira or Web agents, or a combination of agents when required. |
| FR-05 | Retrieve live Jira ticket details, status and historical issues using read-only tools exposed through MCP. |
| FR-06 | Search public information when needed, without exposing confidential enterprise data to external services. |
| FR-07 | Maintain conversation history, resolve follow-up questions and manage context within a token budget. |
| FR-08 | Support English, Danish, Norwegian and Swedish; translate queries and responses where needed. |
| FR-09 | Validate inputs, retrieved content, tool calls and outputs for safety, PII leakage and prompt injection. |
| FR-10 | Reuse eligible cached results and invalidate them when source data or permissions change. |
| FR-11 | Record safe execution traces, operational metrics and evaluation results. |
| FR-12 | Return a safe fallback, clarification or partial answer when information is unavailable or a dependency fails. |

### Access model (initial proposal)

| Role | General knowledge | Insurance documents | IT documents | Jira projects |
|---|---|---|---|---|
| Claims / Customer support | Yes | Authorised only | No | No |
| Developer / IT support | Yes | No by default | Authorised only | Assigned projects only |

Access is denied by default. Roles grant eligibility; document-level and project-level permissions determine actual access. A router or LLM must never be the authority for access decisions.

## 4. Non-functional requirements and service objectives

The following are initial **service-level objectives (SLOs)** for a deployed demo, not contractual SLAs or measured production results. Revise them after baseline testing and agree on infrastructure and workload assumptions.

| Category | Requirement / proposed SLO |
|---|---|
| Availability | ≥ 99.5% monthly successful availability for eligible requests, once continuously deployed. |
| Latency | p95 end-to-end ≤ 8 s for knowledge queries; ≤ 15 s for Jira, web or combined queries. |
| Scalability | Support 10 concurrent users initially; test larger loads and document indexing up to 100k documents incrementally. |
| Reliability | Bound retries and timeouts; handle unavailable dependencies without fabricating answers. |
| Security | Validate tokens and enforce source permissions before retrieval, tool execution and cache reuse. |
| Privacy | No sensitive data in external search requests or unredacted external traces; define retention and deletion policies. |
| Isolation | Zero observed unauthorised disclosures in the held-out access-control and cache-isolation test suite. |
| Observability | Track end-to-end and per-node latency, errors, token usage, cache hits and inference throughput. |
| Maintainability | Modular agents, versioned configuration, automated tests, reproducible deployment and evaluation regression checks. |

**Performance test conditions:** warm inference service, 10 concurrent users, representative mixed workload, up to 250 generated answer tokens. Measure cache hits and misses separately; report hardware, model, dataset size, p50/p95 latency and request success rate. Availability is assessed only for a continuously deployed service. Security constraints take precedence over latency targets.

## 5. Proposed architecture

```mermaid
flowchart TD
    UI[React frontend] --> API[FastAPI backend]
    IDP[OIDC identity provider] -.-> API
    API --> AUTH[Authentication and access context]
    AUTH --> IN[Input guardrails]
    IN -->|Allowed| MEM[Load memory and contextualise query]
    IN -->|Blocked| SAFE[Safe response]
    MEM --> ROUTER[Supervisor / intent router]
    ROUTER -->|Simple query| SIMPLE[Simple response]
    ROUTER -->|Supported query| CACHE{Eligible cache hit?}
    ROUTER -->|Unsupported| SAFE
    CACHE -->|Hit| OUT[Output guardrails]
    CACHE -->|Miss or bypass| DISPATCH[Authorised agent dispatch]
    DISPATCH -->|Internal knowledge| K[Knowledge agent / Corrective RAG]
    DISPATCH -->|Live tickets| J[Jira agent]
    DISPATCH -->|Public research| W[Web agent]
    K <--> VDB[(Milvus: ACL-filtered retrieval)]
    J <--> MCP[Jira MCP server]
    MCP <--> JIRA[Jira Cloud REST API]
    W <--> WEB[Tavily: sanitised web search]
    K --> SYN[Synthesis and citations]
    J --> SYN
    W --> SYN
    SYN --> OUT
    SIMPLE --> OUT
    OUT -->|Valid| SAVE[Update memory and eligible cache]
    OUT -->|Unsafe or unsupported| SAFE
    SAVE --> RESPONSE[Return response]
    SAFE --> RESPONSE
```

The supervisor can dispatch one agent or multiple agents. For combined requests, the synthesis node waits for the selected branches and combines their evidence. Authorisation is enforced at each data access boundary. Translation happens during query preparation and before final output validation.

### Shared services

| Component | Technology / decision | Purpose |
|---|---|---|
| Orchestration | LangGraph | Stateful workflow, conditional routing and parallel agent execution. |
| Identity | Microsoft Entra ID if available; otherwise Keycloak | Standards-based authentication and role claims. |
| Memory | PostgreSQL + persistent LangGraph checkpoints | Durable conversation history, recent messages and summaries. |
| Retrieval | Milvus | Dense search initially; hybrid retrieval and reranking after baseline evaluation. |
| Caching | Redis | Permission-aware retrieval and eligible exact/semantic response caching. |
| Model serving | Ollama (local); vLLM (GPU benchmark/deployment) | Development inference and concurrent production-style serving. |
| Guardrails | PII detector (e.g. Presidio), safety checks and deterministic validation | Protect data and validate tool calls and responses. |
| Observability | LangSmith; Prometheus and Grafana | Trace and evaluate AI workflows; monitor infrastructure and serving. |

### Document ingestion

```mermaid
flowchart LR
    A[Enterprise documents] --> B[Parse and validate]
    B --> C[Metadata and access labels]
    C --> D[Chunk and embed]
    D --> E[(Milvus)]
    C --> F[(PostgreSQL document registry)]
```

Start with batch ingestion. Introduce a background worker and job queue when document uploads or reindexing must run independently of the chat API.

### Example multi-agent request

**Query:** The claims portal returns HTTP 503. Have we seen this before, and how can I resolve it?

Knowledge agent retrieves the technical runbook; Jira agent retrieves related historical incidents and resolutions. The synthesis node combines both sources into a cited troubleshooting answer, without accessing confidential customer claims.

## 6. Data and evaluation strategy

| Dataset / source | Purpose |
|---|---|
| Permitted insurance policy documents | Insurance knowledge retrieval and coverage questions. |
| Synthetic IT runbooks and incident records | Consistent troubleshooting scenarios. |
| Synthetic tickets in a demo Jira Cloud workspace | Live API/MCP and multi-agent integration tests. |
| EnterpriseRAG-Bench (candidate) | Separate enterprise-scale retrieval benchmark, subject to verifying licence, schema and relevance. |

Use a separate benchmark workspace for unrelated enterprise data. Do not mix fictional organisations or use real client/customer information.

Start with 20–50 labelled questions covering insurance, IT, Jira, combined queries, follow-ups, unanswerable requests and access-control failures. Expand as new capabilities are added. Track quality, latency and cost per successful task through repeatable evaluations.

## 7. Implementation roadmap

| Phase | Deliverable / exit criterion |
|---|---|
| 1. Foundation | Run existing application; verify dependencies; fix missing Jira route, stale state and ingestion bugs; add smoke tests. |
| 2. Identity and access | Verify Entra or switch to Keycloak; enforce document/project ACLs and scoped cache keys; test isolation. |
| 3. Baseline and observability | Enable redacted LangSmith traces; create evaluation dataset; record initial quality and latency. |
| 4. Data ingestion | Add insurance/IT corpus, metadata and versioning; validate ingestion; progressively scale a separate benchmark corpus. |
| 5. Memory | Add durable checkpoints, context trimming and summarisation; test restart recovery and follow-ups. |
| 6. Guardrails | Complete input, retrieved-content, tool and output validation; run adversarial and PII tests. |
| 7. Jira and MCP | Create demo Jira workspace; populate tickets; register Jira agent and enforce read-only project access. |
| 8. Multi-agent collaboration | Support combined Knowledge + Jira requests and evidence synthesis; evaluate combined tasks. |
| 9. Advanced RAG | Compare dense vs hybrid search, reranking and retrieval grading using held-out evaluations. |
| 10. Model routing | Compare lightweight classifier with LLM supervisor; adopt confidence-based routing only if beneficial. |
| 11. Caching | Evaluate safe exact/semantic caching, invalidation, hit rate, latency and incorrect reuse. |
| 12. vLLM serving | Deploy on compatible GPU hardware; compare throughput and latency with Ollama under equivalent conditions. |
| 13. Production readiness | Add metrics dashboards, load tests, resilience, CI/CD and deployment documentation; review SLOs. |

**Current milestone:** Phase 1 — establish a working baseline. Later phases depend on evaluation results; do not add complexity without a measured or demonstrated need.

## 8. Open decisions

- Confirm Entra tenant availability before choosing an identity provider.
- Verify EnterpriseRAG-Bench suitability and obtain a representative corpus.
- Select the lightweight routing model using evaluation results.
- Select inference hardware and model configuration before vLLM benchmarking.
- Finalise service targets, retention rules and cache eligibility after baseline measurements.
