import os
from typing import List, Dict

import streamlit as st
from dotenv import load_dotenv

from finance.budget import normalize_transactions, compute_budget_summary, recommended_allocation
from finance.insights import generate_spending_insights
from llm.provider import LLMProvider
from auth.store import get_user


load_dotenv(override=True)

st.set_page_config(page_title="FINMATE CHATBOT", page_icon="💬", layout="wide")

with open(os.path.join("assets", "styles.css"), "r", encoding="utf-8") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


def render_header():
    st.markdown(
        """
        <div class="header">
            <div class="badge">IBM Granite • Hugging Face fallback</div>
            <h1 class="title">FINMATE CHATBOT</h1>
        </div>
        <div class="subtitle">Intelligent guidance for savings, taxes, and investments</div>
        """,
        unsafe_allow_html=True,
    )


def persona_selector() -> str:
    col1, col2 = st.columns([1, 3])
    with col1:
        persona = st.radio("User type", ["Student", "Professional"], index=1, horizontal=True)
    with col2:
        st.markdown(
            f"<span class='persona-pill'>Persona: {persona}</span>",
            unsafe_allow_html=True,
        )
    return persona.lower()


@st.cache_data(show_spinner=False)
def init_llm() -> LLMProvider:
    return LLMProvider()


def sidebar_data_entry() -> list[dict]:
    st.sidebar.title("Budget Data")
    st.sidebar.write("Upload a CSV of transactions or enter a few rows.")
    uploaded = st.sidebar.file_uploader("Upload CSV", type=["csv"])

    if uploaded is not None:
        try:
            content = uploaded.read().decode("utf-8", errors="ignore")
            rows = []
            for line in content.splitlines()[1:]:
                parts = [p.strip() for p in line.split(",")]
                if len(parts) < 4:
                    continue
                rows.append({
                    "date": parts[0],
                    "description": parts[1],
                    "amount": parts[2],
                    "category": parts[3],
                })
            return normalize_transactions(rows)
        except Exception:
            st.sidebar.error("Failed to parse CSV. Expect columns: date, description, amount, category")

    with st.sidebar.expander("Enter sample rows"):
        sample = [
            {"date": "2025-07-01", "description": "Salary", "amount": 5000, "category": "Income"},
            {"date": "2025-07-02", "description": "Rent", "amount": -1500, "category": "Housing"},
            {"date": "2025-07-03", "description": "Groceries", "amount": -320, "category": "Groceries"},
            {"date": "2025-07-05", "description": "Dining Out", "amount": -120, "category": "Dining"},
        ]
        st.code("date, description, amount, category\n" + "\n".join([str(row) for row in sample]))

    return normalize_transactions([])


def render_budget_cards(rows: list[dict]):
    summary = compute_budget_summary(rows)

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Income", f"${summary.total_income:,.0f}")
    with col2:
        st.metric("Expenses", f"${summary.total_expense:,.0f}")
    with col3:
        st.metric("Savings", f"${summary.savings:,.0f}")
    with col4:
        st.metric("Savings Rate", f"{summary.savings_rate*100:.1f}%")

    st.divider()
    if summary.total_income > 0:
        alloc = recommended_allocation(summary.total_income)
        colA, colB, colC = st.columns(3)
        with colA:
            st.caption("Needs (50%)")
            st.write(f"${alloc['needs']:,.0f}")
        with colB:
            st.caption("Wants (30%)")
            st.write(f"${alloc['wants']:,.0f}")
        with colC:
            st.caption("Investing (20%)")
            st.write(f"${alloc['investing']:,.0f}")

    if summary.category_totals:
        chart_rows = sorted(summary.category_totals.items(), key=lambda x: x[1], reverse=True)
        for k, v in chart_rows:
            st.progress(min(1.0, v / max(summary.total_expense, 1)), text=f"{k}: ${v:,.0f}")

    insights = generate_spending_insights(summary.category_totals)
    with st.expander("Spending insights"):
        for tip in insights:
            st.write("- ", tip)


def render_chat(llm: LLMProvider, persona: str):
    st.subheader("Ask about your finances")
    if "messages" not in st.session_state:
        st.session_state.messages = []

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Ask about savings, taxes, investments, budgeting...")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    reply = llm.generate(prompt, persona=persona)
                except Exception as exc:
                    reply = f"Model error: {exc}"
                st.markdown(reply)
        st.session_state.messages.append({"role": "assistant", "content": reply})


def render_signin():
    st.empty()  # spacer
    with st.form("signin"):
        st.markdown("<h3 style='text-align:center;margin-top:0'>Sign In</h3>", unsafe_allow_html=True)
        email = st.text_input("Email", placeholder="you@example.com")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign In")
    if submitted:
        from auth.store import authenticate
        if authenticate(email, password):
            st.session_state["auth_user"] = email.strip().lower()
            st.session_state["route"] = "home"
            st.rerun()
        else:
            st.error("Invalid credentials")
    st.markdown("<div style='text-align:center;color:#94a3b8;margin-top:-6px'>New here?</div>", unsafe_allow_html=True)
    if st.button("Create an account", use_container_width=True):
        st.session_state["route"] = "signup"
        st.rerun()


def render_signup():
    st.empty()
    with st.form("signup"):
        st.markdown("<h3 style='text-align:center;margin-top:0'>Create your account</h3>", unsafe_allow_html=True)
        full_name = st.text_input("Full name")
        email = st.text_input("Email", placeholder="you@example.com")
        password = st.text_input("Password", type="password")
        confirm = st.text_input("Confirm password", type="password")
        submitted = st.form_submit_button("Create account")
    if submitted:
        from auth.store import create_user
        if not email or not password:
            st.error("Email and password are required")
        elif password != confirm:
            st.error("Passwords do not match")
        elif create_user(email, password, full_name=full_name):
            st.success("Account created!")
            st.session_state["route"] = "signin"
            st.rerun()
        else:
            st.error("Could not create account (user may already exist)")
    if st.button("Back to Sign In", use_container_width=True):
        st.session_state["route"] = "signin"
        st.rerun()


