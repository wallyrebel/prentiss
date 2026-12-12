"""Correct two attributions on the published Dec. 12 Prentiss cheer schedule."""
import os
import re
from html import unescape

import requests

from clarify_tennis_9034 import read


POST = "https://prentissnews.com/wp-json/wp/v2/posts/9146"
SLUG = "booneville-cheers-at-222-as-baldwyn-and-new-site-bookend-the-2a-game-day-field-daf2cae72932"
SCHOOL = "https://www.facebook.com/1462795812522464/posts/1804865374982171"
RESULTS = "https://www.misshsaa.com/2025/12/15/2025-sprit-winners/"
OLD_BULLETIN = ("In the Class 2A varsity Game Day field, Baldwyn School District said Saturday morning "
                "that its cheerleaders were competing in Jackson, according to the district announcement referenced by the association.")
NEW_BULLETIN = f'Baldwyn School District <a href="{SCHOOL}">announced Saturday morning</a> that its cheerleaders were competing in Jackson.'
NEW_RESULT = f'Eupora won the Class 2A Game Day cheer title in the <a href="{RESULTS}">association’s 2025 results</a>.'
OLD_RESULT = r"Eupora is identified on the schedule as last year(?:’|'|&#8217;|&rsquo;)s 2A Game Day cheer title winner\."


def revised(body):
    if body.count(OLD_BULLETIN) != 1 or len(re.findall(OLD_RESULT, body)) != 1:
        raise ValueError("The published source sentences changed. Review the post again.")
    return re.sub(OLD_RESULT, lambda _: NEW_RESULT, body.replace(OLD_BULLETIN, NEW_BULLETIN))


def main():
    if os.environ["WORDPRESS_BASE_URL"].rstrip("/") not in {"https://prentissnews.com", "https://www.prentissnews.com"}:
        raise ValueError("Unexpected publisher")
    with requests.Session() as editor:
        editor.auth = (os.environ["WORDPRESS_USERNAME"], os.environ["WORDPRESS_APP_PASSWORD"])
        post = read(editor, POST, context="edit")
        if (post["id"], post["status"], post["slug"], post["featured_media"]) != (9146, "publish", SLUG, 9145):
            raise ValueError("Unexpected publication state")
        body = post["content"]["raw"]
        if not (NEW_BULLETIN in body and NEW_RESULT in body):
            if post["modified_gmt"] != "2026-12-12T19:13:11":
                raise ValueError("Another editor changed the post. Reconcile before writing.")
            updated = revised(body)
            current = read(editor, POST, context="edit")
            if current["modified_gmt"] != post["modified_gmt"] or current["content"]["raw"] != body:
                raise ValueError("Another edit is in progress")
            response = editor.post(POST, json={"content": updated}, timeout=30)
            response.raise_for_status()
    with requests.Session() as public:
        record = read(public, POST)
        assert record["status"] == "publish" and record["link"] == post["link"]
        response = public.get(record["link"], timeout=25)
        response.raise_for_status()
        for html in (record["content"]["rendered"], response.text):
            assert SCHOOL in html and RESULTS in html and OLD_BULLETIN not in unescape(html)
            assert "Eupora won the Class 2A Game Day cheer title" in unescape(html)
    print("Verified the school announcement and 2025 results on the original public permalink.")


if __name__ == "__main__":
    main()
