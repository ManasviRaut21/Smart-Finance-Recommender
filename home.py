import streamlit as st
from auth_page import auth_page
from profile_page import profile_setup
from expenses_page import expenses_page
from weekly_page import weekly_page
from priorities_page import priorities_page
from summary_page import summary_page
from prediction_page import prediction_page
from smart_recommender_page import smart_recommender_page

def main():
    st.sidebar.title("Smart Budgeting Recommender")
    st.sidebar.title("👋 Welcome")

    # ---- Check Login ----
    if "user" not in st.session_state or not st.session_state["user"]:
        auth_page()
        return

    # ---- Show logged-in user ----
    st.sidebar.subheader(st.session_state["user"])

    # ---- Pages ----
    pages = {
        "Profile Setup": profile_setup,
        "Expenses": expenses_page,
        "Weekly Planner": weekly_page,
        "Priorities": priorities_page,
        "Summary": summary_page,
        "Prediction": prediction_page,
        "Smart Recommender": smart_recommender_page
    }

    choice = st.sidebar.radio("", list(pages.keys()))
    pages[choice]()

    # ---- Logout Button ----
    st.sidebar.markdown("---")
    if st.sidebar.button(" Logout"):
        st.session_state["user"] = None
        st.success(" Logged out successfully!")
        st.rerun()

if __name__ == "__main__":
    main()
