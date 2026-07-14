"""
Streamlit dashboard for the AI Agent CRM Integration Prototype.

Run from the project root after starting FastAPI:

    streamlit run app/streamlit_app.py
"""

import sys
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src import agent, api_client  # noqa: E402


st.set_page_config(
    page_title="AI Agent CRM Integration Prototype",
    page_icon="🤖",
    layout="wide",
)


def check_api_status() -> bool:
    try:
        response = api_client.health_check()
        return response.get("status") == "ok"
    except requests.RequestException:
        return False


def format_customer_table(rows: list[dict]) -> pd.DataFrame:
    dataframe = pd.DataFrame(rows)

    preferred_columns = [
        "customer_id",
        "name",
        "plan_type",
        "account_status",
        "monthly_spend",
        "outstanding_balance",
        "overdue",
        "support_ticket_count",
        "risk_level",
    ]

    available_columns = [
        column
        for column in preferred_columns
        if column in dataframe.columns
    ]

    return dataframe[available_columns]


st.title("🤖 AI Agent CRM Integration Prototype")

st.caption(
    "A local, rules-based CRM workflow that converts plain-English "
    "requests into controlled FastAPI calls over synthetic customer data."
)


with st.sidebar:
    st.header("System Status")

    api_is_running = check_api_status()

    if api_is_running:
        st.success("FastAPI backend connected")
    else:
        st.error("FastAPI backend unavailable")

    st.markdown("**API address**")
    st.code("http://127.0.0.1:8000")

    st.markdown("**Architecture**")
    st.write(
        "Streamlit → Rules-based agent → API client → "
        "FastAPI → SQLite"
    )

    st.markdown("---")

    st.caption(
        "All customer access and audit logging are handled "
        "through controlled API endpoints."
    )


agent_tab, overdue_tab, audit_tab = st.tabs(
    [
        "Agent Workflow",
        "Overdue Customers",
        "Audit Logs",
    ]
)


with agent_tab:
    st.header("Run an Agent Request")

    st.write(
        "Enter a supported request. The agent detects the intent, "
        "selects an approved tool, calls the API, and records the action."
    )

    examples = [
        "show overdue customers",
        "summarise customer CUST001",
        "find customer Sarah",
        "check API health",
        "show audit logs",
    ]

    st.markdown("**Example requests**")

    example_columns = st.columns(3)

    for index, example in enumerate(examples):
        example_columns[index % 3].code(example)

    user_request = st.text_input(
        "Request",
        placeholder="Example: summarise customer CUST001",
    )

    run_agent_button = st.button(
        "Run agent",
        type="primary",
    )

    if run_agent_button:
        if not user_request.strip():
            st.warning("Enter a request before running the agent.")

        elif not api_is_running:
            st.error(
                "The FastAPI backend is not running. Start it with:\n\n"
                "`uvicorn src.main_api:app --reload`"
            )

        else:
            with st.spinner("Processing request..."):
                try:
                    response = agent.run_agent(user_request)

                except requests.RequestException as exc:
                    st.error(
                        "The agent could not reach the FastAPI backend.\n\n"
                        f"Error: {exc}"
                    )

                except Exception as exc:
                    st.error(
                        f"Unexpected error: {exc}"
                    )

                else:
                    st.session_state["latest_agent_response"] = response

    response = st.session_state.get(
        "latest_agent_response"
    )

    if response:
        st.markdown("---")
        st.subheader("Agent Decision")

        decision_col1, decision_col2, decision_col3, decision_col4 = (
            st.columns(4)
        )

        decision_col1.metric(
            "Detected intent",
            response["detected_intent"],
        )

        decision_col2.metric(
            "Selected tool",
            response["selected_tool"],
        )

        decision_col3.metric(
            "Workflow status",
            response["status"],
        )

        decision_col4.metric(
            "Audit status",
            response.get(
                "audit_status",
                "unknown",
            ),
        )

        if response["status"] == "success":
            st.success("Request completed successfully.")
        elif response["status"] == "no_matching_tool":
            st.warning(
                "The request did not match an approved tool."
            )
        else:
            st.error("The request failed.")

        st.subheader("Result")

        result = response["result"]

        if (
            isinstance(result, dict)
            and isinstance(result.get("results"), list)
        ):
            rows = result["results"]

            if rows:
                result_table = pd.DataFrame(rows)

                if "customer_id" in result_table.columns:
                    result_table = format_customer_table(
                        rows
                    )

                st.dataframe(
                    result_table,
                    use_container_width=True,
                    hide_index=True,
                )

                st.caption(
                    f"{len(rows)} record(s) returned."
                )
            else:
                st.info("No records were returned.")

        elif (
            isinstance(result, dict)
            and "summary" in result
        ):
            st.info(result["summary"])

            with st.expander(
                "View full customer record"
            ):
                st.json(result.get("details", {}))

        else:
            st.json(result)


