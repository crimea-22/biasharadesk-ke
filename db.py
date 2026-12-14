import pandas as pd, streamlit as st
from supabase import create_client

def sb():
    # One client PER browser session (holds that user's JWT). Never cache across users.
    if "sb" not in st.session_state:
        st.session_state.sb = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_ANON_KEY"])
    return st.session_state.sb

def df(res):
    return pd.DataFrame(res.data or [])

def money(x):
    return f"KSh {float(x):,.0f}"

def biz():
    return sb().table("businesses").select("*").limit(1).execute().data[0]
