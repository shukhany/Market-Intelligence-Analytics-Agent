"""
PWE Market Intelligence Agent
==============================
Monitors semiconductor & high-tech industry news and generates
business-relevant briefings for Premier Water Engineering's
pre-sales and market development activities.

Covers: TSMC, Nvidia, Intel, ASML, Microsoft, Google, Amazon, CHIPS Act,
        Arizona semiconductor investments, water sustainability policy.

Demo Mode requires zero API keys — pre-loaded synthetic briefing shows
the full output format. Add ANTHROPIC_API_KEY to .env for live analysis.
"""

import hashlib
import json
import os
from datetime import datetime, timedelta, timezone

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")

# ---------------------------------------------------------------------------
# PWE business context — cached on Claude's side (ephemeral cache)
# ---------------------------------------------------------------------------
PWE_CONTEXT = """
You are a market intelligence analyst for Premier Water Engineering (PWE),
an Arizona-based water and wastewater engineering consulting firm that targets
semiconductor fabs and hyperscale data center clients.

PWE's core services for tech clients:
- Ultra-pure water (UPW) system design: resistivity >18.2 MΩ·cm, TOC <1 ppb
- Fab wastewater treatment: fluoride, ammonia, heavy metals, solvent recovery
- Water reclamation and recycling systems (critical in AZ desert)
- Arizona regulatory navigation: ADWR water rights, ADEQ discharge permits
- Cooling water systems for data centers (chilled water, cooling towers)
- Process water for cleanrooms and chemical mechanical planarization (CMP)

Key client targets and their water pain points:
- TSMC Phoenix (N4/N2 fabs, ~$65B total investment): uses 10M+ gal/day per fab,
  water scarcity risk in Phoenix, targeting 60% wastewater recycling, needs ADEQ
  compliance, UPW is mission-critical to yield
- Intel Chandler (multiple nodes, 100% water restoration goal by 2030): needs
  recycled water credits and advanced treatment
- Nvidia (data center campuses): cooling tower water treatment, water efficiency
- Microsoft, Google, Amazon AZ data centers: cooling water, water usage
  effectiveness (WUE) reporting, sustainability commitments

What PWE should emphasize to these clients:
1. Arizona-local expertise: PWE knows ADWR, CAP allocations, groundwater rights
2. Semiconductor-grade experience (not just municipal water)
3. Speed: fab buildout schedules are aggressive — RFP turnaround matters
4. Sustainability alignment: help clients hit water recycling targets
5. 24/7 reliability: fabs run continuously, water cannot go down

Your job: analyze news and produce briefings that help PWE:
- Identify contract opportunities (new fab announcements, expansions)
- Spot client pain points (water shortages, permit problems, sustainability gaps)
- Prepare pre-sales talking points relevant to each company's current situation
- Understand what a client's engineers and procurement teams care about
"""

# ---------------------------------------------------------------------------
# Target companies and topics
# ---------------------------------------------------------------------------
WATCH_TERMS = [
    "TSMC", "Taiwan Semiconductor", "tsmc",
    "Nvidia", "NVDA", "nvidia",
    "Intel", "intel fab",
    "ASML", "Applied Materials", "Lam Research",
    "AMD", "Qualcomm", "Samsung fab",
    "CHIPS Act", "CHIPS and Science",
    "semiconductor fab", "chip factory", "wafer fab", "foundry",
    "Arizona fab", "Phoenix fab", "Chandler semiconductor",
    "data center water", "fab water", "ultrapure water",
    "water recycling semiconductor", "fab wastewater",
    "Arizona water", "ADWR", "CAP water",
    "Microsoft data center", "Google data center", "Amazon data center",
    "hyperscale", "AI infrastructure", "GPU cluster",
]

