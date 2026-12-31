# Architecture

```mermaid
flowchart LR
    U[User] --> UI[Streamlit UI]
    UI --> WF[Query workflow]
    WF --> CTX[Relevant synthetic context]
    CTX --> PARQ[(Local Parquet dataset)]
    WF --> AI[Configurable AI provider]
    AI --> VAL[SQLGlot read-only validator]
    VAL --> SQL[(Original SQL Server)]
    SQL --> PRIV[Python privacy engine]
    PRIV --> AI
    PRIV --> UI
    MCP[MCP stdio server] --> CTX
    MCP --> VAL
    MCP --> SQL
```

Synthetic data is used only for schema-aware context and SQL generation. Validated SQL executes against the original database in read-only mode. Query results are protected in Python before AI interpretation. Pseudonym mappings remain in the local Python process and are never exposed through MCP or sent to OpenAI.
