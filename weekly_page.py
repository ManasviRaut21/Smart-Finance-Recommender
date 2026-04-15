import streamlit as st
import datetime
import firebase_admin
from firebase_admin import credentials, firestore

# ---- FIREBASE INIT ----
if not firebase_admin._apps:
    cred = credentials.Certificate("serviceAccountKey.json")  # replace with your key
    firebase_admin.initialize_app(cred)

db = firestore.client()

# ---- Firebase helper functions ----
def fetch_weekly_plans(uid):
    doc = db.collection("weekly_plans").document(uid).get()
    return doc.to_dict() if doc.exists else {}

def save_weekly_plan(uid, plans):
    db.collection("weekly_plans").document(uid).set(plans)

def delete_plan(uid, date_str):
    plans = fetch_weekly_plans(uid)
    if date_str in plans:
        del plans[date_str]
        save_weekly_plan(uid, plans)

# ---- Simple NLP categorizer ----
def categorize_plan(text):
    text = text.lower()
    if "work" in text or "office" in text:
        return "Work"
    elif "exercise" in text or "gym" in text or "run" in text:
        return "Exercise"
    elif "study" in text or "homework" in text or "read" in text:
        return "Study"
    elif "shopping" in text or "groceries" in text:
        return "Shopping"
    else:
        return "Other"

# ---- Weekly Page Function ----
def weekly_page():
    st.title("🗓️ Weekly Planner")

    if "user" not in st.session_state or st.session_state["user"] is None:
        st.warning("⚠️ Please log in first.")
        return

    uid = st.session_state["user"]

    # ---- Date picker for adding/editing plan ----
    selected_date = st.date_input("Pick a date to plan", value=datetime.date.today())
    date_str = selected_date.isoformat()

    # Fetch existing weekly plan
    plans = fetch_weekly_plans(uid)
    current_plan = plans.get(date_str, {"text": "", "category": "Other", "cost": 0})
    new_plan_text = st.text_area(f"Plan for {date_str}:", value=current_plan.get("text", ""))
    new_plan_cost = st.number_input("Cost (₹)", min_value=0, value=current_plan.get("cost", 0))

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Save Plan"):
            category = categorize_plan(new_plan_text)
            plans[date_str] = {
                "text": new_plan_text,
                "category": category,
                "cost": new_plan_cost
            }
            save_weekly_plan(uid, plans)
            st.success(f"✅ Plan saved for {date_str} under category: {category}")

    with col2:
        if st.button("Delete Plan") and date_str in plans:
            delete_plan(uid, date_str)
            st.warning(f"❌ Plan deleted for {date_str}")

    st.markdown("---")

    # ---- Weekly Calendar View ----
    st.subheader("📅 Weekly Calendar")
    start_week = selected_date - datetime.timedelta(days=selected_date.weekday())
    week_dates = [start_week + datetime.timedelta(days=i) for i in range(7)]
    day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

    cols = st.columns(7)
    for i, d in enumerate(week_dates):
        d_str = d.isoformat()
        plan = plans.get(d_str, {"text": "No plan", "category": "Other"})
        with cols[i]:
            st.markdown(f"**{day_names[i]}**\n{d_str}")
            cat = plan.get("category", "Other")
            text = plan.get("text", "No plan")
            color = {
                "Work": "#FFD700",
                "Exercise": "#90EE90",
                "Study": "#ADD8E6",
                "Shopping": "#FFB6C1",
                "Other": "#ED0F0F"
            }.get(cat, "#0C0B0B")
            st.markdown(
                f"<div style='background-color:{color};padding:5px;border-radius:5px'>{text}<br><i>{cat}</i></div>",
                unsafe_allow_html=True
            )