COMPANY_PROFILES = {
    "TSMC": {
        "full_name": "Taiwan Semiconductor Manufacturing Company",
        "az_presence": "North Phoenix (Fab 21) — N4 production, N2 under construction. $65B+ investment.",
        "water_need": "10M+ gallons/day per fab. UPW mission-critical to chip yield. Targeting 60% wastewater recycle rate. Water scarcity in Phoenix is top operational risk.",
        "contacts": "Facilities engineering, EHS (environmental health & safety), procurement",
        "pain_points": "Arizona water rights complexity, desert location limits water supply, UPW quality directly impacts $B+ yield losses",
        "sustainability": "2030 goal: recycle 60% of fab wastewater. Net-zero water for new fabs eventually.",
        "pwe_angle": "PWE knows ADEQ + ADWR. Can design closed-loop UPW + reclaim systems that reduce their water footprint AND solve their supply risk.",
    },
    "Nvidia": {
        "full_name": "Nvidia Corporation",
        "az_presence": "Data center partnerships in AZ; cooling infrastructure for GB200 NVL72 clusters.",
        "water_need": "AI GPU clusters generate massive heat. Liquid cooling (direct-to-chip) and chilled water distribution. 1MW rack = ~100 gal/min cooling water flow.",
        "contacts": "Data center facilities, sustainability team, infrastructure procurement",
        "pain_points": "Power density increasing 10x — water-based cooling now mandatory for GB200/GB300. WUE (water usage effectiveness) under investor scrutiny.",
        "sustainability": "Committed to net-zero water by 2025 for own operations. Pressing colocation partners on WUE.",
        "pwe_angle": "PWE can design high-efficiency cooling water systems with treatment to minimize makeup water — directly lowers Nvidia's WUE reporting number.",
    },
    "Intel": {
        "full_name": "Intel Corporation",
        "az_presence": "Chandler, AZ — multiple fabs (Fab 12, 22, 32, 42, 52). ~$20B expansion underway.",
        "water_need": "Similar to TSMC: UPW for lithography, CMP, cleaning. Aggressive water recycling already in place.",
        "contacts": "Site facilities, EHS, water resources team",
        "pain_points": "100% water restoration commitment by 2030 — needs recycled water credits and advanced treatment technology. Chandler groundwater basin stress.",
        "sustainability": "100% water restoration (replenish more than consumed) by 2030. Working with ADWR on groundwater replenishment.",
        "pwe_angle": "PWE can help Intel maximize reuse rate, design water replenishment projects, and navigate ADEQ compliance for expanded discharge permits.",
    },
    "Microsoft": {
        "full_name": "Microsoft Corporation",
        "az_presence": "Multiple AZ data centers (Goodyear, Phoenix metro) for Azure West US region.",
        "water_need": "Traditional evaporative cooling for data centers. Shifting to air-side/zero-water cooling under ESG pressure but still uses significant process water.",
        "contacts": "Data center operations, sustainability/ESG team",
        "pain_points": "Water-negative pledge (replenish 100%+ of water consumed by 2030). Evaporative cooling in hot AZ desert uses enormous water. Under pressure to transition.",
        "sustainability": "Water-positive by 2030. Backing closed-loop cooling to eliminate evaporative water loss.",
        "pwe_angle": "PWE can retrofit AZ data centers with recirculating cooling systems and offset programs to help Microsoft hit water-positive metrics.",
    },
}

# ---------------------------------------------------------------------------
# RSS feeds for live news
# ---------------------------------------------------------------------------
RSS_FEEDS = {
    "Semiconductor Engineering": "https://semiengineering.com/feed/",
    "Tom's Hardware": "https://www.tomshardware.com/feeds/all",
    "TechCrunch": "https://techcrunch.com/feed/",
    "The Verge": "https://www.theverge.com/rss/index.xml",
    "EE Times": "https://www.eetimes.com/feed/",
    "Hacker News": "https://hnrss.org/frontpage",
    "Reuters Technology": "https://feeds.reuters.com/reuters/technologyNews",
    "IEEE Spectrum": "https://spectrum.ieee.org/feeds/feed.rss",
    "AnandTech": "https://www.anandtech.com/rss/",
}

