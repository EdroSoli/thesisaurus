import json
from datetime import date

import pytest

import collect

DAY = date(2026, 12, 23)


def posts(*items):
    return json.dumps([{"id": i, "date": d + "T10:00:00", "link": f"https://example.org/{i}", "title": {"rendered": t}, "content": {"rendered": c}, "_embedded": {"wp:term": [[{"name": x} for x in tags]]}} for i, d, t, c, tags in items])


def test_mechanics_leaves_out_taken_topics():
    page = posts((1, "2026-12-01", "Fall Recovery for <b>Robots</b> &amp; Drones", "<p>Supervisors: Prof. Ann Bell, Bob Stone Keywords: x Motivation Robots fall. Use Python and ROS 2. ann@polimi.it</p>", ["Robotics", "control"]), (2, "2026-12-01", "Taken topic", "text", ["in progress"]))
    a, = collect.polimi_mechanics(lambda url: page)
    assert a["title"] == "Fall Recovery for Robots & Drones" and a["people"] == ["Ann Bell", "Bob Stone"] and a["topics"][0] == "Robotics"
    assert {"Python", "ROS"} <= set(a["skills"]) and a["text"].startswith("Robots fall") and "@" not in json.dumps(a)


def test_electronics_page():
    block = "<div class='title_columnmain'>&nbsp;</div><strong>Safe <i>AI</i> chips</strong><br />Contact person <b>MARIA ROSSI</b><br />Email: <a href='mailto:m@polimi.it'>m@polimi.it</a><br />Study course: Electronics Engineering<br /><a id=\"12-show\"></a><div id='12'>Description:<br />Study neural networks on hardware. Hide Description</div>"
    a, = collect.polimi_electronics(lambda url: "<html>" + block)
    assert (a["id"], a["title"], a["people"], a["course"], a["text"]) == ("deib-12", "Safe AI chips", ["Maria Rossi"], "Electronics Engineering", "Study neural networks on hardware.")


def test_company_introduction_is_cut_and_only_italy_counts():
    job = lambda land, title: json.dumps({"jobPostingInfo": {"title": title, "jobReqId": title[-1], "externalUrl": "https://example.org/job", "location": "IT - Milano - Nerviano", "startDate": "2026-10-01", "endDate": "2027-05-31", "country": {"descriptor": land},
          "jobDescription": "<p>We are big in aerospace. È previsto un rimborso spese. Stiamo ricercando uno studente per la tesi di laurea sui seguenti argomenti: Error detection in software. Titolo di studio: Laurea</p>"}})
    def fetch(url, data=None):
        if data: return json.dumps({"jobPostings": [{"title": "Tesi/SW 1", "externalPath": "/a"}, {"title": "Tesi/SW 2", "externalPath": "/b"}, {"title": "Engineer", "externalPath": "/c"}]})
        return job("Italy", "Tesi/SW 1") if url.endswith("/a") else job("Poland", "Tesi/SW 2")
    a, = collect.leonardo(fetch, pause=0)
    assert a["title"] == "SW 1: Error detection in software" and a["place"] == "Milan" and a["paid"] and a["kind"] == "company" and a["end"] == "2027-05-31"


def test_bad_links_and_empty_titles_are_refused():
    assert collect.make("x", "Title", "javascript:alert(1)", "G") is None and collect.make("x", "  ", "https://example.org", "G") is None


def test_broken_source_keeps_its_old_proposals_and_old_ones_go_away():
    new = lambda key, **k: collect.make(key, "Title " + key, "https://example.org/" + key, "G", **k)
    def broken(): raise OSError("down")
    old = {"theses": [{**new("kept"), "source": "B"}], "sources": {"B": {"count": 1, "day": "2026-12-01"}}}
    found = collect.collect({"A": lambda: [new("fresh", day="2026-12-01"), new("ancient", day="2023-01-01"), new("closed", end="2026-12-22"), new("open", day="2023-01-01", end="2027-01-01")], "B": broken}, old, DAY, say=lambda _: None)
    assert {t["id"] for t in found["theses"]} == {"fresh", "open", "kept"} and found["sources"]["B"] == {"count": 1, "day": "2026-12-01"}


def test_data_file_cannot_break_the_page(tmp_path):
    collect.save({"theses": [{"title": "</script><script>alert(1)"}]}, tmp_path / "data.js")
    assert "</script>" not in (tmp_path / "data.js").read_text(encoding="utf-8") and collect.load(tmp_path / "data.js")["theses"][0]["title"].startswith("</script>")


def test_saved_data_is_complete():
    data = collect.load()
    assert len(data["theses"]) > 150 and len({t["id"] for t in data["theses"]}) == len(data["theses"])
    for t in data["theses"]:
        assert t["url"].startswith("http") and t["title"] and t["topics"] and len(t["text"]) <= collect.EXCERPT + 3 and "@" not in t["text"], t["id"]
    assert all(p["url"].startswith("http") and p["kind"] in ("Polimi", "Italy", "Company", "Abroad") for p in data["places"])