with overdue_tab:
    st.header("Overdue Customer Review")

    st.write(
        "Retrieve customers currently marked as overdue, "
        "ordered by outstanding balance."
    )

    if st.button(
        "Load overdue customers",
        key="load_overdue",
    ):
        if not api_is_running:
            st.error(
                "The FastAPI backend is not running."
            )

        else:
            try:
                overdue_data = (
                    api_client.get_overdue_customers()
                )

                st.session_state["overdue_customers"] = (
                    overdue_data.get("results", [])
                )

            except requests.RequestException as exc:
                st.error(
                    f"Could not load overdue customers: {exc}"
                )

    overdue_rows = st.session_state.get(
        "overdue_customers"
    )

    if overdue_rows is not None:
        if overdue_rows:
            overdue_dataframe = format_customer_table(
                overdue_rows
            )

            total_overdue = len(overdue_dataframe)

            total_balance = overdue_dataframe[
                "outstanding_balance"
            ].sum()

            high_risk_count = (
                overdue_dataframe["risk_level"]
                .eq("High")
                .sum()
            )

            metric_col1, metric_col2, metric_col3 = (
                st.columns(3)
            )

            metric_col1.metric(
                "Overdue customers",
                total_overdue,
            )

            metric_col2.metric(
                "Outstanding balance",
                f"{total_balance:,.2f}",
            )

            metric_col3.metric(
                "High-risk customers",
                int(high_risk_count),
            )

            st.dataframe(
                overdue_dataframe,
                use_container_width=True,
                hide_index=True,
            )

        else:
            st.info("No overdue customers were found.")


with audit_tab:
    st.header("Agent Audit Trail")

    st.caption(
        "Each request records the original user instruction, "
        "detected intent, selected tool, result status, and details."
    )

    audit_limit = st.slider(
        "Number of entries",
        min_value=5,
        max_value=100,
        value=25,
        step=5,
    )

    if st.button(
        "Load audit logs",
        key="load_audit_logs",
    ):
        if not api_is_running:
            st.error(
                "The FastAPI backend is not running."
            )

        else:
            try:
                logs_data = api_client.get_audit_logs(
                    limit=audit_limit
                )

                st.session_state["audit_logs"] = (
                    logs_data.get("results", [])
                )

            except requests.RequestException as exc:
                st.error(
                    f"Could not load audit logs: {exc}"
                )

    audit_rows = st.session_state.get(
        "audit_logs"
    )

    if audit_rows is not None:
        if audit_rows:
            audit_dataframe = pd.DataFrame(
                audit_rows
            )

            display_columns = [
                "timestamp",
                "user_request",
                "detected_intent",
                "selected_tool",
                "result_status",
            ]

            available_columns = [
                column
                for column in display_columns
                if column in audit_dataframe.columns
            ]

            st.dataframe(
                audit_dataframe[available_columns],
                use_container_width=True,
                hide_index=True,
            )

            with st.expander(
                "View detailed audit records"
            ):
                st.dataframe(
                    audit_dataframe,
                    use_container_width=True,
                    hide_index=True,
                )

        else:
            st.info(
                "No audit records were found."
            )