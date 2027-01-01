"""Streamlit interface for the context-aware SQL assistant."""
import json
import os
import streamlit as st
from openai import OpenAI

from config import load_settings
from src.ai.openai_provider import OpenAISQLProvider
from src.privacy.mappings import PseudonymMappings
from src.privacy.policy import PrivacyPolicy
from src.privacy.protection import restore_response
from src.sql.workflow import QueryWorkflow
from src.database.connection import test_connection

st.set_page_config(page_title="Context-Aware SQL Assistant", page_icon="▦", layout="wide")
settings = load_settings()

st.markdown("# Context-Aware SQL Assistant")
st.caption("Ask questions about the BankingMCPDemo database using validated SQL and protected results.")

with st.sidebar:
    st.subheader("System status")
    connected, message = test_connection(settings)
    st.success("SQL Server connected") if connected else st.error(message)
    st.write(f"Database: `{settings.database_name}`")
    st.write(f"Provider: `{settings.ai_provider}`")
    st.write(f"Model: `{settings.openai_model or 'not configured'}`")
    st.write("Privacy engine: enabled")
    st.divider()
    st.subheader("Example questions")
    examples = ["How many customers are active?", "Which customers have loans?", "What are the largest account balances?"]
    example = st.selectbox("Choose an example", ["—"] + examples)

question = st.text_area("Ask a database question", value="" if example == "—" else example, height=80, placeholder="For example: Which branches have the highest total account balance?")

if st.button("Ask", type="primary", disabled=not question.strip()):
    if not os.getenv("OPENAI_API_KEY") or not settings.openai_model:
        st.error("Configure OPENAI_API_KEY and OPENAI_MODEL in .env first.")
        st.stop()
    policy = PrivacyPolicy.from_file(settings.privacy_policy_path)
    mappings = PseudonymMappings()
    with st.status("Preparing database context", expanded=True) as status:
        try:
            status.write("Generating SQL from synthetic context...")
            result = QueryWorkflow(settings, OpenAISQLProvider(settings.openai_model), policy, mappings).run(question)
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

    left, right = st.columns([1, 1])
    with left:
        st.subheader("Generated SQL")
        st.code(result["sql"], language="sql")
        st.success(f"Validated and executed in {result['result']['duration_ms']} ms")
    with right:
        st.subheader("Protected result preview")
        st.dataframe(result["result"]["rows"], use_container_width=True)

    st.subheader("Answer")
    protected_json = json.dumps(result["result"]["rows"], default=str)
    prompt = f"Answer the user's question clearly using only these protected SQL results. Do not invent values. Question: {question}\nProtected results: {protected_json}"
    client = OpenAI()
    def stream_answer():
        stream = client.chat.completions.create(model=settings.openai_model, messages=[{"role": "system", "content": "You answer database questions from protected results."}, {"role": "user", "content": prompt}], stream=True)
        for chunk in stream:
            text = chunk.choices[0].delta.content if chunk.choices else None
            if text: yield text
    answer = st.write_stream(stream_answer)
    restored_answer = restore_response(answer, policy, mappings)
    st.session_state["last_answer"] = restored_answer
    if restored_answer != answer:
        st.markdown("**Final answer**")
        st.write(restored_answer)
