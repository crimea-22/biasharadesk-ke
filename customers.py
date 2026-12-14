import streamlit as st
from db import sb, df, money, biz
from invoice import wa_link

def show():
    st.title("Customers")
    with st.expander("➕ Add customer"), st.form("addc", clear_on_submit=True):
        n = st.text_input("Name"); ph = st.text_input("Phone (07XX XXX XXX)")
        if st.form_submit_button("Save") and n.strip():
            sb().table("customers").insert({"name": n.strip(), "phone": ph.strip()}).execute(); st.rerun()
    c = df(sb().table("customers").select("*").order("name").execute())
    if c.empty: st.info("No customers yet."); return
    q = st.text_input("Search by name or phone")
    if q: c = c[c.name.str.contains(q, case=False) | c.phone.fillna("").str.contains(q)]
    o = df(sb().table("order_summary").select("customer_id,order_no,status,total,paid,created_at").neq("status", "cancelled").execute())
    if not o.empty:
        g = o.groupby("customer_id")[["total", "paid"]].sum(); c = c.join(g, on="id").fillna({"total": 0, "paid": 0})
    else: c["total"] = 0.0; c["paid"] = 0.0
    c["balance"] = c.total - c.paid
    st.dataframe(c[["name", "phone", "total", "paid", "balance"]], hide_index=True, use_container_width=True)
    if c.empty: return
    i = st.selectbox("Customer details", list(c.index), format_func=lambda i: c.loc[i, "name"]); r = c.loc[i]
    if not o.empty: st.dataframe(o[o.customer_id == r["id"]][["order_no", "status", "total", "paid", "created_at"]], hide_index=True)
    pay = df(sb().table("payments").select("amount,method,mpesa_code,paid_on,orders!inner(customer_id)").eq("orders.customer_id", r["id"]).execute())
    if not pay.empty: st.caption("Payment history"); st.dataframe(pay[["paid_on", "method", "mpesa_code", "amount"]], hide_index=True)
    if r["balance"] > 0:
        st.link_button("WhatsApp: balance reminder", wa_link(r["phone"], f"Hi {r['name']}, a friendly reminder of your outstanding balance of {money(r['balance'])} with {biz()['name']}. {biz().get('payment_instructions') or ''}"))
