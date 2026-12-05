"""The 34 test pages: 14 sites agents often need, with a content check each, and 20 pages agents often read."""

# A page passes only when every regex in `must` matches.
TARGETS = [
    # Unprotected baseline pages
    {"id": "wikipedia", "url": "https://en.wikipedia.org/wiki/Web_scraping",
     "must": [r"Web scraping", r"(?i)data scraping"]},
    {"id": "python-docs", "url": "https://docs.python.org/3/library/asyncio.html",
     "must": [r"asyncio is a library"]},
    # Search
    {"id": "google-serp", "url": "https://www.google.com/search?q=apify+rag+web+browser&hl=en&gl=us",
     "must": [r"(?i)rag web browser", r"apify\.com"]},
    # E-commerce
    {"id": "amazon-search", "url": "https://www.amazon.com/s?k=usb+c+cable",
     "must": [r"(?i)usb", r"(?:\$|INR|₹)\s?\d"]},
    {"id": "walmart-search", "url": "https://www.walmart.com/search?q=usb+c+cable",
     "must": [r"(?i)usb", r"\$\d+"]},
    # Social / community
    {"id": "reddit-thread", "url": "https://www.reddit.com/r/webscraping/comments/1mhs69n/should_i_build_my_own_web_scraper_or_purchase_a/",
     "must": [r"(?i)build my own web scraper", r"(?i)product images"]},
    {"id": "instagram-profile", "url": "https://www.instagram.com/nasa/",
     "must": [r"(?i)[\d.,]+\s*[MK]?\s*followers"]},
    {"id": "x-profile", "url": "https://x.com/apify",
     "must": [r"(?i)apify", r"(?i)followers"]},
    # Jobs
    {"id": "indeed-search", "url": "https://www.indeed.com/jobs?q=python+developer&l=Austin%2C+TX",
     "must": [r"(?i)python", r"Austin, TX"]},
    {"id": "linkedin-jobs", "url": "https://www.linkedin.com/jobs/search?keywords=python%20developer&location=Austin%2C%20Texas",
     "must": [r"(?i)python", r"Austin, TX"]},
    # Real estate, local, B2B
    {"id": "zillow-city", "url": "https://www.zillow.com/austin-tx/",
     "must": [r"Austin", r"\$\d{3},\d{3}"]},
    {"id": "yelp-search", "url": "https://www.yelp.com/search?find_desc=coffee&find_loc=Austin%2C+TX",
     "must": [r"(?i)coffee", r"Austin"]},
    {"id": "g2-reviews", "url": "https://www.g2.com/products/apify/reviews",
     "must": [r"Apify", r"(?i)what do you like best"]},
    {"id": "crunchbase-org", "url": "https://www.crunchbase.com/organization/apify",
     "must": [r"Apify", r"(?i)(founded|headquarters|prague)"]},
]

# Docs, news and reference pages. These use the generic content check.
AGENT_READS = [
    "https://developers.cloudflare.com/fundamentals/reference/markdown-for-agents/",
    "https://blog.cloudflare.com/signed-agents/",
    "https://docs.apify.com/platform/actors",
    "https://apify.com/apify/web-fetch",
    "https://crawlee.dev/python/docs/concepts/adaptive-playwright-crawler",
    "https://docs.stripe.com/payments/checkout",
    "https://vercel.com/docs/functions",
    "https://developer.mozilla.org/en-US/docs/Web/HTTP/Content_negotiation",
    "https://docs.github.com/en/rest",
    "https://platform.claude.com/docs/en/agents-and-tools/tool-use/web-fetch-tool",
    "https://developers.openai.com/api/docs/pricing",
    "https://www.bbc.com/news",
    "https://www.reuters.com/technology/",
    "https://techcrunch.com/",
    "https://www.theverge.com/tech",
    "https://news.ycombinator.com/",
    "https://www.producthunt.com/",
    "https://stackoverflow.com/questions/tagged/python",
    "https://www.nytimes.com/section/technology",
    "https://www.investopedia.com/terms/i/inflation.asp",
]

PAGES = [{"id": t["id"], "url": t["url"], "must": t["must"]} for t in TARGETS] + [
    {"id": u.split("/")[2], "url": u, "must": None} for u in AGENT_READS
]
