# PWE Market Intelligence Agent

Monitors semiconductor and high-tech industry news and translates it into
pre-sales opportunities for Premier Water Engineering.

**Demo Mode works with zero API keys** — open it and the Morning Brief tab
shows 5 synthetic stories with full output. Add your Anthropic key to enable
live Claude analysis of real RSS news.

---

## What it does

| Tab | What you see |
|-----|-------------|
| 📰 Morning Brief | Top stories ranked by PWE relevance — contract opportunities, regulatory alerts, market shifts |
| 🏢 Company Deep Dive | TSMC / Nvidia / Intel / Microsoft profile + AI-generated talking points |
| 🎯 Vendor Expectations | Claude simulates the client's engineer: "here's what I need before I take you seriously" |
| 🔄 Live News Feed | Raw RSS headlines filtered for semiconductor / data center / AZ water keywords |

---

## Run locally (fastest path)

```bash
# 1 — go to the project folder
cd ~/Desktop/Kelly\ -\ Innovation/pwe-market-intel

# 2 — install dependencies
pip install -r requirements.txt

# 3 — (optional) add your Anthropic key for live analysis
cp .env.example .env
# open .env in any text editor and paste your ANTHROPIC_API_KEY

# 4 — start the app
streamlit run market_intel.py
```

The browser opens automatically at http://localhost:8501

---

## Deploy on Streamlit Cloud (share with the team)

### Step 1 — Push to GitHub

```bash
cd ~/Desktop/Kelly\ -\ Innovation/pwe-market-intel

git init
git add market_intel.py requirements.txt README.md .env.example
git commit -m "Add PWE Market Intelligence agent"

# create a new repo on github.com, then:
git remote add origin https://github.com/YOUR_USERNAME/pwe-market-intel.git
git push -u origin main
```

> Do NOT commit your `.env` file — it contains your API key.
> Only commit `.env.example` (the template with no real values).

### Step 2 — Connect to Streamlit Cloud

1. Go to **share.streamlit.io** and sign in with GitHub
2. Click **New app**
3. Select your repo (`pwe-market-intel`), branch `main`, file `market_intel.py`
4. Click **Advanced settings** → **Secrets**
5. Paste this into the secrets box:

```toml
ANTHROPIC_API_KEY = "your_actual_key_here"
```

6. Click **Deploy**

The app is live in about 60 seconds. Share the URL with anyone on the team.

### Notes for Streamlit Cloud

- `requirements.txt` is picked up automatically — no extra config needed
- Secrets entered in the Streamlit dashboard are equivalent to your `.env` file
- The app runs in Demo Mode if the secret is missing — safe to share publicly
- Free tier on Streamlit Cloud is sufficient for internal use

---

## Files in this folder

```
pwe-market-intel/
├── market_intel.py     ← the entire app (single file)
├── requirements.txt    ← pip dependencies
├── .env.example        ← key template (safe to commit)
├── .env                ← your actual keys (DO NOT commit)
└── README.md           ← this file
```

---

## Getting an Anthropic API key

1. Go to **console.anthropic.com**
2. Sign in or create an account
3. Click **API Keys** → **Create Key**
4. Copy the key and paste it into your `.env` file or Streamlit secrets

Cost: the Morning Brief analysis (5 stories) uses roughly $0.01–0.03 of API credit.
Running it daily costs less than $1/month.

---

## Covered companies and topics

The agent monitors news about:
- TSMC, Nvidia, Intel, ASML, Applied Materials, AMD, Samsung
- CHIPS Act and US semiconductor policy
- Arizona water law (ADWR, ADEQ, AMA compliance)
- Data center expansions and cooling water demand
- EPA regulations affecting fab wastewater (PFAS, NPDES)
- New fab announcements in Phoenix / Chandler / Mesa AZ
