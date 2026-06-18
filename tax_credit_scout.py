#!/usr/bin/env python3
"""
Tax Credit Intelligence Scout — Eden Branding LLC
Searches 5 sources for companies signaling tax credit opportunities,
compiles a briefing, and emails it to the recipient.

Required env vars:
  ANTHROPIC_API_KEY   — Anthropic API key
  GMAIL_ADDRESS       — Gmail address used to send (must have App Password enabled)
  GMAIL_APP_PASSWORD  — Gmail App Password (not your regular password)
  RECIPIENT_EMAIL     — Who gets the report (defaults to samanthadawkins@gmail.com)
  LOOKBACK_DAYS       — How many days back to search (default: 1; use 30 for first run)
"""

import os
import json
import smtplib
import datetime
import textwrap
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import anthropic
from duckduckgo_search import DDGS

# ── Config ────────────────────────────────────────────────────────────────────
RECIPIENT_EMAIL    = os.environ.get("RECIPIENT_EMAIL", "samanthadawkins@gmail.com")
SENDER_EMAIL       = os.environ.get("GMAIL_ADDRESS", "")
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")
ANTHROPIC_API_KEY  = os.environ.get("ANTHROPIC_API_KEY", "")
LOOKBACK_DAYS      = int(os.environ.get("LOOKBACK_DAYS", "1"))

# 5 search angles covering different signal sources
SEARCH_QUERIES = [
    # 1. State economic development press releases
    "site:georgia.org OR site:njeda.com OR site:texaswideopenforbusiness.com new facility jobs hiring 2026",
    # 2. PR Newswire / Business Wire expansions
    "site:prnewswire.com OR site:businesswire.com company expansion new location hiring jobs 2026",
    # 3. HQ relocations and multi-state moves
    "company headquarters relocation new state \"net new jobs\" OR \"new hires\" 2026",
    # 4. Job board mass hiring signals
    "company opening \"new facility\" OR \"new plant\" OR \"new campus\" hiring 500 OR 1000 OR \"hundreds of jobs\" 2026",
    # 5. Area development / site selection magazines
    "site:areadevelopment.com OR site:businessfacilities.com expansion manufacturing jobs 2026",
]

TAX_CREDIT_SIGNALS = [
    "new facility", "new plant", "new campus", "new location", "new headquarters",
    "expansion", "relocating", "opening", "new jobs", "net new", "hiring",
    "new site", "breaking ground", "groundbreaking", "ribbon cutting",
]


def web_search(query: str, max_results: int = 8) -> list[dict]:
    """Run a DuckDuckGo search and return results."""
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(
                query,
                timelimit=f"m{LOOKBACK_DAYS}" if LOOKBACK_DAYS <= 7 else "m",
                max_results=max_results,
            ))
        return results
    except Exception as e:
        print(f"  Search error for '{query[:60]}': {e}")
        return []


