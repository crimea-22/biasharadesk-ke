import streamlit as st
st.set_page_config(page_title="BiasharaDesk KE", page_icon="🧾", layout="wide")
st.markdown("""<style>
[data-testid="stMetric"]{background:#fff;border:1px solid #e3eee8;border-radius:14px;padding:14px 16px;box-shadow:0 1px 4px rgba(11,110,79,.08)}
[data-testid="stSidebar"]{background:#0B3D2E} [data-testid="stSidebar"] *{color:#eaf6f0}
.stButton>button[kind="primary"]{background:#0B6E4F;border:0} h1{color:#0B3D2E}
</style>""", unsafe_allow_html=True)
from auth import gate, logout
from db import sb, biz
from views import dashboard, orders, customers, inventory

if gate():
    b = biz()
    st.sidebar.markdown(f"### 🧾 {b['name']}\n*Run your business. Track every shilling.*")
    page = st.sidebar.radio("Menu", ["Dashboard", "Orders & payments", "Customers", "Inventory", "Settings"], label_visibility="collapsed")
    st.sidebar.caption(f"Plan: {b['plan']}")
    if st.sidebar.button("Log out"): logout()
    if page == "Dashboard": dashboard.show()
    elif page == "Orders & payments": orders.show()
    elif page == "Customers": customers.show()
    elif page == "Inventory": inventory.show()
    else:
        st.title("Business settings")
        with st.form("set"):
            n = st.text_input("Business name", b["name"]); ph = st.text_input("Business phone", b.get("phone") or "")
            pi = st.text_area("Payment instructions (shown on invoices)", b.get("payment_instructions") or "", placeholder="Lipa na M-PESA Till 123456 · Name")
            if st.form_submit_button("Save", type="primary") and n.strip():
                sb().table("businesses").update({"name": n.strip(), "phone": ph, "payment_instructions": pi}).eq("id", b["id"]).execute(); st.rerun()
