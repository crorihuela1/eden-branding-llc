#!/usr/bin/env python3
"""
Tax Credit Leads Daily Research Agent
Searches multiple sources for companies that are strong prospects for
tax credit services (WOTC, state incentives, new markets, energy credits, etc.)
and emails a formatted HTML report to the configured recipient.

Required environment variables:
  ANTHROPIC_API_KEY   - Anthropic API key for research orchestration
  SERP_API_KEY        - SerpAPI key for web search (https://serpapi.com)
  GMAIL_SENDER        - Gmail address to send from (must have App Password set)
  GMAIL_APP_PASSWORD  - Gmail App Password (not your login password)
  REPORT_RECIPIENT    - Email address to send the report to
"""

import os
import json
import smtplib
import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import anthropic
import requests

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]
SERP_API_KEY = os.environ["SERP_API_KEY"]
GMAIL_SENDER = os.environ["GMAIL_SENDER"]
GMAIL_APP_PASSWORD = os.environ["GMAIL_APP_PASSWORD"]
REPORT_RECIPIENT = os.environ.get("REPORT_RECIPIENT", "samanthadawkins@gmail.com")

TODAY = datetime.date.today()
LOOKBACK_DAYS = int(os.environ.get("LOOKBACK_DAYS", "1"))  # 1 for daily, 30 for first run

# ---------------------------------------------------------------------------
# Search hooks — each entry maps a prospect signal to search queries
# ---------------------------------------------------------------------------
HOOKS = [
    {
        "hook": "New HQ / Facility Relocation",
        "description": "Company relocating or opening a new headquarters",
        "queries": [
            f'"new headquarters" OR "relocates headquarters" hiring site:prnewswire.com OR site:businesswire.com after:{TODAY - datetime.timedelta(days=LOOKBACK_DAYS)}',
            f'"opening new facility" OR "breaks ground" jobs "new location" {TODAY.year}',
        ],
    },
    {
        "hook": "Manufacturing Reshoring",
        "description": "Company bringing production back to the US — large hiring surge",
        "queries": [
            f'manufacturing reshoring "new plant" OR "new factory" jobs {TODAY.year} announcement',
            f'"bringing production" OR "onshoring" OR "reshoring" jobs facility {TODAY.year}',
        ],
    },
    {
        "hook": "Large Hiring Surge (WOTC Signal)",
        "description": "Company announcing 200+ new hires — prime WOTC candidates",
        "queries": [
            f'"hiring" "500 jobs" OR "300 jobs" OR "200 jobs" announcement {TODAY.year} site:prnewswire.com',
            f'"creating jobs" OR "new positions" company announcement {TODAY.year}',
        ],
    },
    {
        "hook": "Federal / State Grant Recipient",
        "description": "Company receiving public funds tied to job creation",
        "queries": [
            f'"state grant" OR "federal grant" "new jobs" company expansion {TODAY.year}',
            f'economic development award "tax credits" company expansion {TODAY.year}',
        ],
    },
    {
        "hook": "Franchise Expansion",
        "description": "Franchise brand opening new units — each location is a WOTC opportunity",
        "queries": [
            f'franchise "new locations" OR "expanding" hiring announcement {TODAY.year}',
        ],
    },
    {
        "hook": "Hospitality / Hotel Grand Opening",
        "description": "New hotel or resort opening — hospitality is WOTC-heavy",
        "queries": [
            f'hotel resort "grand opening" OR "groundbreaking" hiring jobs {TODAY.year}',
        ],
    },
    {
        "hook": "Healthcare Facility Expansion",
        "description": "Hospital or clinic expansion — large non-profit hiring pool",
        "queries": [
            f'hospital "new facility" OR "expansion" groundbreaking hiring {TODAY.year}',
        ],
    },
    {
        "hook": "Data Center / Tech Infrastructure Build-Out",
        "description": "Rapid headcount growth supporting new data center construction",
        "queries": [
            f'"data center" "new facility" OR "expansion" jobs hiring {TODAY.year}',
        ],
    },
    {
        "hook": "Renewable Energy Project Groundbreaking",
        "description": "Solar, wind, or battery storage project — energy tax credits + construction jobs",
        "queries": [
            f'solar wind "groundbreaking" "new jobs" OR "creating jobs" {TODAY.year}',
        ],
    },
    {
        "hook": "Opportunity Zone / Enterprise Zone Investment",
        "description": "Company investing in a designated OZ — stacked federal/state credits possible",
        "queries": [
            f'"opportunity zone" investment "new jobs" company {TODAY.year}',
        ],
    },
    {
        "hook": "M&A — Combined Entity Scaling Headcount",
        "description": "Post-merger hiring wave creates WOTC + state incentive opportunities",
        "queries": [
            f'acquisition merger "hiring" "new facility" OR "expanding" {TODAY.year}',
        ],
    },
    {
        "hook": "VC / PE Funding Round — Rapid Scaling",
        "description": "Freshly funded company opening offices and hiring fast",
        "queries": [
            f'"series B" OR "series C" "new office" OR "hiring" expansion {TODAY.year}',
        ],
    },
]


