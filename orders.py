import re, streamlit as st
from db import sb, df, money, biz
from invoice import invoice_pdf, wa_link

STATUSES = ["pending", "processing", "completed", "cancelled"]
METHODS = ["M-PESA", "Cash", "Bank transfer", "Other"]

def show():
    st.title("Orders & payments")
    t1, t2 = st.tabs(["All orders", "New order"])
    with t2: new_order()
    with t1: order_list()

def new_order():
    cu = df(sb().table("customers").select("id,name").order("name").execute())
    pr = df(sb().table("products").select("*").gt("stock", 0).order("name").execute())
    if cu.empty or pr.empty:
        st.info("Add at least one customer and one in-stock product first."); return
    cn, pn = cu.set_index("id").name, pr.set_index("id").name
    cid = st.selectbox("Customer", list(cu.id), format_func=lambda i: cn[i])
    pick = st.multiselect("Products", list(pr.id), format_func=lambda i: pn[i])
    items = []
    for pid in pick:
        r = pr[pr.id == pid].iloc[0]; a, b = st.columns(2)
        q = a.number_input(f"{r['name']} qty (in stock: {r['stock']})", 1, int(r["stock"]), 1, key=f"q{pid}")
        pc = b.number_input("Unit price (KSh)", 0.0, value=float(r["sell_price"]), key=f"p{pid}")
        items.append({"product_id": pid, "name": r["name"], "qty": int(q), "price": float(pc)})
    deliv = st.text_area("Delivery information (address, rider, date)")
    st.metric("Order total", money(sum(i["qty"] * i["price"] for i in items)))
    if st.button("Create order", type="primary", disabled=not items):
        o = sb().table("orders").insert({"customer_id": cid, "delivery_info": deliv}).execute().data[0]
        sb().table("order_items").insert([{**i, "order_id": o["id"]} for i in items]).execute()
        st.success(f"Order {o['order_no']} created. Stock updated.")

def order_list():
    d = df(sb().table("order_summary").select("*").order("created_at", desc=True).execute())
    if d.empty: st.info("No orders yet."); return
    a, b = st.columns([2, 1])
    s = a.text_input("Search order no, customer or phone"); f = b.multiselect("Status", STATUSES)
    if s: d = d[d.order_no.str.contains(s, case=False) | d.customer.str.contains(s, case=False) | d.phone.fillna("").str.contains(s)]
    if f: d = d[d.status.isin(f)]
    if d.empty: st.info("No matches."); return
    d["balance"] = d.total - d.paid
    st.dataframe(d[["order_no", "customer", "status", "total", "paid", "balance", "created_at"]], hide_index=True, use_container_width=True)
    i = st.selectbox("Manage order", list(d.index), format_func=lambda i: f"{d.loc[i, 'order_no']} · {d.loc[i, 'customer']}")
    manage(d.loc[i])

def manage(o):
    oid, bal = o["id"], float(o["total"] - o["paid"])
    items = df(sb().table("order_items").select("*").eq("order_id", oid).execute())
    pays = df(sb().table("payments").select("*").eq("order_id", oid).order("paid_on").execute())
    st.subheader(f"{o['order_no']} · balance {money(bal)}")
    st.dataframe(items[["name", "qty", "price"]], hide_index=True)
    if not pays.empty: st.dataframe(pays[["paid_on", "method", "mpesa_code", "amount", "note"]], hide_index=True)
    if o["status"] == "cancelled":
        st.caption("Cancelled orders are locked (stock was returned).")
    else:
        c1, c2 = st.columns(2)
        ns = c1.selectbox("Status", STATUSES, index=STATUSES.index(o["status"]))
        dv = c2.text_area("Delivery info", o["delivery_info"] or "")
        if st.button("Save changes"):
            sb().table("orders").update({"status": ns, "delivery_info": dv}).eq("id", oid).execute(); st.rerun()
        if bal > 0:
            with st.form("pay"):
                st.markdown("**Record a payment** (entered manually, not auto-verified)")
                m = st.selectbox("Method", METHODS); amt = st.number_input("Amount (KSh)", 0.0, bal, bal)
                code = st.text_input("M-PESA code (e.g. SHK3A1B2C4)").strip().upper()
                when = st.date_input("Date"); note = st.text_input("Note")
                if st.form_submit_button("Record payment", type="primary"):
                    if amt <= 0: st.error("Amount must be above 0.")
                    elif m == "M-PESA" and not re.fullmatch(r"[A-Z0-9]{10}", code): st.error("M-PESA codes are 10 letters/digits.")
                    else:
                        try:
                            sb().table("payments").insert({"order_id": oid, "method": m, "amount": amt, "paid_on": str(when),
                                "mpesa_code": code or None, "note": note or None}).execute(); st.rerun()
                        except Exception: st.error("Could not save. This M-PESA code may already be recorded.")
    b = biz()
    st.download_button("⬇ Invoice PDF", invoice_pdf(b, o, items, pays), f"{o['order_no']}.pdf", "application/pdf")
    msg = f"Hi {o['customer']}, your order {o['order_no']} from {b['name']} totals {money(o['total'])}."
    c1, c2 = st.columns(2)
    c1.link_button("WhatsApp: order confirmation", wa_link(o["phone"], msg))
    if bal > 0:
        c2.link_button("WhatsApp: payment reminder", wa_link(o["phone"], msg + f" Balance due: {money(bal)}. " + (b.get("payment_instructions") or "")))
