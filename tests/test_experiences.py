"""Keys of the GraphQL experience reports: no loss, no duplicates (no network)."""
import json

import pytest

from pypsychonaut import experiences


def _node(title="", body="", erowid_id=None, **meta):
    return {"title": title, "author": "", "body": body,
            "meta": {"erowidId": erowid_id, **meta}}


@pytest.fixture
def crawl(monkeypatch, tmp_path):
    """Return a function that crawls {substance: nodes} and gives the file's titles."""
    out = tmp_path / "e.jsonl"

    def run(site):
        monkeypatch.setattr(
            experiences, "_gql_experiences_for_substance",
            lambda substance, t, limit=200, offset=0: site[substance][offset:offset + limit])
        experiences.export_jsonl(str(out), strategy="graphql", substances=list(site), delay=0)
        return [json.loads(line)["title"] for line in out.read_text(encoding="utf-8").splitlines()]

    run.out = out
    return run


def test_reports_without_an_id_are_all_written_once(crawl):
    site = {"LSD": [_node("a", "ção"), _node("b"), _node("c", erowid_id=7)]}
    assert crawl(site) == ["a", "b", "c"]
    assert crawl(site) == ["a", "b", "c"]


def test_a_report_keeps_its_key_when_its_place_and_views_change(crawl):
    a, b = _node("a", "text", views=1), _node("b", "text")
    assert crawl({"LSD": [a, b]}) == ["a", "b"]
    new = _node("new", "text")
    assert crawl({"LSD": [new, b, _node("a", "text", views=9)]}) == ["a", "b", "new"]


def test_resume_after_a_stop_at_any_byte_of_a_row(crawl):
    site = {"LSD": [_node("a", "um"), _node("b", "ação \n fim"), _node("c", erowid_id=7)]}
    crawl(site)
    whole = crawl.out.read_bytes()
    lines = whole.splitlines(keepends=True)
    first, second = len(lines[0]), len(lines[0] + lines[1])
    assert second - first > 100
    for cut in range(first, second + 1):
        crawl.out.write_bytes(whole[:cut])
        crawl(site)
        assert crawl.out.read_bytes() == whole, cut


def test_no_row_is_added_when_only_the_views_change(crawl):
    for views in range(5):
        site = {"LSD": [_node("title", views=views), _node("", "text", views=views), _node(year=2001, views=views),
                        _node("id", erowid_id=7, views=views)]}
        assert crawl(site) == ["title", "", "", "id"]


def test_one_report_under_two_substances_is_written_once(crawl):
    assert crawl({"LSD": [_node("a", "text")], "MDMA": [_node("a", "text")]}) == ["a"]


def test_reports_without_text_under_two_substances_are_both_kept(crawl):
    site = {"LSD": [_node("a")], "MDMA": [_node("a")]}
    assert crawl(site) == ["a", "a"]
    assert crawl(site) == ["a", "a"]


def test_same_title_with_another_text_is_another_report(crawl):
    assert crawl({"LSD": [_node("a", "one"), _node("a", "two")]}) == ["a", "a"]


def test_resume_on_a_file_of_an_older_crawl(crawl):
    """The older crawl wrote only the first report without an id."""
    crawl.out.write_text(json.dumps({
        "source": "graphql_erowid", "title": "a", "author": "", "substance": "LSD",
        "substances": ["LSD"], "dose_info": [], "body": "text", "year": None,
        "gender": None, "age": None, "views": None, "erowid_id": None,
        "erowid_notes": [], "pull_quotes": [],
        "url": "https://erowid.org/experiences/exp.php?ID="}) + "\n", encoding="utf-8")
    assert crawl({"LSD": [_node("a", "text"), _node("b", "text")]}) == ["a", "b"]


def test_reports_with_no_content_are_kept_once_and_logged(crawl, capsys):
    site = {"LSD": [_node(year=2001), _node(year=2002), _node(year=2002)]}
    assert crawl(site) == ["", ""]
    assert capsys.readouterr().out.count("kept a report with no id") == 2
    for _ in range(3):
        assert crawl(site) == ["", ""]