def gather_raw_signals() -> list[dict]:
    """Run all 5 searches and deduplicate by URL."""
    print("Searching 5 sources...")
    seen_urls: set[str] = set()
    all_results: list[dict] = []

    for i, query in enumerate(SEARCH_QUERIES, 1):
        print(f"  [{i}/5] {query[:70]}...")
        results = web_search(query)
        for r in results:
            url = r.get("href", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                all_results.append(r)
        print(f"         → {len(results)} results")

    print(f"Total unique signals: {len(all_results)}")
    return all_results


def analyze_with_claude(raw_signals: list[dict]) -> str:
    """Use Claude to filter, score, and format leads from raw search results."""
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    signals_text = "\n\n".join(
        f"[{i+1}] TITLE: {r.get('title','')}\n"
        f"    URL: {r.get('href','')}\n"
        f"    SNIPPET: {r.get('body','')[:300]}"
        for i, r in enumerate(raw_signals)
    )

    today = datetime.date.today().strftime("%B %d, %Y")
    lookback_label = f"past {LOOKBACK_DAYS} day{'s' if LOOKBACK_DAYS != 1 else ''}"

    prompt = f"""You are a business development analyst for Eden Branding LLC, a tax credit consulting firm.
Today is {today}. You are preparing the daily Tax Credit Intelligence Briefing for Samantha Dawkins.

TASK: From the raw search results below (covering the {lookback_label}), identify companies that are
strong candidates for tax credit services. Focus on:
  • Companies opening new facilities in a new state
  • Companies announcing net new hiring (50+ jobs preferred)
  • Companies relocating headquarters to a new state
  • Companies expanding manufacturing capacity
  • Any signal that they will be hiring workers in large volumes
  • Cross-state expansion (e.g., a NJ company opening a Georgia site)

For each qualifying lead, extract and format:
  1. Company Name
  2. Signal Type (New Facility / Expansion / Relocation / Mass Hire)
  3. Location (city, state)
  4. Investment amount (if known)
  5. Jobs created (number and type)
  6. Timeline / status
  7. Why this is a tax credit opportunity
  8. Contact info: website, email, phone — whatever is available in the snippet
  9. Source URL

Only include leads where there is a genuine tax credit opportunity signal. Skip generic business news.
If fewer than 3 strong leads are found, note that and include the best partial signals.

Format as clean, structured HTML sections (no <html>/<body> tags, just the inner content).
Use <div class="lead"> for each company. Each lead should have:
  <h2>Company Name — Location</h2>
  <span class="signal">SIGNAL TYPE</span>
  <div class="meta"> key facts </div>
  <div class="contact-box"> contact info and source URL </div>
  <div class="why-matters"> why this is a tax credit opportunity </div>

RAW SEARCH RESULTS:
{signals_text}

Produce the HTML lead cards now. Do not wrap in markdown code blocks."""

    print("Analyzing with Claude...")
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text


def build_html_email(leads_html: str, lookback_days: int) -> str:
    today = datetime.date.today().strftime("%B %d, %Y")
    start_date = (datetime.date.today() - datetime.timedelta(days=lookback_days)).strftime("%B %d, %Y")

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
  body {{ font-family: Arial, sans-serif; background: #f4f6f9; margin: 0; padding: 0; }}
  .wrapper {{ max-width: 720px; margin: 0 auto; background: #ffffff; }}
  .header {{ background: #1a2e4a; padding: 28px 32px; }}
  .header h1 {{ color: #ffffff; margin: 0; font-size: 22px; letter-spacing: 1px; }}
  .header p {{ color: #8aafd4; margin: 6px 0 0; font-size: 13px; }}
  .summary-bar {{ background: #e8f0fb; padding: 14px 32px; border-left: 4px solid #2563eb; }}
  .summary-bar p {{ margin: 0; font-size: 14px; color: #1e3a5f; }}
  .section-title {{ background: #f0f4ff; padding: 10px 32px; font-size: 12px; font-weight: bold;
                    color: #2563eb; text-transform: uppercase; letter-spacing: 1px;
                    border-left: 4px solid #2563eb; }}
  .lead {{ margin: 0; padding: 20px 32px; border-bottom: 1px solid #eee; }}
  .lead h2 {{ font-size: 16px; color: #1a2e4a; margin: 0 0 4px; }}
  .lead .signal {{ display: inline-block; background: #dcfce7; color: #166534; font-size: 11px;
                   font-weight: bold; padding: 3px 8px; border-radius: 4px; margin-bottom: 10px; }}
  .lead .signal.reloc {{ background: #fef9c3; color: #854d0e; }}
  .lead .signal.expand {{ background: #dbeafe; color: #1e40af; }}
  .lead .meta {{ font-size: 13px; color: #374151; line-height: 1.7; }}
  .lead .meta b {{ color: #1a2e4a; }}
  .contact-box {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px;
                  padding: 10px 14px; margin-top: 10px; font-size: 12px; color: #475569; }}
  .contact-box a {{ color: #2563eb; text-decoration: none; }}
  .why-matters {{ background: #fff7ed; border-left: 3px solid #f97316; padding: 8px 12px;
                  border-radius: 0 4px 4px 0; font-size: 12px; color: #7c2d12; margin-top: 10px; }}
  .footer {{ background: #1a2e4a; padding: 20px 32px; }}
  .footer p {{ color: #8aafd4; font-size: 11px; margin: 4px 0; }}
</style>
</head>
<body>
<div class="wrapper">
  <div class="header">
    <h1>EDEN BRANDING LLC — Tax Credit Intelligence Report</h1>
    <p>Coverage: {start_date} – {today} &nbsp;|&nbsp; Generated {today}</p>
  </div>
  <div class="summary-bar">
    <p><b>Signal sources:</b> State economic development offices &bull; PRNewswire / BusinessWire &bull;
    HQ relocation trackers &bull; Site selection publications &bull; Mass hiring announcements</p>
  </div>
  <div class="section-title">Today's Tax Credit Opportunity Leads</div>
  {leads_html}
  <div class="footer">
    <p><b style="color:#fff">EDEN Branding LLC — Daily Tax Credit Intelligence</b></p>
    <p>Delivered automatically every morning. Searches cover: new facility openings,
    interstate relocations, mass hiring, WOTC-eligible expansions.</p>
    <p>Powered by 5-source web search + Claude AI analysis.</p>
  </div>
</div>
</body>
</html>"""


def send_email(html_body: str, text_body: str) -> None:
    today = datetime.date.today().strftime("%B %d, %Y")
    subject = f"Tax Credit Intelligence Report — {today}"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = SENDER_EMAIL
    msg["To"]      = RECIPIENT_EMAIL
    msg.attach(MIMEText(text_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    print(f"Sending email to {RECIPIENT_EMAIL}...")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(SENDER_EMAIL, GMAIL_APP_PASSWORD)
        server.sendmail(SENDER_EMAIL, RECIPIENT_EMAIL, msg.as_string())
    print("Email sent successfully.")


def main() -> None:
    print(f"=== Tax Credit Scout | Lookback: {LOOKBACK_DAYS} day(s) ===")

    if not ANTHROPIC_API_KEY:
        raise EnvironmentError("ANTHROPIC_API_KEY is not set.")
    if not SENDER_EMAIL or not GMAIL_APP_PASSWORD:
        raise EnvironmentError("GMAIL_ADDRESS and GMAIL_APP_PASSWORD must be set.")

    raw_signals  = gather_raw_signals()
    leads_html   = analyze_with_claude(raw_signals)
    html_email   = build_html_email(leads_html, LOOKBACK_DAYS)
    plain_text   = textwrap.dedent(f"""
        EDEN BRANDING LLC — Tax Credit Intelligence Report
        Generated: {datetime.date.today()}
        Lookback: {LOOKBACK_DAYS} day(s)

        See HTML version for full formatted report with contact details.

        Sources: State economic development offices, PRNewswire/BusinessWire,
        HQ relocation trackers, site selection publications, mass hiring announcements.
    """).strip()

    send_email(html_email, plain_text)
    print("=== Done ===")


if __name__ == "__main__":
    main()
