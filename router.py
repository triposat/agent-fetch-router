"""Cheapest-first fetch router for an AI agent, built from Apify pieces.

Steps, in order: one free request that asks for Markdown and reads the HTML if the
site sends that, then Apify Web Fetch, then a platform-specific Actor from Apify Store.
The content check runs after every step, and only the final result goes back to the model.
"""
import json
import os
import re
import time
from urllib.parse import urlsplit

import httpx
from bs4 import BeautifulSoup

from content_check import looks_real

API = "https://api.apify.com/v2"
WEB_FETCH = "https://web-fetch.apify.actor/"
FETCH_PRICE = 0.0015  # USD per Web Fetch call on the Free and Starter plans
AGENT_UA = "MyAgent/1.0 (+https://example.com/contact)"  # say who you are and how to reach you
JSON_SCRIPT = re.compile(
    r"<script[^>]*(?:application/ld\+json|application/json|__NEXT_DATA__)[^>]*>(.*?)</script>",
    re.I | re.S,
)
DONE = {"SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"}

# Platform-specific Actors that return structured fields: (Actor, input, required field)
ACTORS = {
    "google.com": ("apify~google-search-scraper",
                   lambda url: {"queries": url, "maxPagesPerQuery": 1}, "organicResults"),
    "instagram.com": ("apify~instagram-profile-scraper",
                      lambda url: {"usernames": [url.rstrip("/").split("/")[-1]]}, "followersCount"),
    "g2.com": ("automation-lab~g2-scraper",
               lambda url: {"mode": "product_reviews", "productUrls": [url], "maxReviews": 5}, None),
    "reddit.com": ("harshmaur~reddit-scraper",
                   lambda url: {"startUrls": [{"url": url}], "maxPostsCount": 1,
                                "crawlCommentsPerPost": False}, "title"),
}


def html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()
    return " ".join(soup.get_text(" ").split())


def step_direct(web, url, must):
    """Free. One request: sites that support Markdown send it, the rest send HTML."""
    r = web.get(url, headers={"User-Agent": AGENT_UA, "Accept": "text/markdown, text/html;q=0.5"})
    if r.status_code >= 400:
        return "http", None, 0.0
    if "markdown" in r.headers.get("content-type", ""):
        return "markdown", (r.text if looks_real(r.text, must) else None), 0.0
    text = html_to_text(r.text)
    if looks_real(text, must):
        return "http", text, 0.0
    data = " ".join(JSON_SCRIPT.findall(r.text))  # some sites ship page data as embedded JSON
    if must and looks_real(data, must):
        return "http", data[:60000], 0.0
    return "http", None, 0.0


def step_web_fetch(api, url, must):
    cost = 0.0
    for wait in (None, 3000):  # the second try waits 3 seconds for JavaScript to render
        params = {"url": url, "formats": "markdown"} | ({"wait": wait} if wait else {})
        cost += FETCH_PRICE  # count every attempt
        try:
            r = api.get(WEB_FETCH, params=params, timeout=180)
            is_json = r.headers.get("content-type", "").startswith("application/json")
            markdown = (r.json().get("markdown") or "") if is_json else ""
        except (httpx.HTTPError, ValueError):  # a timeout or a bad response moves on to the next try
            continue
        if looks_real(" ".join(markdown.split()), must):
            return "web_fetch", markdown, cost
    return "web_fetch", None, cost


def step_actor(api, url, must):
    host = urlsplit(url).netloc
    match = next((v for k, v in ACTORS.items() if host.endswith(k)), None)
    if not match:
        return "actor", None, 0.0
    actor, make_input, field = match
    run = api.post(f"{API}/acts/{actor}/runs", json=make_input(url),
                   params={"maxTotalChargeUsd": 0.5, "waitForFinish": 60}).json()["data"]
    deadline = time.monotonic() + 300  # stop waiting 5 minutes after the first 60-second wait
    while run["status"] not in DONE:  # long runs: check every 10 s instead of one long request
        if time.monotonic() > deadline:
            run = api.post(f"{API}/actor-runs/{run['id']}/abort").json()["data"]
            break
        time.sleep(10)
        run = api.get(f"{API}/actor-runs/{run['id']}").json()["data"]
    for _ in range(6):  # the run's cost settles a few seconds after it finishes
        if run.get("usageTotalUsd"):
            break
        time.sleep(5)
        run = api.get(f"{API}/actor-runs/{run['id']}").json()["data"]
    cost = float(run.get("usageTotalUsd") or 0)
    if run["status"] != "SUCCEEDED":
        return "actor", None, cost
    items = api.get(f"{API}/datasets/{run['defaultDatasetId']}/items",
                    params={"clean": 1, "limit": 5}).json()
    if items and (field is None or any(field in item for item in items)):
        return "actor", json.dumps(items)[:60000], cost
    return "actor", None, cost


STEPS = [("http", step_direct), ("web_fetch", step_web_fetch), ("actor", step_actor)]


def fetch_for_agent(url: str, must: list[str] | None = None) -> dict:
    """The agent's fetch tool. Returns the first result that passes the content check."""
    auth = {"Authorization": f"Bearer {os.environ['APIFY_TOKEN']}"}
    spent, tried, step_costs = 0.0, [], {}
    with httpx.Client(follow_redirects=True, timeout=40) as web, \
         httpx.Client(headers=auth, timeout=300) as api:
        for name, step in STEPS:
            client = web if name == "http" else api
            try:
                name, content, cost = step(client, url, must)  # name says which method answered
            except (httpx.HTTPError, ValueError, KeyError):
                content, cost = None, 0.0
            spent += cost
            tried.append(name)
            step_costs[name] = round(cost, 5)
            if content:
                return {"url": url, "step": name, "tried": tried, "step_costs": step_costs,
                        "cost_usd": round(spent, 5), "content": content}
    return {"url": url, "step": None, "tried": tried, "step_costs": step_costs,
            "cost_usd": round(spent, 5), "content": None}
