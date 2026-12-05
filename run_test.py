"""Run the router on the 34 test pages in pages.py and save the results to results/.

Usage: pip install tiktoken, then python run_test.py (needs APIFY_TOKEN).
"""
import json
import os
import time
from datetime import datetime, timezone

import httpx
import tiktoken

from pages import PAGES
from router import AGENT_UA, fetch_for_agent

enc = tiktoken.get_encoding("o200k_base")


def tokens(text):
    return len(enc.encode(text or "", disallowed_special=()))


rows = []
for page in PAGES:
    t0 = time.monotonic()
    res = fetch_for_agent(page["url"], page["must"])
    try:
        html = httpx.get(page["url"], headers={"User-Agent": AGENT_UA}, follow_redirects=True, timeout=40).text
    except httpx.HTTPError:
        html = ""
    row = {"id": page["id"], "set": "target" if page["must"] else "agent_read", "step": res["step"],
           "tried": res["tried"], "cost_usd": res["cost_usd"], "step_costs": res["step_costs"],
           "tokens_to_model": tokens(res["content"]), "raw_html_tokens": tokens(html),
           "secs": round(time.monotonic() - t0, 1),
           "content_head": (res["content"] or "")[:3000]}  # first 3k characters, to check each result by hand
    rows.append(row)
    print(f"{row['id'][:28]:28s} step={str(row['step']):9s} cost=${row['cost_usd']:<8} "
          f"tokens={row['tokens_to_model']:<7} html_tokens={row['raw_html_tokens']:<7} tried={row['tried']}", flush=True)

stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%MZ")
os.makedirs("results", exist_ok=True)
json.dump(rows, open(f"results/router_{stamp}.json", "w"), indent=1)
served = [r for r in rows if r["step"]]
print(f"\nserved {len(served)} of {len(rows)} pages, total cost ${sum(r['cost_usd'] for r in rows):.4f}")
for step in ("markdown", "http", "web_fetch", "actor"):
    print(f"  {step:9s} {sum(r['step'] == step for r in rows)}")
