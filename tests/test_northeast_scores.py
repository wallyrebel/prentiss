from datetime import datetime, timedelta

from bs4 import BeautifulSoup
import pytest
import requests

from rss_to_wp.feeds.northeast_scores import CENTRAL, COLLEGE, read_final
from rss_to_wp.feeds import northeast_scores


def box(status, total="70"):
    return BeautifulSoup(f"""
      <article class="game-boxscore bkb">
        <div class="head"><h1><span>{COLLEGE}</span><span>vs.</span><span>Visitors</span>
        <span>November 20, 2026</span></h1></div>
        <div class="linescore"><table><tr><th>{status}</th><th class="score">1</th>
        <th class="score">2</th><th class="score total">T</th></tr>
        <tr><th scope="row">{COLLEGE}</th><td class="score">30</td><td class="score">40</td>
        <td class="score total">{total}</td></tr>
        <tr><th scope="row">Visitors</th><td class="score">31</td><td class="score">30</td>
        <td class="score total">61</td></tr></table></div>
        <div class="team-stats"><table><tr><th>Stat</th><th>{COLLEGE}</th><th>Visitors</th></tr>
        <tr><th scope="row">Rebounds</th><td>35</td><td>30</td></tr></table></div>
      </article><footer>Previous game scores are not evidence</footer>""", "html.parser")


def test_only_confirmed_matching_box_scores_supply_evidence():
    day = datetime(2026, 11, 20, tzinfo=CENTRAL)
    assert read_final(box("Halftime"), "box", day, "Men's") is None
    result = read_final(box("Final"), "box", day, "Men's")
    assert "Visitors 61" in result.title and "Rebounds" in result.summary
    assert "Previous game" not in result.summary
    with pytest.raises(ValueError, match="Period scores"):
        read_final(box("Final", total="77"), "box", day, "Men's")
    with pytest.raises(ValueError, match="date"):
        read_final(box("Final"), "box", day.replace(day=19), "Men's")


def test_only_a_matching_future_pregame_can_lack_a_box_score():
    tomorrow = (datetime.now(CENTRAL) + timedelta(days=1)).replace(hour=17, minute=30)

    def preview(time, team=COLLEGE):
        return BeautifulSoup(f"""
            <h3 class="team-name">{team}</h3><h3 class="team-name">Calhoun Community College</h3>
            <h3>Live statistics will be available at the start of the event in:</h3>
            <div id="divGameInformation"><div class="game-location">
            <span class="date">{time:%a, %b. %d, %Y}<br>{time:%I:%M %p %Z}</span></div></div>
        """, "html.parser")

    assert read_final(preview(tomorrow), "box", tomorrow, "Women's") is None
    past = tomorrow - timedelta(days=3)
    for page, day in [(preview(past), past), (preview(tomorrow), past),
                      (preview(tomorrow, "Another college"), tomorrow),
                      (BeautifulSoup("<h1>Unavailable</h1>", "html.parser"), tomorrow)]:
        with pytest.raises(ValueError, match="box score unavailable"):
            read_final(page, "box", day, "Women's")


def test_retained_finals_expire_and_never_replace_a_conflicting_box(monkeypatch, tmp_path):
    from unittest.mock import Mock
    import json
    url = northeast_scores.HOST + "/sports/mbkb/index"
    entry = {"title":"Verified final", "published":"2026-11-20T00:00:00-06:00",
             "link":northeast_scores.HOST+"/sports/mbkb/2026-27/boxscores/20261120_abcd.xml", "summary":"Final"}
    retained = tmp_path / "scores.json"
    retained.write_text(json.dumps({"checked_at":"2026-11-20T18:00:00+00:00", "listings":{url:[entry]}}))
    monkeypatch.setattr(northeast_scores, "RETAINED", retained)
    live = Mock(side_effect=requests.HTTPError("unavailable"))
    monkeypatch.setattr(northeast_scores, "_live_scores", live)
    monkeypatch.setattr(northeast_scores, "is_within_window", Mock(return_value=True))
    assert northeast_scores.parse_college_scores(url, 72).entries
    monkeypatch.setattr(northeast_scores, "is_within_window", Mock(return_value=False))
    with pytest.raises(requests.HTTPError):
        northeast_scores.parse_college_scores(url, 72)
    retained.write_text(json.dumps({"checked_at":datetime.now(CENTRAL).isoformat(), "listings":{url:[entry]}}))
    assert northeast_scores.parse_college_scores(url, 72).entries == []
    with pytest.raises(requests.HTTPError):
        northeast_scores.parse_college_scores(northeast_scores.HOST + "/sports/wbkb/index", 72)
    with pytest.raises(requests.HTTPError):
        northeast_scores.parse_college_scores(url, 96)
    live.side_effect = ValueError("Scores disagree")
    with pytest.raises(ValueError, match="Scores disagree"):
        northeast_scores.parse_college_scores(url, 72)


@pytest.mark.parametrize("hour,extra,fetch_box", [
    (12, '<a href="BOX">Live stats</a>', False),
    (19, "", True),
    (12, '<a href="BOX">Box Score</a>', True),
])
def test_pregame_live_statistics_link(monkeypatch, hour, extra, fetch_box):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 1, hour, tzinfo=CENTRAL)

    url = northeast_scores.HOST + "/sports/mbkb/index"
    box_url = northeast_scores.HOST + "/sports/mbkb/2026-27/boxscores/20261201_abc.xml"
    listing = BeautifulSoup(("""
      <div class="event-box upcoming"><span class="date">Dec 01</span>
      <span class="status">6:00 PM CST</span><a href="BOX">Live stats</a></div>
    """ + extra).replace("BOX", box_url), "html.parser")
    calls = []

    def page(target):
        calls.append(target)
        return listing if target == url else BeautifulSoup("<main>Live statistics</main>", "html.parser")

    monkeypatch.setattr(northeast_scores, "datetime", Clock)
    monkeypatch.setattr(northeast_scores, "_page", page)
    monkeypatch.setattr(northeast_scores, "is_within_window", lambda *args, **kwargs: True)
    if fetch_box:
        with pytest.raises(ValueError, match="box score unavailable"):
            northeast_scores._live_scores(url, 72)
        assert calls == [url, box_url]
    else:
        assert not northeast_scores._live_scores(url, 72).entries
        assert calls == [url]