def render_settings():
    st.subheader("Settings")
    user_email = st.session_state.get("auth_user")
    if user_email:
        st.write(f"Signed in as: {user_email}")
        if st.button("Sign out"):
            st.session_state.pop("auth_user", None)
            st.session_state["route"] = "signin"
            st.rerun()
    else:
        st.write("Not signed in.")
        if st.button("Go to Sign In"):
            st.session_state["route"] = "signin"
            st.rerun()


def main():
    render_header()

    route = st.session_state.get("route") or ("home" if st.session_state.get("auth_user") else "signin")
    st.session_state["route"] = route

    if route == "signin":
        render_signin()
        return
    if route == "signup":
        render_signup()
        return
    # settings page route removed; settings shown as sidebar options

    # Landing/Home inspired by Fast Budget
    if not st.session_state.get("auth_user"):
        with st.container():
            st.markdown(
                """
                <div class="hero">
                    <div class="left">
                        <h1>Manage your money with FINMATE</h1>
                        <p>Track income, expenses, and budgets in one place. Get insights and chat with an AI finance assistant.</p>
                        <div class="cta-row">
                            
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            c1, c2 = st.columns([1,1])
            with c1:
                if st.button("Try the Web App"):
                    st.session_state["route"] = "signin"
                    st.rerun()
            with c2:
                if st.button("Create account", type="primary"):
                    st.session_state["route"] = "signup"
                    st.rerun()

            st.markdown("<div class='feature-grid'>", unsafe_allow_html=True)
            st.markdown("<div class='feature'>Custom budgets and alerts</div>", unsafe_allow_html=True)
            st.markdown("<div class='feature'>CSV import and quick entry</div>", unsafe_allow_html=True)
            st.markdown("<div class='feature'>AI assistant for guidance</div>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

            st.markdown("<div class='pricing'>", unsafe_allow_html=True)
            st.markdown("<div class='price-card'><div class='price-title'>No plan</div><ul><li>Local only</li><li>No web access</li><li>No bank sync</li></ul></div>", unsafe_allow_html=True)
            st.markdown("<div class='price-card'><div class='price-title'>Premium</div><div class='price-amount'>€19.99/yr</div><ul><li>Cloud sync</li><li>Web access</li><li>No bank sync</li></ul></div>", unsafe_allow_html=True)
            st.markdown("<div class='price-card'><div class='price-title'>Ultra</div><div class='price-amount'>€29.99/yr</div><ul><li>Cloud sync</li><li>Web access</li><li>Bank sync</li></ul></div>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)
        return

    # Left-side navigation for expected solution sections
    st.sidebar.markdown("### Explore")
    section = st.sidebar.radio(
        "",
        [
            "Personalized Guidance",
            "AI-Generated Budget Summaries",
            "Aware Communication",
            "finance-bot",
        ],
        index=0,
        key="section",
    )

    # Data entry controls live below the nav
    st.sidebar.divider()
    rows = sidebar_data_entry()
    st.sidebar.divider()
    with st.sidebar.expander("Settings", expanded=False):
        st.slider("Response detail", 1, 5, key="resp_detail")
        st.checkbox("Fun mode (playful tone & emojis)", key="fun_mode", value=True)
        if st.session_state.get("auth_user"):
            if st.button("Sign out", use_container_width=True):
                st.session_state.pop("auth_user", None)
                st.session_state["route"] = "signin"
                st.rerun()

    persona = persona_selector()
    llm = init_llm()

    if section == "AI-Generated Budget Summaries":
        render_budget_cards(rows)

    elif section == "Aware Communication":
        st.subheader("Aware Communication")
        if "show_aware_webchat" not in st.session_state:
            st.session_state["show_aware_webchat"] = False

        if st.button("Open Aware Communication Bot"):
            st.session_state["show_aware_webchat"] = True

        if st.session_state.get("show_aware_webchat"):
            st.components.v1.iframe(
                src="https://cdn.botpress.cloud/webchat/v3.2/shareable.html?configUrl=https://files.bpcontent.cloud/2025/08/29/12/20250829125334-5CB3HU17.json",
                height=650,
                scrolling=True,
            )

    elif section == "finance-bot":
        # sync fun mode with env for the provider
        os.environ["FUN_MODE"] = "true" if st.session_state.get("fun_mode") else "false"
        st.subheader("Finance Bot")
        if "show_webchat" not in st.session_state:
            st.session_state["show_webchat"] = False

        if st.button("Open Finance Bot"):
            st.session_state["show_webchat"] = True

        if st.session_state.get("show_webchat"):
            st.components.v1.iframe(
                src="https://cdn.botpress.cloud/webchat/v3.2/shareable.html?configUrl=https://files.bpcontent.cloud/2025/08/29/12/20250829125334-5CB3HU17.json",
                height=650,
                scrolling=True,
            )

    else:  # "Personalized Guidance"
        st.subheader("Personalized guidance")
        q = st.text_input("Your question", placeholder="How much should I save each month for an emergency fund?")
        if st.button("Get guidance") and q:
            with st.spinner("Thinking…"):
                answer = llm.generate(q, persona=persona)
            st.markdown(answer)

    # Settings expander removed; access Settings from the left Explore section

    st.markdown("<div class='footer'>Built with IBM watsonx Granite • Streamlit</div>", unsafe_allow_html=True)


if __name__ == "__main__":
    main()

