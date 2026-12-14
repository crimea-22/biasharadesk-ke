import streamlit as st
from db import sb

def gate():
    """Returns True only for a logged-in user who belongs to a business."""
    if not sb().auth.get_session():
        _login(); return False
    if not sb().table("profiles").select("business_id").execute().data:
        _onboard(); return False
    return True

def logout():
    sb().auth.sign_out(); st.session_state.clear(); st.rerun()

def _login():
    st.markdown("## 🧾 BiasharaDesk KE\n*Run your business. Track every shilling.*")
    t1, t2 = st.tabs(["Log in", "Create account"])
    with t1, st.form("login"):
        e = st.text_input("Email"); p = st.text_input("Password", type="password")
        if st.form_submit_button("Log in", type="primary"):
            try:
                sb().auth.sign_in_with_password({"email": e.strip(), "password": p}); st.rerun()
            except Exception:
                st.error("Login failed. Check your email and password.")
    with t2, st.form("signup"):
        e = st.text_input("Email", key="se"); p = st.text_input("Password (8+ characters)", type="password", key="sp")
        if st.form_submit_button("Create account"):
            if "@" not in e or len(p) < 8:
                st.error("Enter a valid email and a password of at least 8 characters.")
            else:
                try:
                    r = sb().auth.sign_up({"email": e.strip(), "password": p})
                    if r.session: st.rerun()
                    else: st.success("Check your email to confirm, then log in.")
                except Exception as ex:
                    st.error(f"Could not create account: {ex}")

def _onboard():
    st.markdown("## Welcome! Name your business")
    with st.form("onboard"):
        n = st.text_input("Business name")
        if st.form_submit_button("Start", type="primary"):
            if not n.strip(): st.error("Business name is required.")
            else:
                sb().rpc("register_business", {"p_name": n.strip()}).execute(); st.rerun()
    if st.button("Log out"): logout()
