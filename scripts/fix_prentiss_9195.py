"""One-time correction to the original Booneville report. No new posts."""
from html import unescape
import os
import re

import requests

from clarify_tennis_9034 import read

SITE = "https://prentissnews.com"
POST = SITE + "/wp-json/wp/v2/posts/9195"
SLUG = "booneville-takes-150-combined-home-record-into-tupelo-doubleheader-after-jasper-ends-boys-streak-347cb63323ab"
MODIFIED = "2026-12-20T04:25:47"
BOYS = "https://www.maxpreps.com/ms/basketball/game/booneville-vs-tupelo/12-21-2026/?c=0226599b-57c1-4ed2-9f1b-ffeb58e3690e"
GIRLS = "https://www.maxpreps.com/ms/basketball/girls/game/booneville-vs-tupelo/12-21-2026/?c=77017d87-a193-43d4-99e3-0be70160224a"
FINAL = "https://www.maxpreps.com/inter-state/basketball/game/jasper-al-vs-tupelo-ms/12-18-2026/?c=8915e9a4-edc1-4608-a2d1-c48804876c98"
EXCERPT = ("Booneville hosts Tupelo on Monday, Dec. 21. The girls are scheduled to play at 6 p.m. "
           "and the boys at 7:30 p.m. The two Booneville teams are a combined 15-0 at home.")
NOTICE = ("Correction, Dec. 19, 2026 — An earlier version reversed the outcome of Friday’s game "
          "and misstated the site of Monday’s boys game. Tupelo beat Jasper 77-64. "
          "Booneville hosts Tupelo on Monday. Saturday’s game against Jasper was at a neutral site.")


def plain(text):
    return " ".join(unescape(re.sub("<[^>]+>", " ", text)).replace("’", "'").split())


def revised(body):
    changes = [
        (r"a Monday non-district doubleheader at Booneville", "a non-district doubleheader at Booneville on Monday, Dec. 21"),
        (r"The girls game is listed for 6 p\.m\., and the boys game for 7:30 p\.m\.",
         f'The <a href="{GIRLS}">girls game</a> is listed for 6 p.m., and the <a href="{BOYS}">boys game</a> for 7:30 p.m.'),
        (r"MaxPreps reports that Booneville(?:’|'|&#8217;|&rsquo;)s teams have combined for a 15-0 home record this season\.",
         "The two teams are a combined 15-0 at home, based on their separate MaxPreps records."),
        (r"The schedule page also lists the boys(?:’|'|&#8217;|&rsquo;) non-district game against Tupelo as a neutral-site contest\.",
         "MaxPreps lists the game against Jasper as a neutral-site contest."),
        ("after a 77-64 loss to Jasper on Friday", f'after a <a href="{FINAL}">77-64 win over Jasper</a> on Friday'),
        (r"<p><em>Sources:", f"<p><em>{NOTICE}</em></p>\n<p><em>Sources:"),
    ]
    for pattern, replacement in changes:
        body, count = re.subn(pattern, lambda _: replacement, body)
        if count != 1:
            raise ValueError("Original wording changed. Check the post before editing.")
    return body


def verify(body):
    text = plain(body)
    for marker in (BOYS, GIRLS, FINAL, "8fd8aefc-b6bd-43e7-bfd8-e0a47a2a2931"):
        if marker not in body:
            raise ValueError("Expected source link missing")
    for marker in ("77-64 win over Jasper", "game against Jasper as a neutral-site contest",
                   "Booneville hosts Tupelo on Monday", "Correction, Dec. 19, 2026",
                   "based on their separate MaxPreps records"):
        if marker not in text:
            raise ValueError("Correction not confirmed")
    if "77-64 loss to Jasper" in text or "against Tupelo as a neutral-site contest" in text:
        raise ValueError("Earlier wording still present")


def check_post(post):
    if (post["id"], post["status"], post["slug"], post["featured_media"]) != (9195, "publish", SLUG, 9194):
        raise ValueError("Unexpected post or publication state")
    if post["link"] != SITE + "/prentiss-county-news/" + SLUG + "/":
        raise ValueError("Original permalink changed")


def main():
    if os.environ["WORDPRESS_BASE_URL"].rstrip("/") not in (SITE, "https://www.prentissnews.com"):
        raise ValueError("Unexpected publisher")
    with requests.Session() as editor:
        editor.auth = (os.environ["WORDPRESS_USERNAME"], os.environ["WORDPRESS_APP_PASSWORD"])
        post = read(editor, POST, context="edit")
        check_post(post)
        body = post["content"]["raw"]
        if "Correction, Dec. 19, 2026" not in body:
            if post["modified_gmt"] != MODIFIED or "according to MaxPreps schedules cited by MaxPreps" not in post["excerpt"]["raw"]:
                raise ValueError("Post changed since review")
            update = revised(body)
            verify(update)
            current = read(editor, POST, context="edit")
            check_post(current)
            for key in ("modified_gmt", "title", "content", "excerpt"):
                if current[key] != post[key]:
                    raise ValueError("Concurrent edit. Stop.")
            response = editor.post(POST, json={"content": update, "excerpt": EXCERPT},
                                   timeout=30, allow_redirects=False)
            if response.status_code != 200:
                raise ValueError(f"Reconcile before any retry. HTTP {response.status_code}")
        else:
            verify(body)
    with requests.Session() as public:
        after = read(public, POST)
        check_post(after)
        verify(after["content"]["rendered"])
        if plain(after["excerpt"]["rendered"]) != EXCERPT:
            raise ValueError("Check public excerpt")
        page = public.get(after["link"], timeout=25)
        page.raise_for_status()
        verify(page.text)
    print("Confirmed the 77-64 win, corrected game locations and schedule links on post 9195.")


if __name__ == "__main__":
    main()