# ---------------------------------------------------------------------------
# SerpAPI web search helper
# ---------------------------------------------------------------------------
def serp_search(query: str, num: int = 5) -> list[dict]:
    """Return top organic results for a query via SerpAPI."""
    params = {
        "engine": "google",
        "q": query,
        "num": num,
        "api_key": SERP_API_KEY,
    }
    resp = requests.get("https://serpapi.com/search", params=params, timeout=20)
    resp.raise_for_status()
    data = resp.json()
    return data.get("organic_results", [])


# ---------------------------------------------------------------------------
# Claude research agent
# ---------------------------------------------------------------------------
def research_leads() -> list[dict]:
    """
    Use Claude as an orchestrator: feed it search results from all hooks,
    ask it to extract structured leads.
    """
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    # Gather raw search results across all hooks
    raw_results = []
    for hook in HOOKS:
        for query in hook["queries"]:
            try:
                results = serp_search(query, num=3)
                for r in results:
                    raw_results.append({
                        "hook": hook["hook"],
                        "hook_description": hook["description"],
                        "title": r.get("title", ""),
                        "snippet": r.get("snippet", ""),
                        "link": r.get("link", ""),
                    })
            except Exception as e:
                print(f"Search error for '{query[:60]}': {e}")

    if not raw_results:
        return []

    prompt = f"""You are a lead-research specialist for a tax credit consulting firm.
Today's date: {TODAY.isoformat()}
Lookback window: last {LOOKBACK_DAYS} day(s).

Below are raw search results collected across {len(HOOKS)} prospect-signal hooks.
Extract every unique COMPANY that appears to be a real lead — i.e., a business that
is expanding, relocating, hiring, building a new facility, or otherwise showing
signals that make them a strong prospect for tax credit services (WOTC, state
incentives, new markets credits, energy credits, R&D credits, etc.).

For each company output a JSON object with these exact keys:
  company        - company name
  location       - city, state (if known)
  hook           - the signal type from the search result
  signal_detail  - one sentence describing what they are doing
  jobs_created   - number of jobs if mentioned, else "N/A"
  website        - company website URL if available, else "N/A"
  contact        - any contact name, email, phone found in results, else "N/A"
  source_url     - URL of the press release or article
  why_prospect   - one sentence on which specific tax credit(s) likely apply

Return a JSON array of these objects. Return ONLY valid JSON — no extra text.
Deduplicate: one entry per company. Aim for at least 20 leads.

RAW SEARCH RESULTS:
{json.dumps(raw_results, indent=2)[:60000]}
"""

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=8096,
        messages=[{"role": "user", "content": prompt}],
    )

    content = message.content[0].text.strip()
    # Strip markdown code fences if present
    if content.startswith("```"):
        content = content.split("```")[1]
        if content.startswith("json"):
            content = content[4:]
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        print("JSON parse error — returning empty list")
        return []


