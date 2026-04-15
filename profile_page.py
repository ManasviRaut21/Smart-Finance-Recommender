import streamlit as st
from utils.firebase_utils import profile_ref, safe_get_profile

def profile_setup():
    st.title("👤 Profile Setup / Update")

    if "user" not in st.session_state or st.session_state["user"] is None:
        st.warning("⚠️ Please log in first!")
        return

    uid = st.session_state["user"]
    profile = safe_get_profile(uid)

    # ---------------- USER INFO ----------------
    name = st.text_input("Full Name", value=profile.get("name", ""))
    email = st.text_input("Email", value=profile.get("email", ""))
    age = st.number_input("Age", min_value=0, max_value=120, value=profile.get("age", 0))

    # ---------------- FINANCIAL INFO ----------------
    salary = st.number_input("Monthly Salary / Pocket Money", min_value=0, value=profile.get("salary", 0))
    savings_goal = st.number_input("Monthly Savings Goal", min_value=0, value=profile.get("savings_goal", 0))
    # Optional: add more goals
    misc_goal = st.number_input("Other Financial Goal", min_value=0, value=profile.get("misc_goal", 0))

    if st.button("Save Profile"):
        profile_data = {
            "name": name,
            "email": email,
            "age": age,
            "salary": salary,
            "savings_goal": savings_goal,
            "misc_goal": misc_goal
        }

        # Keep existing password if any
        if "password" in profile:
            profile_data["password"] = profile["password"]

        profile_ref(uid).set(profile_data)
        st.success(f"✅ Profile saved! Welcome, **{profile_data.get('name', 'User')}**!")

    