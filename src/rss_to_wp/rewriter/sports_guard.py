"""Reject two specific kinds of score attribution errors in sports roundups."""
import re

from rss_to_wp.editorial import plain_text

_SCORE = r"\b(\d{1,3})\s*[-–—]\s*(\d{1,3})\b"
# Match only the scheduled game, not an earlier meeting cited in a preview.
_PREVIEW = re.compile(
    r"\b(?:lists? (?:the )?rematch for|rematch (?:is )?(?:set|scheduled) for|"
    r"scheduled to (?:meet|play) again at)\s+\d"
)
_RESULT = re.compile(
    r"\b(?:won|wins?|lost|loses?|took|takes?)\s+(?:a |the |their )?rematch\b"
    r"|\b(?:beat|beats|defeated|defeats|tops?|topped|edges?|edged|routs?|routed)"
    r"\s+[\w .'-]{1,45}?\s+in\s+(?:a |the |their )?rematch\b"
)
_HALF = re.compile(
    r"\b(led|trailed|cut the gap to|cut the deficit to|trimmed the deficit to)\s+"
    + _SCORE + r"\s+(?:at|by) (?:the half|halftime)\b"
)


def _halves(text):
    for match in _HALF.finditer(text):
        verb, first, second = match.groups()
        # Require the same explicit subject for claims about trailing. In a
        # compound sentence the last team mentioned can be the opponent.
        start = re.split(r"[.!?\n]", text[:match.start()])[-1].strip()
        subject = re.sub(r"^the ", "", start)
        yield (int(first), int(second)), subject, verb == "led"


def sports_conflict(sources, article):
    """Return a reason for holding a disputed result, never insert a score."""
    evidence = [plain_text(s.get("text", "")).casefold() for s in sources]
    claims = [plain_text(article.get(field, "")).casefold()
              for field in ("headline", "excerpt", "body")]
    for source in evidence:
        if _PREVIEW.search(source) and any(_RESULT.search(text) for text in claims):
            return "The source schedules a rematch. Do not report a winner without a final."
        for score, team, leads in _halves(source):
            if not team or len(team.split()) > 5:
                continue
            for text in claims:
                for points, subject, ahead in _halves(text):
                    if score != points:
                        continue
                    if (subject == team and ahead != leads) or (
                        not ahead and not leads and subject != team
                    ):
                        return "Check which team trailed at halftime against the original record."
    return None
