import streamlit as st
from utils.firebase_utils import db, hash_password

def auth_page():
    st.title(" Login / Sign Up")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    col1, col2 = st.columns(2)

    # ---------------- LOGIN ----------------
    with col1:
        if st.button("Login"):
            if not username or not password:
                st.error("Please enter both username and password.")
                return

            doc_ref = db.collection("profiles").document(username)
            user_doc = doc_ref.get()

            if not user_doc.exists:
                st.error("User not found! Please sign up first.")
            else:
                user_data = user_doc.to_dict()
                if user_data.get("password") == hash_password(password):
                    st.session_state["user"] = username
                    st.success("✅ Logged in successfully!")
                else:
                    st.error("❌ Invalid password.")

    # ---------------- SIGN UP ----------------
    with col2:
        if st.button("Sign Up"):
            if not username or not password:
                st.error("Please enter both username and password.")
                return

            doc_ref = db.collection("profiles").document(username)
            if doc_ref.get().exists:
                st.error("Username already exists! Please choose another.")
            else:
                doc_ref.set({
                    "username": username,
                    "password": hash_password(password),
                    "name": username  # default name
                })
                st.success("🎉 Account created successfully!")
                st.session_state["user"] = username