# ---------------------------------------------------------------------------
# HTML report builder
# ---------------------------------------------------------------------------
def build_html_report(leads: list[dict]) -> str:
    today_str = TODAY.strftime("%B %d, %Y")
    lookback_label = f"Last {LOOKBACK_DAYS} Day{'s' if LOOKBACK_DAYS != 1 else ''}"

    rows = ""
    for i, lead in enumerate(leads, 1):
        bg = "#ffffff" if i % 2 == 0 else "#f9f9f9"
        website = lead.get("website", "N/A")
        website_cell = (
            f'<a href="{website}" style="color:#1a73e8;">{website}</a>'
            if website != "N/A" and website.startswith("http")
            else website
        )
        source = lead.get("source_url", "#")
        rows += f"""
        <tr style="background:{bg};">
          <td style="padding:8px 10px;font-weight:600;">{lead.get('company','')}</td>
          <td style="padding:8px 10px;">{lead.get('location','N/A')}</td>
          <td style="padding:8px 10px;">
            <span style="background:#e8f0fe;color:#1a73e8;padding:2px 8px;border-radius:12px;font-size:12px;white-space:nowrap;">
              {lead.get('hook','')}
            </span>
          </td>
          <td style="padding:8px 10px;">{lead.get('signal_detail','')}</td>
          <td style="padding:8px 10px;text-align:center;">{lead.get('jobs_created','N/A')}</td>
          <td style="padding:8px 10px;">{lead.get('why_prospect','')}</td>
          <td style="padding:8px 10px;">{website_cell}</td>
          <td style="padding:8px 10px;">{lead.get('contact','N/A')}</td>
          <td style="padding:8px 10px;font-size:11px;">
            <a href="{source}" style="color:#1a73e8;">Source</a>
          </td>
        </tr>"""

    hook_summary = ""
    from collections import Counter
    hook_counts = Counter(lead.get("hook", "Other") for lead in leads)
    for hook, count in hook_counts.most_common():
        hook_summary += f'<li><strong>{hook}</strong>: {count} lead{"s" if count != 1 else ""}</li>'

    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <style>
    body {{ font-family: Arial, sans-serif; color: #333; margin: 0; padding: 20px; }}
    h1 {{ color: #1a73e8; font-size: 22px; }}
    h2 {{ color: #444; font-size: 16px; border-bottom: 2px solid #e0e0e0; padding-bottom: 6px; }}
    table {{ border-collapse: collapse; width: 100%; font-size: 13px; }}
    th {{ background: #1a73e8; color: white; padding: 10px; text-align: left; }}
    td {{ border-bottom: 1px solid #e0e0e0; vertical-align: top; }}
    .badge {{ display:inline-block; background:#e8f0fe; color:#1a73e8; padding:2px 8px; border-radius:12px; font-size:12px; }}
    .footer {{ font-size:11px; color:#888; margin-top:20px; }}
  </style>
</head>
<body>
  <h1>🎯 Tax Credit Leads Report — {today_str}</h1>
  <p style="color:#666;">Coverage window: <strong>{lookback_label}</strong> &nbsp;|&nbsp; Total leads: <strong>{len(leads)}</strong></p>

  <h2>Signal Breakdown</h2>
  <ul>{hook_summary}</ul>

  <h2>Lead Table</h2>
  <table>
    <thead>
      <tr>
        <th>Company</th>
        <th>Location</th>
        <th>Hook / Signal</th>
        <th>What They're Doing</th>
        <th>Jobs</th>
        <th>Why They're a Prospect</th>
        <th>Website</th>
        <th>Contact</th>
        <th>Source</th>
      </tr>
    </thead>
    <tbody>
      {rows}
    </tbody>
  </table>

  <p class="footer">
    Generated by Eden Branding LLC Tax Credit Leads Agent &bull; {today_str}<br>
    Sources: PR Newswire, BusinessWire, GlobeNewswire, State Economic Development Offices,
    Construction Permit Filings, Federal Contract Awards, Franchise Expansion Announcements
  </p>
</body>
</html>"""


# ---------------------------------------------------------------------------
# Email sender
# ---------------------------------------------------------------------------
def send_email(html_body: str, subject: str):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = GMAIL_SENDER
    msg["To"] = REPORT_RECIPIENT
    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(GMAIL_SENDER, GMAIL_APP_PASSWORD)
        server.sendmail(GMAIL_SENDER, REPORT_RECIPIENT, msg.as_string())
    print(f"Report sent to {REPORT_RECIPIENT}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    print(f"Running tax credit leads research — lookback: {LOOKBACK_DAYS} day(s)")
    leads = research_leads()
    if not leads:
        print("No leads found — skipping email.")
        return

    label = "Monthly Recap" if LOOKBACK_DAYS > 7 else "Daily Report"
    subject = f"Tax Credit Leads {label} — {TODAY.strftime('%B %d, %Y')} ({len(leads)} leads)"
    html = build_html_report(leads)
    send_email(html, subject)
    print(f"Done. {len(leads)} leads delivered.")


if __name__ == "__main__":
    main()