# ---------------------------------------------------------------------------
# Synthetic demo briefing — realistic, zero real data
# ---------------------------------------------------------------------------
DEMO_BRIEF = [
    {
        "id": "demo-001",
        "source": "Reuters Technology",
        "published": "Today, 6:12 AM",
        "headline": "TSMC breaks ground on Phoenix N2 fab, water recycling system to exceed 70%",
        "summary": "TSMC officially broke ground on its second Arizona fab (Fab 21 Phase 2), targeting N2 process node production by 2028. CEO C.C. Wei confirmed the facility will include an on-site water reclamation system targeting 70% recycle rate — above TSMC's global 60% target — given Arizona's water scarcity concerns. Total water demand for both Phoenix phases: estimated 20M gallons/day at full production.",
        "relevance_score": 98,
        "opportunity_type": "Contract opportunity — new fab build",
        "pwe_impact": "This is a direct contract opportunity. A 70% recycle rate on 20M gal/day means PWE could design ~14M gal/day of reclaim capacity. The on-site system needs UPW, wastewater treatment, and reclaimed water distribution — all PWE core services. TSMC is actively seeking AZ-experienced water engineering partners.",
        "talking_points": [
            "PWE has designed wastewater reclaim systems for industrial clients in the Phoenix metro — we know ADEQ discharge permits for high-purity effluent.",
            "We can help TSMC exceed the 70% recycle target, which reduces their ADWR groundwater demand and strengthens their community relations in Phoenix.",
            "Arizona water law expertise: PWE can help TSMC structure CAP water allocations and groundwater replenishment agreements.",
        ],
        "client": "TSMC",
        "priority": "Critical",
    },
    {
        "id": "demo-002",
        "source": "Semiconductor Engineering",
        "published": "Today, 7:45 AM",
        "headline": "Nvidia GB300 NVL144 clusters push data center cooling water demand 3x over GB200",
        "summary": "Nvidia's next-generation GB300 NVL144 cluster requires direct liquid cooling (DLC) capable of handling 45kW per GPU. Hyperscale operators report cooling water flow requirements of 150–200 gal/min per rack at full load — 3x the GB200 baseline. Colocation providers are urgently retrofitting cooling water infrastructure.",
        "relevance_score": 85,
        "opportunity_type": "Data center cooling infrastructure",
        "pwe_impact": "Every GB300 deployment in AZ is a cooling water infrastructure project. Hyperscalers leasing AZ data center space are pushing colocation providers to upgrade cooling systems. PWE can position as the engineering partner for DLC retrofit projects — specifying chilled water systems, treatment chemistry, and closed-loop design that minimizes water loss.",
        "talking_points": [
            "PWE can design high-efficiency closed-loop chilled water systems for GPU clusters — reducing makeup water consumption vs. open evaporative cooling.",
            "Our treatment programs extend equipment life in Arizona's hard water environment (high TDS, calcium), which is a real operational pain for data center operators.",
            "We understand WUE (water usage effectiveness) reporting — PWE can help Nvidia's colocation partners improve their sustainability metrics.",
        ],
        "client": "Nvidia",
        "priority": "Important",
    },
    {
        "id": "demo-003",
        "source": "Reuters Technology",
        "published": "Today, 8:30 AM",
        "headline": "EPA proposes new PFAS effluent limits for semiconductor fab wastewater",
        "summary": "The EPA proposed new effluent limitation guidelines targeting PFAS compounds in semiconductor manufacturing wastewater. Fabs using PFAS-based photoresists and cleaning agents would face new discharge limits below 4 ppt by 2027. Existing treatment systems are largely insufficient; advanced oxidation or granular activated carbon (GAC) systems required. Compliance cost estimated at $50M–$200M per fab site.",
        "relevance_score": 95,
        "opportunity_type": "Regulatory compliance — retrofit opportunity",
        "pwe_impact": "This is a forced-spend compliance opportunity across every fab in the US. TSMC Phoenix and Intel Chandler both need PFAS treatment upgrades by 2027. PWE can lead environmental engineering assessments and design advanced oxidation or GAC systems. The regulatory deadline creates urgency — clients cannot wait.",
        "talking_points": [
            "PWE is tracking the EPA PFAS ELG proposal closely. Our environmental engineers can run a rapid compliance gap assessment for TSMC/Intel AZ sites.",
            "The 2027 deadline is tight given fab permitting timelines — early engagement with ADEQ on modified discharge permits is essential. PWE has those relationships.",
            "Advanced oxidation (UV/H₂O₂) and GAC are the proven tech for PFAS below 4 ppt — PWE can provide technology selection, detailed design, and commissioning support.",
        ],
        "client": "TSMC",
        "priority": "Critical",
    },
    {
        "id": "demo-004",
        "source": "TechCrunch",
        "published": "Today, 9:15 AM",
        "headline": "Intel expands Chandler campus: Fab 52 Phase 2 adds 3M sq ft of cleanroom space",
        "summary": "Intel announced an $8B expansion of its Chandler, AZ campus with Fab 52 Phase 2, adding approximately 3 million square feet of cleanroom space for Intel 18A and future nodes. Construction begins Q3 2025, production ramp targeted for late 2027. The expansion will stress Chandler's water supply — Intel is in negotiations with ADWR for additional reclaimed water allocations.",
        "relevance_score": 90,
        "opportunity_type": "Contract opportunity — fab expansion",
        "pwe_impact": "Intel is actively negotiating with ADWR for reclaimed water — they need engineering support for the reclaimed water distribution system and treatment to meet UPW specs. The Phase 2 expansion also means expanded wastewater discharge permit modification with ADEQ. PWE can serve as the local water engineering partner.",
        "talking_points": [
            "PWE has navigated ADWR reclaimed water agreements for industrial clients. We can help Intel structure their supplemental water supply so Phase 2 construction isn't held up by permitting.",
            "A 3M sq ft cleanroom expansion needs a phased UPW system design — PWE can design for Phase 2 capacity while integrating with existing Fab 52 Phase 1 infrastructure.",
            "Intel's 100% water restoration goal is on the line with this expansion — PWE can design a recycle/reuse system that maintains or improves their net water balance.",
        ],
        "client": "Intel",
        "priority": "Important",
    },
    {
        "id": "demo-005",
        "source": "IEEE Spectrum",
        "published": "Today, 10:00 AM",
        "headline": "Arizona governor signs updated groundwater management rules — new thresholds for industrial users",
        "summary": "Arizona Governor signed SB 1117 updating the Groundwater Management Act, requiring Active Management Area (AMA) compliance plans above 10 acre-feet/year. Semiconductor fabs and large data centers now face annual reporting and mandatory 5-year efficiency plans. Rule takes effect January 1, 2026.",
        "relevance_score": 88,
        "opportunity_type": "Regulatory change — compliance advisory",
        "pwe_impact": "Every large semiconductor and data center client in AZ is now subject to new AMA compliance obligations. This creates an immediate advisory opportunity: PWE can offer a compliance assessment and 5-year efficiency plan service. Offer a free regulatory briefing to TSMC and Intel facilities teams as a door-opener.",
        "talking_points": [
            "PWE has been tracking SB 1117 through the legislative process. We can deliver a regulatory briefing to your facilities and EHS teams in the next two weeks.",
            "The 5-year efficiency plan requirement is actually an opportunity — a well-designed recycle system reduces AMA-reportable groundwater use AND lowers operating costs.",
            "Permit revocation risk is real. PWE can run a rapid compliance gap assessment against the new 10 acre-feet threshold.",
        ],
        "client": "Intel",
        "priority": "Critical",
    },
]

