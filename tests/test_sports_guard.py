import pytest

from rss_to_wp.rewriter.sports_guard import sports_conflict


PREVIEW = {"text": "Booneville beat Starkville 43–37 on Nov. 24. MaxPreps lists the rematch for 6 p.m. Central."}
FINAL = {"text": "Jumpertown led early. The Cougars cut the gap to 32–28 by halftime."}


@pytest.mark.parametrize("field,claim", [
    ("headline", "Booneville girls top Starkville in rematch"),
    ("body", "<h2>Booneville girls top Starkville in rematch</h2>"),
    ("excerpt", "Booneville’s girls won a rematch with Starkville."),
])
def test_preview_is_not_a_final(field, claim):
    assert sports_conflict([PREVIEW, FINAL], {field: claim})


def test_prior_result_in_preview_and_other_final_allowed():
    assert not sports_conflict([PREVIEW, FINAL], {
        "headline": "Booneville girls set for rematch, Jumpertown boys fall 55-53",
        "body": "<p>Booneville beat Starkville 43-37 on Nov. 24.</p>"
                "<p>The Cardinals led 32-28 at halftime.</p>",
    })
    assert not sports_conflict([FINAL], {"body": "Blue Mountain won the rematch."})


@pytest.mark.parametrize("claim", [
    "The Cardinals outscored Blue Mountain 22-13, trailed 32-28 at halftime, and lost late.",
    "The Cougars led 32–28 at halftime.",
])
def test_reversed_halftime(claim):
    assert sports_conflict([FINAL], {"body": claim})


def test_other_scores_and_correct_attribution():
    assert not sports_conflict([FINAL], {"body": "The Cougars trailed 32-28 at halftime. Another team trailed 36-26 at halftime."})
