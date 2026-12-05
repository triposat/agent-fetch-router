# agent-fetch-router

A fetch tool for AI agents that tries the cheapest way first. For each URL, it makes one free request, then calls [Apify Web Fetch](https://apify.com/apify/web-fetch), then runs a platform-specific [Apify Actor](https://apify.com/store). It returns the first result that holds real data, not a block page.

It goes with the article [Build vs buy the web data layer for your AI agent](https://blog.apify.com/build-vs-buy-web-data-layer-ai-agent/).

## Quick start

You need Python 3.10 or later and an [Apify API token](https://console.apify.com/settings/integrations). The Apify Free plan is enough.

```bash
pip install -r requirements.txt
export APIFY_TOKEN="your-apify-token"
python example.py
```

The example fetches a docs page and a Yelp search. It prints the step that served each page and its cost in USD:

```text
http 0.0
web_fetch 0.0015
```

## Use it in your agent

```python
from router import fetch_for_agent

page = fetch_for_agent("https://www.amazon.com/s?k=usb+c+cable", must=[r"\$\d"])
print(page["step"], page["cost_usd"])
content = page["content"]  # send only this to the model
```

- `must` is a list of regular expressions that the page must match, such as a price. Pass them whenever you know what the page should contain.
- `content` is the page as Markdown, text, or JSON. It's `None` if every step failed.
- Register `fetch_for_agent()` as a tool in your agent framework. Treat `content` as untrusted input, and keep it separate from your system prompt.
- Change `AGENT_UA` in `router.py` to your agent's name and a contact URL.

## How it works

| Step | What it does | Cost |
|---|---|---|
| 1. Free request | Asks the site for Markdown and reads the HTML if the site sends that instead. If only the page's embedded JSON matches `must`, it returns that JSON. | Free |
| 2. Web Fetch | Fetches the page as Markdown, then tries once more with a 3-second wait for JavaScript. | Per fetch |
| 3. Actor | Runs the site's Actor from `ACTORS`, with a spending limit of $0.50. | Per event or result |

A content check runs after each step, and the router stops at the first step that passes. `ACTORS` covers Google, Instagram, G2, and Reddit with these Actors:

- [Google Search Results Scraper](https://apify.com/apify/google-search-scraper)
- [Instagram Profile Scraper](https://apify.com/apify/instagram-profile-scraper)
- [G2 Reviews & Products Scraper](https://apify.com/automation-lab/g2-scraper)
- [Reddit Scraper - Posts, Comments, Search & Subreddits](https://apify.com/harshmaur/reddit-scraper)

Actor runs can take minutes. If your agent answers users in real time, run the Actor step as a background job.

## Add a site

Find a matching Actor in [Apify Store](https://apify.com/store), and add one line to `ACTORS` in `router.py`. Give the Actor's name, a function that builds its input from the URL, and a field that a real result must contain:

```python
"example.com": ("username~actor-name", lambda url: {"startUrls": [{"url": url}]}, "price"),
```

## Before production

The router moves to the next step after any error. For production, also add these:

- Retries by error type. On HTTP 429, wait and follow the `Retry-After` header. On a timeout or HTTP 5xx, retry once.
- A page cache and a per-domain rate limit.
- A short-lived cache of which step worked for each domain. The step that serves a site can change from run to run.

## Run it as an MCP tool

To let any MCP client call the router as one tool, deploy it as an Apify Actor:

1. Create a Python Actor with `apify create` from the [Apify CLI](https://docs.apify.com/cli/docs), and copy `router.py` and `content_check.py` into it.
2. Give its input schema two fields, `url` and `must`. Its main code calls `fetch_for_agent()` and saves the result to the run's default dataset.
3. Deploy it with `apify push`.
4. Add it to the Apify MCP server URL: `https://mcp.apify.com/?tools=actors,apify/web-fetch,<your-username>/<actor-name>`

## Reproduce the article's test

`run_test.py` runs the router on the 34 pages in `pages.py` and saves the results to `results/`. A full run uses about $0.07 of Apify usage.

```bash
pip install tiktoken
python run_test.py
```

## License

MIT