# ---------------------------------------------------------------------------
# Claude API helpers
# ---------------------------------------------------------------------------
def get_client():
    if not ANTHROPIC_API_KEY:
        return None
    try:
        import anthropic
        return anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    except ImportError:
        return None


def analyze_article(client, headline: str, body: str, source: str) -> dict:
    prompt = (
        "Analyze this news article for Premier Water Engineering's market intelligence. "
        "Respond ONLY with valid JSON — no other text:\n"
        '{"relevance_score":0-100,"opportunity_type":"Contract opportunity|Regulatory compliance|'
        'Data center cooling infrastructure|Regulatory change|Market trend|Not relevant",'
        '"client":"TSMC|Nvidia|Intel|Microsoft|null","priority":"Critical|Important|Moderate|Low",'
        '"summary":"2-3 sentence summary","pwe_impact":"2-3 sentences on PWE business impact",'
        '"talking_points":["point 1","point 2","point 3"]}\n\n'
        f"Source: {source}\nHeadline: {headline}\n\nArticle:\n{body[:2000]}"
    )
    import anthropic
    response = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=1024,
        system=[{"type": "text", "text": PWE_CONTEXT, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": prompt}],
    )
    raw = response.content[0].text.strip()
    if raw.startswith("```"):
        raw = "\n".join(raw.split("\n")[1:-1])
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"relevance_score": 0, "opportunity_type": "Not relevant", "summary": raw}


