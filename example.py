from router import fetch_for_agent

page = fetch_for_agent("https://docs.python.org/3/library/asyncio.html", must=[r"asyncio"])
print(page["step"], page["cost_usd"])

places = fetch_for_agent("https://www.yelp.com/search?find_desc=coffee&find_loc=Austin%2C+TX",
                         must=[r"\d\.\d \(\d[\d.,k]* reviews?\)"])
print(places["step"], places["cost_usd"])
