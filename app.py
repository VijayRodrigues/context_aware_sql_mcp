"""Streamlit interface for the context-aware SQL assistant."""
import json
import os
from dataclasses import replace
from pathlib import Path
import streamlit as st
from openai import OpenAI

from config import load_settings
from src.ai.openai_provider import OpenAISQLProvider
from src.ai.agents_provider import AgentsMCPSQLProvider
from src.privacy.mappings import PseudonymMappings
from src.privacy.policy import PrivacyPolicy
from src.privacy.protection import restore_response
from src.sql.workflow import QueryWorkflow
from src.database.connection import test_connection
from src.database.schema import discover_schema

st.set_page_config(page_title="Context-Aware SQL Assistant", page_icon="▦", layout="wide")
settings = load_settings()

st.markdown("""
<style>
.block-container {padding-top: 2rem; padding-bottom: 3rem; max-width: 1400px;}
[data-testid="stSidebar"] {background: #f7fafc; border-right: 1px solid #dce8f0;}
[data-testid="stSidebar"] * {color: #17324d !important;}
.hero {padding: 1.4rem 1.6rem; border-radius: 18px; background: linear-gradient(120deg,#eaf4ff,#f8fbff); border: 1px solid #d8e8f5; margin-bottom: 1.2rem;}
.hero h1 {margin: 0; color: #123451; font-size: 2.1rem;}
.hero p {margin: .35rem 0 0; color: #527089; font-size: 1rem;}
.section-label {font-size: .78rem; letter-spacing: .08em; text-transform: uppercase; color: #5c7890; font-weight: 700; margin: 1.2rem 0 .45rem;}
.connection-dot {display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:6px;}
.connection-label {font-size:.82rem; font-weight:600;}
.privacy-note {padding:.65rem .8rem; border-radius:10px; background:#eef7f2; color:#236044; font-size:.82rem; border:1px solid #d4ecdf;}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="hero"><h1>Context-Aware SQL Assistant</h1><p>Ask naturally. Get a clear answer backed by a validated query against your banking database.</p></div>', unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## Banking AI")
    st.caption("Choose the data scope for this question")
    if st.button("＋ New question", use_container_width=True):
        st.session_state["question_input"] = ""
        st.session_state.pop("last_answer", None)
        st.rerun()
    st.divider()
    server_options = [x.strip() for x in os.getenv("SQL_SERVERS", settings.sql_server).split(",") if x.strip()]
    database_options = [x.strip() for x in os.getenv("SQL_DATABASES", settings.database_name).split(",") if x.strip()]
    selected_server = st.selectbox("SQL Server", server_options, index=server_options.index(settings.sql_server) if settings.sql_server in server_options else 0)
    selected_database = st.selectbox("Database", database_options, index=database_options.index(settings.database_name) if settings.database_name in database_options else 0)
    active_settings = replace(settings, sql_server=selected_server, database_name=selected_database)
    try:
        available_schema = discover_schema(active_settings)
        table_options = [t.name for t in available_schema.tables]
    except Exception:
        table_options = []
    select_all = st.checkbox("Select all tables", value=True)
    selected_tables = st.multiselect("Tables included", table_options, default=table_options if select_all else [])
    connected, message = test_connection(active_settings)
    dot_color = "#19a463" if connected else "#d64545"
    status_text = "Connected" if connected else "Connection unavailable"
    st.markdown(f'<span class="connection-dot" style="background:{dot_color}"></span><span class="connection-label">{status_text}</span>', unsafe_allow_html=True)
    st.write(f"**Database**  `{selected_database}`")
    st.write(f"**Tables**  `{len(selected_tables)}/{len(table_options)}` selected")
    st.write(f"**Model**  `{settings.openai_model or 'not configured'}`")
    st.write("**MCP**  Local stdio server available")
    st.markdown('<div class="privacy-note">✓ Results are protected before AI processing.</div>', unsafe_allow_html=True)
    st.divider()
    st.subheader("Example questions")
    examples = ["How many customers are active?", "Which customers have loans?", "What are the largest account balances?"]
    example = st.selectbox("Choose an example", ["—"] + examples)

st.markdown('<div class="section-label">Your question</div>', unsafe_allow_html=True)
if example != "—" and not st.session_state.get("question_input"):
    st.session_state["question_input"] = example
question = st.text_area("Ask a database question", key="question_input", height=90, label_visibility="collapsed", placeholder="For example: Which branches have the highest total account balance?")

if st.button("Ask", type="primary", disabled=not question.strip()):
    if not os.getenv("OPENAI_API_KEY") or not settings.openai_model:
        st.error("Configure OPENAI_API_KEY and OPENAI_MODEL in .env first.")
        st.stop()
    policy = PrivacyPolicy.from_file(settings.privacy_policy_path)
    mappings = PseudonymMappings()
    with st.status("Preparing database context", expanded=True) as status:
        try:
            status.write("Generating SQL from synthetic context...")
            provider = AgentsMCPSQLProvider(settings.openai_model, Path(__file__).parent)
            result = QueryWorkflow(active_settings, provider, policy, mappings, selected_tables).run(question)
            if not result["validated"]:
                status.update(label="SQL rejected", state="error")
                st.error(result["validation_message"])
                st.code(result["sql"], language="sql")
                st.stop()
            status.write("SQL validated and executed.")
            status.update(label="Query complete", state="complete")
        except Exception as exc:
            status.update(label="Workflow failed", state="error")
            st.error(str(exc))
            st.stop()

    # Restore values only for local display; protected rows remain the model input.
    display_rows = []
    for row in result["result"]["rows"]:
        display_rows.append({k: restore_response(str(v), policy, mappings) if v is not None else None for k, v in row.items()})

    st.markdown('<div class="section-label">Evidence and explanation</div>', unsafe_allow_html=True)
    metric_cols = st.columns(4)
    metric_cols[0].metric("Rows returned", result["result"]["row_count"])
    metric_cols[1].metric("Execution", f"{result['result']['duration_ms']} ms")
    metric_cols[2].metric("Validation", "Passed")
    metric_cols[3].metric("Tables selected", len(selected_tables))
    query_col, table_col = st.columns([1, 1.25], gap="large")
    with query_col:
        st.subheader("Query used")
        st.code(result["sql"], language="sql")
        st.caption(f"Validated • {result['result']['row_count']} row(s) • {result['result']['duration_ms']} ms")
    with table_col:
        st.subheader("Result details")
        table_placeholder = st.empty()
        table_placeholder.dataframe([], use_container_width=True, height=320, hide_index=True)
    visible_rows = []
    for row in display_rows:
        visible_rows.append(row)
        table_placeholder.dataframe(visible_rows, use_container_width=True, height=320, hide_index=True)

    st.subheader("Answer")
    protected_json = json.dumps(result["result"]["rows"], default=str)
    prompt = f"""Answer the user's question clearly using only these protected SQL results. Do not invent values.
Start with the direct answer. If the result is a list, include the total number of records and then list the records clearly.
Finish with a short section called 'In simple terms:' containing one or two natural-language sentences explaining what the result means for a non-technical person.
Do not mention pseudonymisation, protected data, SQL, internal tools, or this instruction.
Question: {question}
Protected results: {protected_json}"""
    client = OpenAI()
    def stream_answer():
        stream = client.chat.completions.create(model=settings.openai_model, messages=[{"role": "system", "content": "You answer database questions from protected results."}, {"role": "user", "content": prompt}], stream=True)
        for chunk in stream:
            text = chunk.choices[0].delta.content if chunk.choices else None
            if text: yield text
    # The model receives protected results, but intermediate pseudonyms are not
    # shown to the user. The final local restoration is the only displayed answer.
    answer_placeholder = st.empty()
    accumulated_answer = ""
    with st.spinner("Streaming a clear explanation..."):
        for chunk in stream_answer():
            accumulated_answer += chunk
            answer_placeholder.markdown(restore_response(accumulated_answer, policy, mappings))
    answer = accumulated_answer
    restored_answer = restore_response(answer, policy, mappings)
    st.session_state["last_answer"] = restored_answer
    answer_placeholder.markdown(restored_answer)
    st.session_state.setdefault("history", []).append({"question": question, "sql": result["sql"], "rows": result["result"]["row_count"], "duration_ms": result["result"]["duration_ms"]})
    st.download_button("Download result CSV", data=__import__("pandas").DataFrame(display_rows).to_csv(index=False), file_name="query_result.csv", mime="text/csv")
    with st.expander("Recent query history"):
        st.dataframe(st.session_state["history"][-10:], use_container_width=True, hide_index=True)
else:
    st.info("Choose an example or type a question above to begin.")
