"""A failed request is never a finished crawl, a saved row or a missing entry."""
import json
from json import loads as json_loads

import pytest
import requests

from pypsychonaut import dataset, effects, experiences, wiki
from pypsychonaut._transport import CrawlIncomplete, Transport


class _Response:
    def __init__(self, status=200, text="", body=None):
        self.status_code, self.text, self._body = status, text, body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}", response=self)

    def json(self):
        if self._body is None:
            raise ValueError("not JSON")
        return self._body


class _Site(Transport):
    """A transport whose session answers from ``answer(url, data)``."""

    def __init__(self, answer):
        super().__init__(mode="requests")
        site = self

        class Session:
            def get(self, url, params=None, **kwargs):
                params = params or {}
                if "variables" in params:  # the GET form of a GraphQL request
                    params = json_loads(params["variables"])
                return answer(url, params)

            def post(self, url, json=None, **kwargs):
                return answer(url, json["variables"] if "variables" in json else {})

        site._session = Session()


def _rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


@pytest.fixture(autouse=True)
def no_delay(monkeypatch):
    monkeypatch.setattr(experiences, "_min_delay", 0)
    monkeypatch.setattr(effects, "_min_delay", 0)


def _erowid(broken):
    def answer(url, data):
        name = data.get("substance")
        if name in broken:
            return _Response(500)
        rows = [{"title": name, "body": "text", "meta": {}}] if data.get("offset", 0) == 0 else []
        return _Response(body={"data": {"erowid": rows}})
    return answer


def test_failed_substances_are_named_and_fetched_again(monkeypatch, tmp_path, capsys):
    out = tmp_path / "e.jsonl"
    broken = {"LSD"}
    monkeypatch.setattr(experiences, "Transport", lambda: _Site(_erowid(broken)))
    with pytest.raises(CrawlIncomplete) as caught:
        experiences.export_jsonl(str(out), strategy="graphql",
                                 substances=["LSD", "MDMA"], delay=0)
    assert caught.value.failed == ["LSD"]
    assert [r["title"] for r in _rows(out)] == ["MDMA"]
    assert "substance=LSD done" not in capsys.readouterr().out
    broken.clear()
    experiences.export_jsonl(str(out), strategy="graphql",
                             substances=["LSD", "MDMA"], delay=0)
    assert [r["title"] for r in _rows(out)] == ["MDMA", "LSD"]


def test_a_limit_still_reports_the_failures():
    with pytest.raises(CrawlIncomplete) as caught:
        list(experiences.iter_graphql_experiences(
            transport=_Site(_erowid({"LSD"})), substances=["LSD", "MDMA"], limit=1))
    assert caught.value.failed == ["LSD"]


EXPERIENCE_INDEX = ('<a href="/wiki/Experience:A">a</a>'
                    '<a href="/wiki/Experience:B">b</a>')
PAGE = '<div id="mw-content-text"><p>' + "words " * 20 + "</p></div>"


@pytest.mark.parametrize("bad", [_Response(500), _Response(200, "<p>checking</p>")])
def test_a_failed_experience_page_is_named_after_the_others(monkeypatch, tmp_path, bad):
    def answer(url, data):
        if url.endswith("Experience_index"):
            return _Response(text=EXPERIENCE_INDEX)
        return bad if url.endswith(":A") else _Response(text=PAGE)

    monkeypatch.setattr(experiences, "Transport", lambda: _Site(answer))
    out = tmp_path / "e.jsonl"
    with pytest.raises(CrawlIncomplete) as caught:
        experiences.export_jsonl(str(out), strategy="html", delay=0)
    assert caught.value.failed == ["/wiki/Experience:A"]
    assert [r["title"] for r in _rows(out)] == ["B"]


def test_a_failed_graphql_part_still_runs_the_html_part(monkeypatch, tmp_path):
    def answer(url, data):
        if url.endswith("Experience_index"):
            return _Response(text=EXPERIENCE_INDEX)
        if "/wiki/" in url:
            return _Response(text=PAGE)
        return _Response(500)

    monkeypatch.setattr(experiences, "Transport", lambda: _Site(answer))
    out = tmp_path / "e.jsonl"
    with pytest.raises(CrawlIncomplete) as caught:
        experiences.export_jsonl(str(out), substances=["LSD"], delay=0)
    assert caught.value.failed == ["LSD"]
    assert [r["title"] for r in _rows(out)] == ["A", "B"]


def _effects(api, pages=None):
    def answer(url, data):
        if url.endswith("Subjective_effect_index"):
            return _Response(text='<div id="mw-content-text"><a href="/wiki/Sedation">s</a>'
                                  '<a href="/wiki/D%C3%A9j%C3%A0">d</a></div>')
        if url.endswith("api.php"):
            return api(data["page"])
        return (pages or {}).get(url.rsplit("/", 1)[-1], _Response(text=PAGE))
    return _Site(answer)


def _wikitext(page):
    return _Response(body={"parse": {"wikitext": {"*": f"text of {page}"}}})


@pytest.mark.parametrize("bad", [
    _Response(500), _Response(200, "<p>checking</p>"),
    _Response(body={"error": {"code": "ratelimited"}}),
])
def test_an_effect_with_a_failed_request_is_not_saved(tmp_path, bad):
    out = tmp_path / "f.jsonl"
    with pytest.raises(CrawlIncomplete) as caught:
        effects.export_jsonl(str(out), delay=0, transport=_effects(
            lambda page: bad if page == "Sedation" else _wikitext(page)))
    assert caught.value.failed == ["Sedation"]
    assert [r["slug"] for r in _rows(out)] == ["D%C3%A9j%C3%A0"]
    effects.export_jsonl(str(out), delay=0, transport=_effects(_wikitext))
    assert [(r["name"], r["wikitext"]) for r in _rows(out)] == [
        ("Déjà", "text of Déjà"), ("Sedation", "text of Sedation")]


