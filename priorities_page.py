import streamlit as st
import pandas as pd
from utils.firebase_utils import profile_ref

def priorities_page():
    st.title(" Set Category Priorities")

    if "user" not in st.session_state or st.session_state["user"] is None:
        st.warning("⚠️ Please log in first!")
        return

    uid = st.session_state["user"]

    st.subheader("Base Categories")
    base_categories = ["food", "rent", "transport", "entertainment"]

    # Container for dynamic category inputs
    if "custom_categories" not in st.session_state:
        st.session_state["custom_categories"] = []

    # Add new custom category
    new_cat = st.text_input("Add a custom category:")
    if st.button("Add Category"):
        if new_cat.strip() and new_cat.strip() not in st.session_state["custom_categories"]:
            st.session_state["custom_categories"].append(new_cat.strip())
            st.success(f"✅ Added custom category: {new_cat.strip()}")
        elif new_cat.strip() in st.session_state["custom_categories"]:
            st.warning("⚠️ Category already exists.")

    # Combine base + custom categories
    all_categories = base_categories + st.session_state["custom_categories"]

    st.subheader("Assign Priorities")
    priorities = {}
    cols = st.columns(3)
    for i, cat in enumerate(all_categories):
        with cols[i % 3]:
            priorities[cat] = st.number_input(
                f"Priority for {cat}", min_value=1, max_value=len(all_categories), value=i+1
            )

    # Save priorities
    if st.button("Save Priorities"):
        # Validate no duplicates
        if len(set(priorities.values())) != len(priorities):
            st.error("⚠️ Each priority must be unique!")
        else:
            profile_ref(uid).update({"priorities": priorities})
            st.success("✅ Priorities saved!")

    # Display current priorities neatly
    if priorities:
        st.subheader("Current Priorities")
        df = pd.DataFrame(list(priorities.items()), columns=["Category", "Priority"])
        df = df.sort_values("Priority")
        st.table(df)
