# BiasharaDesk KE: Run your business. Track every shilling.

## Files
- `app.py` entry point, navigation, settings · `auth.py` login/sign-up/onboarding · `db.py` per-session Supabase client
- `config.py` plan prices and limits · `invoice.py` PDF + WhatsApp links
- `views/` dashboard, orders (+payments), customers, inventory · `supabase_setup.sql` schema, triggers, RLS

## Setup
1. Create a project at supabase.com. In **SQL Editor**, paste and run `supabase_setup.sql`.
2. **Authentication > Providers > Email**: keep email on (optionally turn off "Confirm email" while testing).
3. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`; fill in Project URL and **anon** key (Settings > API). Never use the service_role key.
4. `python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && streamlit run app.py`

## Test locally
Create two accounts (two browsers), name each business, add data in one, and confirm the other sees nothing (RLS). Use "Load sample data" on an empty dashboard. No hardcoded credentials exist.

## Deploy
Push to GitHub (secrets.toml is git-ignored) > share.streamlit.io > New app > pick repo, `app.py` > Advanced settings > Secrets: paste the two lines.

## Not built yet
Admin console, logo upload, weekly/monthly PDF reports, order-item editing (cancel and recreate), subscription enforcement beyond product limits, Daraja STK push (payments are manual records, never auto-verified), WhatsApp Business API.
