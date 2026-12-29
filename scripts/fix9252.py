"""One-time correction of the Dec. 29 basketball roundup. No new posts."""
from html import unescape
import os
import re
import requests

from clarify_tennis_9034 import read

SITE = "https://prentissnews.com"
POST = SITE + "/wp-json/wp/v2/posts/9252"
SLUG = "booneville-girls-jumpertown-boys-both-face-close-basketball-results-on-dec-29-621e8161b628"
TITLE = "Booneville girls set for Starkville rematch, Jumpertown boys fall 55-53 at Blue Mountain"
EXCERPT = ("Booneville and Starkville are scheduled to play at 6 p.m. Dec. 29 in the Gerald Snider Classic. "
           "Jumpertown led 32-28 at halftime before Blue Mountain rallied in the fourth quarter.")
NOV = "https://www.maxpreps.com/ms/basketball/girls/game/booneville-vs-starkville/11-24-2026/?c=e20b6a69-483a-410c-8424-d31496b7b396"
NOTICE = ("Correction, Dec. 29, 2026 — An earlier version incorrectly reported a result for the Booneville girls before tipoff. "
          "The 43-37 score was from Nov. 24. The earlier version also reversed the halftime lead in the boys game. "
          "Jumpertown led Blue Mountain 32-28.")


def plain(t):
    return " ".join(unescape(re.sub("<[^>]+>", " ", t)).replace("’", "'").replace("–", "-").split())


def check(p):
    if (p["id"], p["status"], p["slug"], p["date_gmt"], p["author"], p["featured_media"], sorted(p["categories"]), p["tags"]) != (
            9252, "publish", SLUG, "2026-12-29T19:16:00", 1, 9251, [2, 81], []):
        raise ValueError("Unexpected post or metadata")
    if p["link"] != SITE + "/prentiss-county-news/" + SLUG + "/":
        raise ValueError("Permalink changed")


def revised(body):
    if body.count("<h2>Jumpertown boys fall late at Blue Mountain</h2>") != 1 or body.count("trailed 32-28 at halftime") != 1:
        raise ValueError("Recheck field format")
    second = body[body.index("<h2>Jumpertown boys"):]
    second = second.replace("trailed 32-28 at halftime", "led 32-28 at halftime")
    return (
        "<h2>Booneville girls set for 6 p.m. rematch</h2>\n"
        "<p>Booneville and Starkville are scheduled to play at 6 p.m. Central on Tuesday, Dec. 29, in the Gerald Snider Classic. "
        "MaxPreps lists the girls basketball game as a non-district matchup at a neutral site.</p>\n"
        f'<p>Booneville beat Starkville <a href="{NOV}" rel="noopener">43-37 on Nov. 24</a>. '
        "That six-point margin was the Blue Devils’ closest win in their first 11 games.</p>\n"
        "<p>Booneville enters the rematch at 10-1 overall and 4-0 in district play. The Blue Devils have won six straight, "
        "scoring at least 58 points in each win. Starkville is 11-3 after winning six of seven since the first meeting.</p>\n"
        + second.rstrip() + "\n<p><em>" + NOTICE + "</em></p>")


def verify(content):
    text = plain(content)
    for expected in [plain(NOTICE), "43-37 on Nov. 24", "led 32-28 at halftime", "scheduled to play at 6 p.m. Central",
                     "lost 55-53 at Blue Mountain", "Blue Mountain won the final period 17-10"]:
        if expected not in text:
            raise ValueError("Check corrected text")
    if "trailed 32-28" in text or "beat Starkville 43-37 on Tuesday" in text:
        raise ValueError("Stale wording")


def main():
    if os.environ["WORDPRESS_BASE_URL"].rstrip("/") not in (SITE, "https://www.prentissnews.com"):
        raise ValueError("Wrong site")
    with requests.Session() as editor:
        editor.auth = (os.environ["WORDPRESS_USERNAME"], os.environ["WORDPRESS_APP_PASSWORD"])
        p = read(editor, POST, context="edit")
        check(p)
        if plain(NOTICE) not in plain(p["content"]["raw"]):
            if (p["modified_gmt"] != "2026-12-29T19:16:00" or "both face close basketball results" not in p["title"]["raw"]
                    or "won a rematch" not in p["excerpt"]["raw"] or "beat Starkville 43-37 on Tuesday" not in p["content"]["raw"]):
                raise ValueError("Edited after review")
            update = revised(p["content"]["raw"])
            verify(update)
            for route in ["/autosaves", "/revisions"]:
                if any(item["modified_gmt"] > p["modified_gmt"] for item in read(editor, POST + route, context="edit")):
                    raise ValueError("Pending revision")
            again = read(editor, POST, context="edit")
            check(again)
            if any(again[k] != p[k] for k in ("modified_gmt", "title", "content", "excerpt")):
                raise ValueError("Concurrent edit")
            response = editor.post(POST, json=dict(content=update, title=TITLE, excerpt=EXCERPT), timeout=30, allow_redirects=False)
            if response.status_code != 200:
                raise ValueError(f"Reconcile before retry. HTTP {response.status_code}")
    with requests.Session() as public:
        p = read(public, POST)
        check(p)
        verify(p["content"]["rendered"])
        if plain(p["title"]["rendered"]) != TITLE or plain(p["excerpt"]["rendered"]) != EXCERPT:
            raise ValueError("Check public headline or excerpt")
        page = public.get(p["link"], timeout=30)
        page.raise_for_status()
        verify(page.text)
    print("Verified original public post 9252, corrections and metadata.")


if __name__ == "__main__":
    main()
