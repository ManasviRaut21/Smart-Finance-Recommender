import streamlit as st
import datetime
import pandas as pd
from utils.firebase_utils import expenses_col

# ---------------- SIMPLE NLP CATEGORIZER ----------------
def parse_expense(text):
    text = text.lower()
    amount = 0
    category = "other"

    for word in text.split():
        if word.isdigit():
            amount = int(word)
            break

    if "food" in text or "dinner" in text or "lunch" in text:
        category = "food"
    elif "rent" in text:
        category = "rent"
    elif "movie" in text or "netflix" in text:
        category = "entertainment"
    elif "bus" in text or "taxi" in text or "train" in text:
        category = "transport"

    return category, amount, text

# ---------------- EXPENSES PAGE ----------------
def expenses_page():
    st.title("💸 Expense Entry")

    if "user" not in st.session_state or st.session_state["user"] is None:
        st.warning("⚠️ Please log in first.")
        return

    uid = st.session_state["user"]

    # ---------------- TABS ----------------
    tab_manual, tab_nlp = st.tabs(["Manual Entry", "NLP Entry"])

    # ---------------- MANUAL ENTRY ----------------
    with tab_manual:
        st.subheader("Manual Expense Entry")
        category = st.selectbox("Category", ["food", "rent", "transport", "entertainment", "other"])
        amount = st.number_input("Amount", min_value=1)
        desc = st.text_input("Description")

        if st.button("Save Manual Expense"):
            expenses_col(uid).add({
                "category": category,
                "amount": amount,
                "description": desc,
                "date": datetime.date.today().isoformat()
            })
            st.success("✅ Expense saved!")

    # ---------------- NLP ENTRY ----------------
    with tab_nlp:
        st.subheader("NLP Expense Entry")
        text = st.text_input("Enter like: 'Movie night with friends 500'")
        if st.button("Parse & Save NLP Expense"):
            if text.strip() == "":
                st.error("Please enter some text to parse.")
            else:
                cat, amt, desc = parse_expense(text)
                expenses_col(uid).add({
                    "category": cat,
                    "amount": amt,
                    "description": desc,
                    "date": datetime.date.today().isoformat()
                })
                st.success(f"✅ Saved: {cat} → {amt}")

    # ---------------- RECENT EXPENSES ----------------
    st.subheader("Recent Expenses")

    docs = expenses_col(uid).order_by("date", direction="DESCENDING").limit(10).stream()
    expenses_list = [{**d.to_dict(), "id": d.id} for d in docs]

    if expenses_list:
        for exp in expenses_list:
            with st.expander(f"{exp['date']} | {exp['category']} | ₹{exp['amount']} | {exp['description']}"):
                new_category = st.selectbox(
                    "Edit Category",
                    ["food", "rent", "transport", "entertainment", "other"],
                    index=["food", "rent", "transport", "entertainment", "other"].index(exp["category"]),
                    key=f"cat_{exp['id']}"
                )
                new_amount = st.number_input(
                    "Edit Amount",
                    min_value=1,
                    value=int(exp["amount"]),
                    key=f"amt_{exp['id']}"
                )
                new_desc = st.text_input(
                    "Edit Description",
                    value=exp["description"],
                    key=f"desc_{exp['id']}"
                )

                col1, col2 = st.columns(2)
                with col1:
                    if st.button("Save Changes", key=f"save_{exp['id']}"):
                        expenses_col(uid).document(exp["id"]).update({
                            "category": new_category,
                            "amount": new_amount,
                            "description": new_desc
                        })
                        st.success("✅ Expense updated!")
                        st.rerun()

                with col2:
                    if st.button("🗑️ Delete", key=f"del_{exp['id']}"):
                        expenses_col(uid).document(exp["id"]).delete()
                        st.warning("❌ Expense deleted!")
                        st.rerun()
    else:
        st.info("No expenses found.")
