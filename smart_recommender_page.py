import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import datetime
import re
from itertools import combinations
from openai import OpenAI
from weekly_page import fetch_weekly_plans  # fetch plans from your weekly_page.py

# ---- OpenAI API Key ----
client = OpenAI(api_key=st.secrets["OPENAI_API_KEY"])

# ---- Helper Functions ----
def format_currency(amount):
    return f"₹{amount:,}"

def suggest_cancellations(required_amount, plans):
    """Return a minimal combination of plans to cancel to free required_amount"""
    plans_list = [{"date": d, **v} for d, v in plans.items()]
    for r in range(1, len(plans_list)+1):
        combos = combinations(plans_list, r)
        valid_combos = [combo for combo in combos if sum(p.get('cost',0) for p in combo) >= required_amount]
        if valid_combos:
            best_combo = min(valid_combos, key=lambda x: sum(p.get('cost',0) for p in x))
            return best_combo
    return []

def generate_ai_message(user_query, remaining_budget, requested_amount, plans_to_cancel=None):
    context = f"User has {format_currency(remaining_budget)} remaining this week. Requested amount: {format_currency(requested_amount)}."
    if requested_amount <= remaining_budget:
        context += " They can afford this. Give a friendly yes with reasoning."
    else:
        needed = requested_amount - remaining_budget
        if plans_to_cancel:
            cancel_list = "\n".join([f"- {p['text']} ({format_currency(p.get('cost',0))}) on {p['date']}" for p in plans_to_cancel])
            context += f" They are short by {format_currency(needed)}. Suggest cancelling these planned expenses:\n{cancel_list}"
        else:
            context += f" They are short by {format_currency(needed)}. No combination of plans can free enough money."
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a friendly, helpful financial assistant."},
            {"role": "user", "content": context},
            {"role": "user", "content": f"User query: {user_query}"}
        ],
        temperature=0.7,
        max_tokens=200
    )
    return response.choices[0].message.content.strip()

# ---- Main Smart Recommender Page ----
def smart_recommender_page():
    st.title("🤖 Smart Spending Assistant")

    # ---- Session State Initialization ----
    if "spending_data" not in st.session_state:
        st.session_state.spending_data = pd.DataFrame([
            {"description": "lunch", "date": "2025-09-15", "amount": 200, "category": "food"},
            {"description": "uber", "date": "2025-09-14", "amount": 150, "category": "transport"},
            {"description": "movie", "date": "2025-09-13", "amount": 400, "category": "entertainment"},
        ])

    if "user" not in st.session_state or not st.session_state["user"]:
        st.warning("⚠️ Please log in first to see your spending and plans.")
        return

    uid = st.session_state["user"]

    # ---- Variables ----
    total_spent = st.session_state.spending_data["amount"].sum() if not st.session_state.spending_data.empty else 0
    weekly_limit = 2000
    remaining_budget = weekly_limit - total_spent

    # ---- AI Q&A ----
    st.subheader("💬 Can I buy this?")
    user_query = st.text_input("Example: Can I spend ₹500 on shopping?")

    if st.button("Check") and user_query:
        with st.spinner("Checking your budget & plans..."):
            # Parse requested amount
            match = re.search(r"(\d+)", user_query.replace(",", ""))
            if not match:
                st.error("Couldn't detect an amount in your query.")
                return
            requested_amount = int(match.group(1))

            # Fetch weekly plans from Firebase (read-only)
            plans_all = fetch_weekly_plans(uid) if uid else {}

            # Filter plans to current week
            today = datetime.date.today()
            start_week = today - datetime.timedelta(days=today.weekday())
            end_week = start_week + datetime.timedelta(days=6)
            weekly_plans = {
                date: info for date, info in plans_all.items()
                if start_week <= datetime.date.fromisoformat(date) <= end_week
            }

            # Determine if cancellation is needed
            if requested_amount <= remaining_budget:
                plans_to_cancel = None
            else:
                needed = requested_amount - remaining_budget
                plans_to_cancel = suggest_cancellations(needed, weekly_plans)

            # Generate AI message
            ai_message = generate_ai_message(user_query, remaining_budget, requested_amount, plans_to_cancel)
            st.info(ai_message)

    st.markdown("---")

    # ---- Weekly Spending Overview ----
    st.subheader("📊 Weekly Spending Overview")
    if not st.session_state.spending_data.empty:
        st.dataframe(st.session_state.spending_data)

        weekly_total = st.session_state.spending_data.groupby("category")["amount"].sum()
        fig, ax = plt.subplots()
        weekly_total.plot(kind="bar", ax=ax)
        ax.set_ylabel("Amount (₹)")
        ax.set_title("Spending by Category")
        st.pyplot(fig)

        if total_spent > weekly_limit:
            st.warning(f"⚠️ You’ve spent over {format_currency(weekly_limit)} this week. Cut back on non-essentials.")
        else:
            st.info("✅ Your spending is within a healthy range this week.")
    else:
        st.info("No expenses available to show.")

    st.markdown("---")

    # ---- Weekly Plans (read-only) ----
    st.subheader("📅 Weekly Plans")
    plans_display = fetch_weekly_plans(uid) if uid else {}
    if plans_display:
        df = pd.DataFrame([
            {"Date": d, "Plan": v["text"], "Category": v.get("category", "Other"), "Cost": v.get("cost", 0)}
            for d, v in plans_display.items()
        ])
        st.table(df)
    else:
        st.info("No weekly plans found in Firebase.")
