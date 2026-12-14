import streamlit as st
from config import PLANS
from db import sb, df, money, biz

def show():
    st.title("Inventory")
    p = df(sb().table("products").select("*").order("name").execute())
    limit = PLANS[biz()["plan"]]["max_products"]
    with st.expander("➕ Add product"), st.form("addp", clear_on_submit=True):
        a, b = st.columns(2); n = a.text_input("Name"); cat = b.text_input("Category")
        d = st.text_input("Description"); c = st.columns(4)
        bp = c[0].number_input("Buying price", 0.0); sp = c[1].number_input("Selling price", 0.0)
        stock = c[2].number_input("Stock", 0, step=1); low = c[3].number_input("Low-stock alert at", 0, value=5)
        if st.form_submit_button("Save", type="primary"):
            if not n.strip(): st.error("Name is required.")
            elif len(p) >= limit: st.error(f"Your plan allows {limit} products. Upgrade to add more.")
            else:
                sb().table("products").insert({"name": n.strip(), "category": cat, "description": d, "buy_price": bp,
                    "sell_price": sp, "stock": int(stock), "low_stock": int(low)}).execute(); st.rerun()
    if p.empty: st.info("No products yet."); return
    st.metric("Stock valuation (at cost)", money((p.stock * p.buy_price).sum()))
    st.dataframe(p[["name", "category", "buy_price", "sell_price", "stock", "low_stock"]], hide_index=True, use_container_width=True)
    st.download_button("⬇ Inventory CSV", p.drop(columns=["business_id"]).to_csv(index=False), "inventory.csv", "text/csv")
    i = st.selectbox("Edit / adjust", list(p.index), format_func=lambda i: p.loc[i, "name"]); r = p.loc[i]
    with st.form("editp"):
        c = st.columns(3); bp = c[0].number_input("Buying price", 0.0, value=float(r.buy_price))
        sp = c[1].number_input("Selling price", 0.0, value=float(r.sell_price)); stock = c[2].number_input("Stock count", 0, value=int(r.stock))
        if st.form_submit_button("Update"):
            sb().table("products").update({"buy_price": bp, "sell_price": sp, "stock": int(stock)}).eq("id", r["id"]).execute(); st.rerun()
    if st.button("🗑 Delete product"):
        sb().table("products").delete().eq("id", r["id"]).execute(); st.rerun()
