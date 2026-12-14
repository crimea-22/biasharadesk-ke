import pandas as pd, plotly.express as px, streamlit as st
from db import sb, df, money

def show():
    st.title("Dashboard")
    o = df(sb().table("order_summary").select("*").execute())
    p = df(sb().table("products").select("*").execute())
    if o.empty and p.empty:
        st.info("Welcome! Add products and customers to get started, or load a few samples.")
        if st.button("Load sample data"):
            sb().table("products").insert([
                {"name": "Lip gloss", "category": "Cosmetics", "buy_price": 150, "sell_price": 350, "stock": 20},
                {"name": "Phone case", "category": "Electronics", "buy_price": 200, "sell_price": 500, "stock": 3},
                {"name": "Ankara tote", "category": "Fashion", "buy_price": 600, "sell_price": 1200, "stock": 8}]).execute()
            sb().table("customers").insert([{"name": "Wanjiru (sample)", "phone": "0712345678"}]).execute(); st.rerun()
        return
    a = o[o.status != "cancelled"] if not o.empty else o
    tot, paid = (a.total.sum(), a.paid.sum()) if not a.empty else (0, 0)
    c = st.columns(5)
    c[0].metric("Total sales", money(tot)); c[1].metric("Payments received", money(paid))
    c[2].metric("Outstanding", money(tot - paid)); c[3].metric("Orders", len(a))
    c[4].metric("Pending", int((o.status == "pending").sum()) if not o.empty else 0)
    if not p.empty:
        low = p[p.stock <= p.low_stock]
        st.caption(f"{int((p.stock > 0).sum())} products in stock · stock value {money((p.stock * p.buy_price).sum())}")
        if not low.empty: st.warning("Low stock: " + ", ".join(f"{r['name']} ({r['stock']})" for _, r in low.iterrows()))
    if not a.empty:
        per = st.radio("View", ["Daily", "Weekly", "Monthly"], horizontal=True)
        d = a.copy(); d["when"] = pd.to_datetime(d.created_at, utc=True).dt.tz_localize(None)
        g = d.groupby(d.when.dt.to_period({"Daily": "D", "Weekly": "W", "Monthly": "M"}[per]))[["total", "paid"]].sum()
        g.index = g.index.astype(str)
        st.plotly_chart(px.bar(g, barmode="group", color_discrete_sequence=["#0B6E4F", "#F2A541"],
                               labels={"value": "KSh", "when": "", "variable": ""}), use_container_width=True)