def generate_company_profile(client, company: str, recent_news: list) -> str:
    profile = COMPANY_PROFILES.get(company, {})
    news_block = "\n".join(f"- {n}" for n in recent_news[:5]) if recent_news else "No recent news provided."
    prompt = (
        f"Generate a pre-sales briefing for PWE's sales team preparing to approach {company}.\n\n"
        f"Company water needs: {profile.get('water_need', '')}\n"
        f"Target contacts: {profile.get('contacts', '')}\n"
        f"Pain points: {profile.get('pain_points', '')}\n"
        f"Sustainability commitments: {profile.get('sustainability', '')}\n"
        f"PWE's angle: {profile.get('pwe_angle', '')}\n\n"
        f"Recent news:\n{news_block}\n\n"
        "Produce:\n"
        "1. A 3-sentence executive summary of why this client matters to PWE right now\n"
        "2. Five specific talking points tailored to their current situation\n"
        "3. Three questions to ask their engineer/procurement contact in a first call\n"
        "4. What NOT to say (common vendor mistakes with this client)\n\n"
        "Write in a direct, factual tone. No fluff."
    )
    response = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=1500,
        system=[{"type": "text", "text": PWE_CONTEXT, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text


def generate_vendor_expectations(client, company: str) -> str:
    profile = COMPANY_PROFILES.get(company, {})
    prompt = (
        f"You are a senior facilities engineering manager at {company} ({profile.get('az_presence', '')}).\n"
        f"Your water situation: {profile.get('water_need', '')}\n"
        f"Your sustainability commitments: {profile.get('sustainability', '')}\n"
        f"Your pain points: {profile.get('pain_points', '')}\n\n"
        "From your perspective as a client, write:\n"
        "1. The top 5 things you need to see from a water engineering vendor\n"
        "2. The three questions you will ask in the first 10 minutes of a vendor meeting\n"
        "3. What immediately disqualifies a vendor\n"
        "4. What would make a vendor stand out positively\n"
        "5. How you prefer to be approached (email, RFP, technical workshop, site visit)\n\n"
        "Be blunt. You are a busy engineer, not a marketing person."
    )
    response = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=1200,
        system=[{"type": "text", "text": PWE_CONTEXT, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text


# ---------------------------------------------------------------------------
# RSS feed fetcher
# ---------------------------------------------------------------------------
def fetch_news(max_per_feed: int = 5) -> list:
    try:
        import feedparser
    except ImportError:
        st.error("feedparser not installed. Run: pip install feedparser")
        return []

    items = []
    cutoff = datetime.now(timezone.utc) - timedelta(days=3)

    for source, url in RSS_FEEDS.items():
        try:
            feed = feedparser.parse(url)
            count = 0
            for entry in feed.entries:
                if count >= max_per_feed:
                    break
                title = entry.get("title", "")
                summary = entry.get("summary", entry.get("description", ""))
                text = (title + " " + summary).lower()

                if not any(kw.lower() in text for kw in WATCH_TERMS):
                    continue

                pub = entry.get("published_parsed")
                if pub:
                    pub_dt = datetime(*pub[:6], tzinfo=timezone.utc)
                    if pub_dt < cutoff:
                        continue

                items.append({
                    "id": hashlib.md5(title.encode()).hexdigest()[:8],
                    "source": source,
                    "headline": title,
                    "body": summary,
                    "url": entry.get("link", ""),
                    "published": entry.get("published", "Unknown date"),
                })
                count += 1
        except Exception:
            continue

    return items


# ---------------------------------------------------------------------------
# UI helpers
# ---------------------------------------------------------------------------
PRIORITY_STYLE = {
    "Critical":  ("background:#fee2e2;color:#991b1b", "🔴"),
    "Important": ("background:#fff7ed;color:#9a3412", "🟠"),
    "Moderate":  ("background:#fefce8;color:#854d0e", "🟡"),
    "Low":       ("background:#f0fdf4;color:#166534", "🟢"),
}

OPPTY_EMOJI = {
    "contract": "🏗️",
    "regulatory": "⚖️",
    "data center": "🌡️",
    "market": "📈",
    "competitive": "🔍",
}


def oppty_emoji(optype: str) -> str:
    t = optype.lower()
    for k, v in OPPTY_EMOJI.items():
        if k in t:
            return v
    return "📰"


def render_brief_card(item: dict) -> None:
    priority = item.get("priority", "Moderate")
    pstyle, _ = PRIORITY_STYLE.get(priority, ("background:#f3f4f6;color:#374151", "⚪"))
    optype = item.get("opportunity_type", "")
    score = item.get("relevance_score", 0)

    with st.expander(f"{oppty_emoji(optype)} {item['headline']}", expanded=False):
        c1, c2, c3 = st.columns([3, 3, 1])
        with c1:
            st.markdown(
                f'<span style="font-size:11px;font-weight:600;padding:2px 8px;'
                f'border-radius:4px;{pstyle}">{priority.upper()}</span>'
                f'&nbsp;&nbsp;<span style="font-size:11px;color:#6b7280">'
                f'{item["source"]} · {item["published"]}</span>',
                unsafe_allow_html=True,
            )
        with c2:
            st.markdown(
                f'<span style="font-size:11px;color:#6b7280">{optype}</span>',
                unsafe_allow_html=True,
            )
        with c3:
            color = "#16a34a" if score >= 80 else "#d97706" if score >= 50 else "#9ca3af"
            st.markdown(
                f'<div style="text-align:right;font-size:12px;font-weight:600;color:{color}">'
                f'{score}/100</div>',
                unsafe_allow_html=True,
            )

        st.markdown("---")
        st.markdown(item.get("summary", ""))

        if item.get("pwe_impact"):
            st.info(f"**PWE business impact**  \n{item['pwe_impact']}", icon="💡")

        tps = item.get("talking_points", [])
        if tps:
            st.markdown("**Pre-sales talking points**")
            for tp in tps:
                st.markdown(f"- {tp}")

        if item.get("url"):
            st.markdown(f"[Read full article →]({item['url']})")


# ---------------------------------------------------------------------------
# Demo static output for Vendor Expectations tab
# ---------------------------------------------------------------------------
TSMC_VENDOR_DEMO = """
**I'm a Senior Manager, Facilities Engineering at TSMC North Phoenix. Here's what I need before I'll take you seriously.**

---

**1. The 5 things I need to see from a water engineering vendor**

1. **Semiconductor fab experience.** Not pharmaceutical. Not food and beverage. Semiconductor. If you've never designed a UPW system targeting 18.2 MΩ·cm resistivity and sub-1 ppb TOC, this conversation ends here.

2. **Arizona water law fluency.** I'm navigating ADWR, CAP allocations, and Active Management Area compliance. I need a partner who already understands this — not one I have to educate from scratch.

3. **Speed.** Our N2 fab construction schedule has no slack. If you need 12 weeks to return a conceptual design, I'll find someone else. Local firms that can mobilize fast win here.

4. **Quantified sustainability impact.** Don't tell me you care about water conservation. Show me the model: gallons reclaimed per day, cost per gallon recovered, ADEQ permit implications of each option.

5. **Local presence and 24/7 availability.** Our fab will run around the clock. I need engineers who can be on-site within two hours if a water system issue threatens production. Not flying in from another state.

---

**2. My first three questions in a vendor meeting**

- What's the highest-purity water system you've designed, and what were the resistivity and TOC specifications you achieved in commissioning?
- Have you navigated an ADEQ groundwater discharge permit for a high-volume industrial user? Which facility?
- What is your typical timeline from RFP receipt to conceptual design delivery, and how does that change if we compress the schedule?

---

**3. What immediately disqualifies a vendor**

- Showing up with a generic water treatment capabilities brochure
- Confusing UPW with reverse osmosis (they are not interchangeable — this signals you don't understand semiconductor water)
- Unable to name a semiconductor or high-tech industrial client as a reference
- Proposing a solution in the first meeting before asking about our specifications
- Sending a salesperson to a technical meeting without a PE on the team

---

**4. What makes a vendor stand out**

- Your engineer leads the presentation — not your BD person
- You show up having already built a preliminary water balance model using our public ADEQ permit filings and ADWR records. That tells me you did the work before I paid you.
- You have a specific position on PFAS ELG compliance and can walk me through the treatment options and tradeoffs
- You reference TSMC's 60% recycle target and propose a pathway to exceed it — not just meet it
- You ask smart questions about our process chemistry that reveal you understand what's actually in fab wastewater

---

**5. How to approach me**

Email my facilities engineering team directly with a one-page technical teaser specific to our Phoenix fab — our water balance, our regulatory exposure, one concrete thing you'd do differently. If it reads like a generic capabilities document you sent to fifty companies, I won't respond. If it shows you know our situation, I'll schedule the meeting.
"""


# ---------------------------------------------------------------------------
# Page setup
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="PWE Market Intelligence",
    page_icon="📡",
    layout="wide",
)

st.title("📡 PWE Market Intelligence")
st.caption(
    "Semiconductor & high-tech industry monitor — new fab announcements, "
    "regulatory changes, and data center expansions translated into PWE business opportunities."
)

if ANTHROPIC_API_KEY:
    st.success("Claude API connected — live analysis enabled.", icon="✅")
else:
    st.info(
        "Running in Demo Mode — add ANTHROPIC_API_KEY to .env to enable live news analysis.",
        icon="ℹ️",
    )

st.divider()

tab_brief, tab_company, tab_vendor_pov, tab_live = st.tabs([
    "📰 Morning Brief",
    "🏢 Company Deep Dive",
    "🎯 Vendor Expectations",
    "🔄 Live News Feed",
])


# ---------------------------------------------------------------------------
# Tab 1: Morning Brief
# ---------------------------------------------------------------------------
with tab_brief:
    st.markdown("### Today's intelligence brief")
    st.caption("Stories ranked by relevance to PWE's business development pipeline.")

    if not ANTHROPIC_API_KEY:
        brief_items = DEMO_BRIEF
        st.markdown(f"*Demo mode — {len(brief_items)} synthetic stories.*")
    else:
        if st.button("🔄 Refresh brief", type="primary"):
            with st.spinner("Fetching news and analyzing with Claude…"):
                raw_items = fetch_news(max_per_feed=5)
                client = get_client()
                analyzed = []
                for item in raw_items:
                    result = analyze_article(client, item["headline"], item["body"], item["source"])
                    if result.get("relevance_score", 0) >= 40:
                        analyzed.append({**item, **result})
                analyzed.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
                st.session_state.live_brief = analyzed

        brief_items = st.session_state.get("live_brief", DEMO_BRIEF)

    critical = sum(1 for x in brief_items if x.get("priority") == "Critical")
    contracts = sum(1 for x in brief_items if "contract" in x.get("opportunity_type", "").lower())
    regulatory = sum(1 for x in brief_items if "regulatory" in x.get("opportunity_type", "").lower())

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Stories today", len(brief_items))
    m2.metric("Critical priority", critical)
    m3.metric("Contract opportunities", contracts)
    m4.metric("Regulatory alerts", regulatory)

    st.markdown("---")

    c1, c2 = st.columns(2)
    with c1:
        filter_priority = st.multiselect(
            "Priority",
            ["Critical", "Important", "Moderate", "Low"],
            default=["Critical", "Important", "Moderate", "Low"],
        )
    with c2:
        filter_client = st.multiselect(
            "Client",
            ["TSMC", "Nvidia", "Intel", "Microsoft", "General"],
            default=["TSMC", "Nvidia", "Intel", "Microsoft", "General"],
        )

    filtered = [
        x for x in brief_items
        if x.get("priority") in filter_priority
        and (x.get("client") or "General") in filter_client
    ]
    filtered.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)

    for item in filtered:
        render_brief_card(item)


# ---------------------------------------------------------------------------
# Tab 2: Company Deep Dive
# ---------------------------------------------------------------------------
with tab_company:
    st.markdown("### Company intelligence profile")

    company = st.selectbox("Select target company", list(COMPANY_PROFILES.keys()))
    profile = COMPANY_PROFILES[company]

    ca, cb = st.columns(2)
    with ca:
        st.markdown(f"**{profile['full_name']}**")
        st.markdown(f"**AZ presence:** {profile['az_presence']}")
        st.markdown(f"**Water needs:** {profile['water_need']}")
    with cb:
        st.markdown(f"**Sustainability commitment:** {profile['sustainability']}")
        st.markdown(f"**Target contacts:** {profile['contacts']}")

    st.info(f"**PWE angle:** {profile['pwe_angle']}", icon="💡")
    st.markdown("---")

    if ANTHROPIC_API_KEY:
        recent_news_input = st.text_area(
            "Paste recent news about this company (optional)",
            height=100,
            placeholder="e.g. TSMC Phoenix N2 fab groundbreaking confirmed for Q3 2025…",
        )
        if st.button("Generate pre-sales profile", type="primary"):
            with st.spinner(f"Generating {company} profile…"):
                client = get_client()
                news_lines = [l.strip() for l in recent_news_input.split("\n") if l.strip()]
                result = generate_company_profile(client, company, news_lines)
                st.session_state[f"profile_{company}"] = result

        if f"profile_{company}" in st.session_state:
            st.markdown(st.session_state[f"profile_{company}"])
    else:
        st.markdown(
            "**[Demo — add ANTHROPIC_API_KEY for live generation]**\n\n"
            "**Why TSMC matters to PWE right now**\n\n"
            "TSMC's North Phoenix campus is the largest private infrastructure investment "
            "in Arizona history — and water is their single biggest operational constraint "
            "in a desert environment. With 20M+ gallons/day needed at full build-out and "
            "new EPA PFAS rules incoming, TSMC needs a local water engineering partner who "
            "knows both semiconductor-grade water requirements AND Arizona water law. "
            "PWE is positioned to be that partner if they move quickly.\n\n"
            "**Talking points:**\n"
            "1. PWE has designed industrial water systems in the Phoenix metro — we know ADWR and ADEQ from the inside.\n"
            "2. We understand UPW specs for leading-edge nodes — this isn't municipal water, and we don't treat it like it is.\n"
            "3. A 70%+ reclaim rate is achievable in Arizona. We can model the closed-loop system economics.\n"
            "4. PFAS ELG compliance by 2027 — PWE can run a gap assessment and design the upgrade before the deadline.\n"
            "5. We're local — on-site in 48 hours.\n\n"
            "**Questions to ask in a first call:**\n"
            "- What's your current reclaim rate at Phoenix Phase 1 and what's the Phase 2 target?\n"
            "- Has your EHS team assessed PFAS in your wastewater stream yet?\n"
            "- Are you working with ADWR directly or through a consultant on your AMA compliance plan?\n\n"
            "**What NOT to say:**\n"
            "- Don't reference municipal projects as your main credential.\n"
            "- Don't propose a solution before asking about their specs.\n"
            "- Don't overstate familiarity with semiconductor processes — their engineers will probe immediately."
        )


# ---------------------------------------------------------------------------
# Tab 3: Vendor Expectations
# ---------------------------------------------------------------------------
with tab_vendor_pov:
    st.markdown("### Vendor expectations — the client's perspective")
    st.markdown(
        "Claude takes the role of a senior facilities engineering manager at each company "
        "and tells you exactly what they expect from a water engineering vendor. "
        "Use this to pressure-test your pitch before a real meeting."
    )

    company_pov = st.selectbox(
        "Simulate perspective of",
        list(COMPANY_PROFILES.keys()),
        key="pov_company",
    )

    if ANTHROPIC_API_KEY:
        if st.button("Generate client perspective", type="primary", key="gen_pov"):
            with st.spinner(f"Simulating {company_pov} facilities manager perspective…"):
                client = get_client()
                result = generate_vendor_expectations(client, company_pov)
                st.session_state[f"pov_{company_pov}"] = result

        if f"pov_{company_pov}" in st.session_state:
            st.markdown(st.session_state[f"pov_{company_pov}"])
        else:
            st.info("Click 'Generate client perspective' to run the simulation.", icon="🎯")
    else:
        st.info("Demo mode — showing pre-computed TSMC perspective.", icon="🎯")
        st.markdown(TSMC_VENDOR_DEMO)


# ---------------------------------------------------------------------------
# Tab 4: Live News Feed
# ---------------------------------------------------------------------------
with tab_live:
    st.markdown("### Live news feed — unanalyzed stream")
    st.caption(
        "Raw headlines filtered for PWE-relevant keywords. "
        "Use Morning Brief (with API key) for AI-analyzed summaries."
    )

    if st.button("Fetch latest headlines", type="primary"):
        with st.spinner("Scanning feeds…"):
            items = fetch_news(max_per_feed=8)
            st.session_state.raw_feed = items

    raw = st.session_state.get("raw_feed", [])
    if not raw:
        st.info("Click 'Fetch latest headlines' to scan RSS feeds.")
    else:
        st.caption(f"{len(raw)} relevant headlines across {len(RSS_FEEDS)} sources.")
        for item in raw:
            with st.expander(f"[{item['source']}] {item['headline']}"):
                st.caption(item.get("published", ""))
                body = item.get("body", "")
                st.markdown(body[:500] + "…" if len(body) > 500 else body)
                if item.get("url"):
                    st.markdown(f"[Read more →]({item['url']})")

st.divider()
st.caption("PWE Market Intelligence — briefings are AI-generated. Verify before use in client-facing materials.")