def test_a_missing_effect_page_is_not_a_failure(tmp_path):
    out = tmp_path / "f.jsonl"
    effects.export_jsonl(str(out), delay=0, transport=_effects(
        _wikitext, {"Sedation": _Response(404)}))
    assert [r["name"] for r in _rows(out)] == ["Déjà"]


def test_corpus_counts_a_failed_request_apart(tmp_path):
    def answer(url, data):
        if data.get("query") == "Broken":
            return _Response(500)
        return _Response(body={"data": {"substances": []}})

    summary = dataset.build_corpus(str(tmp_path), names=["Broken", "Unknown"],
                                   delay=0, transport=_Site(answer))
    assert summary == {"written": 0, "skipped": 0, "missing": 1,
                       "failed": ["Broken"], "total": 2}


def test_an_unreadable_index_raises(tmp_path):
    site = _Site(lambda url, data: _Response(text="<p>checking</p>"))
    with pytest.raises(RuntimeError, match="no substance"):
        dataset.build_corpus(str(tmp_path), transport=site, delay=0)


def test_an_answer_without_data_raises():
    with pytest.raises(RuntimeError):
        wiki.query_effects("LSD", transport=_Site(lambda url, data: _Response(body={})))


@pytest.mark.parametrize("bad", [
    _Response(500), _Response(200, "<p>checking</p>"),
    _Response(body={"error": {"code": "ratelimited"}}),
])
def test_page_text_of_a_failed_request_raises(bad):
    with pytest.raises((RuntimeError, ValueError, requests.HTTPError)):
        wiki.fetch_page_text("LSD", transport=_Site(lambda url, data: bad))


@pytest.mark.parametrize("gone", [
    _Response(404), _Response(body={"error": {"code": "missingtitle"}}),
])
def test_page_text_of_a_missing_page_is_empty(gone):
    assert wiki.fetch_page_text("No", transport=_Site(lambda url, data: gone)) == ""


BLOCK = _Response(200, '<html><a href="/wiki/Help">help</a><p>Checking your browser</p></html>')


@pytest.mark.parametrize("export", [
    lambda out: experiences.export_jsonl(out, strategy="html", delay=0),
    lambda out: effects.export_jsonl(out, delay=0, transport=_Site(lambda url, data: BLOCK)),
], ids=["experiences", "effects"])
def test_a_blocked_index_raises(monkeypatch, tmp_path, export):
    monkeypatch.setattr(experiences, "Transport", lambda: _Site(lambda url, data: BLOCK))
    with pytest.raises(RuntimeError, match="was not read"):
        export(str(tmp_path / "x.jsonl"))


@pytest.mark.parametrize("function", [wiki.get_substance_list, wiki.get_substance_index])
def test_a_block_page_is_not_an_empty_index(function):
    with pytest.raises(RuntimeError, match="was not read"):
        function(transport=_Site(lambda url, data: BLOCK))


@pytest.mark.parametrize("data", [{}, {"erowid": None}, {"erowid": {}}])
def test_an_answer_of_another_shape_is_a_failure(tmp_path, data):
    with pytest.raises(CrawlIncomplete):
        list(experiences.iter_graphql_experiences(
            transport=_Site(lambda url, variables: _Response(body={"data": data})),
            substances=["LSD"]))


@pytest.mark.parametrize("data", [{}, {"substances": None}])
def test_a_substance_answer_of_another_shape_is_not_missing(tmp_path, data):
    site = _Site(lambda url, variables: _Response(body={"data": data}))
    summary = dataset.build_corpus(str(tmp_path), names=["LSD"], delay=0, transport=site)
    assert (summary["missing"], summary["failed"]) == (0, ["LSD"])


@pytest.mark.parametrize("function", [
    wiki.query_effects, wiki.query_erowid_experiences, wiki.query_reagent_results])
def test_a_query_raises_for_a_null_list(function):
    site = _Site(lambda url, variables: _Response(body={"data": {
        "effectsBySubstance": None, "erowid": None, "reagentResults": None}}))
    with pytest.raises(RuntimeError, match="no list"):
        function("LSD", transport=site)


def test_a_stop_while_a_corpus_file_is_written_leaves_no_file(monkeypatch, tmp_path):
    name = {"name": "LSD"}
    site = _Site(lambda url, variables: _Response(body={"data": {"substances": [name]}}))

    def stop(fd):
        raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr("os.fsync", stop)
        with pytest.raises(KeyboardInterrupt):
            dataset.build_corpus(str(tmp_path), names=["LSD"], delay=0, transport=site)
    assert not (tmp_path / "lsd.md").exists()
    summary = dataset.build_corpus(str(tmp_path), names=["LSD"], delay=0, transport=site)
    assert summary["written"] == 1
    assert (tmp_path / "lsd.md").read_text().startswith("---\n")


def test_an_unreadable_index_does_not_make_a_substance_missing(tmp_path):
    # "PCP" is not "Phencyclidine", so only the index can say that it is
    class Site:
        def graphql(self, query, variables):
            return {"substances": [{"name": "PCP"}]}

        def get_html(self, path):
            return BLOCK.text

    with pytest.raises(RuntimeError, match="was not read"):
        dataset.dump_substance("Phencyclidine", str(tmp_path), transport=Site())
    summary = dataset.build_corpus(str(tmp_path), names=["Phencyclidine"], delay=0, transport=Site())
    assert (summary["missing"], summary["failed"]) == (0, ["Phencyclidine"])
    assert list(tmp_path.iterdir()) == []
