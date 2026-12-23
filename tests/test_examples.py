"""Each example runs to its end against saved answers, with no network."""
import json
import runpy
import sys
import time
import types
from pathlib import Path

import pytest

from pypsychonaut import Transport

EXAMPLES = Path(__file__).parent.parent / "examples"
FIXTURES = Path(__file__).parent / "fixtures"

# What each example prints when it got the data it asks for. Each text needs the data.
EXPECTED = {
    "01_substance_list.py": ["119 substances in the Summary_index", "Psilocybin mushrooms", "Dissociatives"],
    "02_search_graphql.py": ["sublingual: common dose {'min': 75.0, 'max': 150.0"],
    "03_slang.py": ["-> 'LSD'", "search('ecstasy') -> ['mdma']"],
    "04_build_corpus.py": ["'written': 5, 'skipped': 0, 'missing': 0"],
    "05_transport.py": ["wayback: wayback"],
    "06_query_effects.py": ["(1):", "Euphoria: substances="],
    "07_query_reagents.py": ["Marquis (M)", "Black: #000000", "Marquis: positive=True, desc=Black"],
    "08_fetch_page_text.py": ["LSD is a lysergamide"],
    "09_wiki_pages.py": ["Total pages in sitemap: 2", "Substance pages: 1 of 119"],
}

MARQUIS = {"id": 1, "name": "marquis", "fullName": "Marquis", "shortName": "M"}
ANSWERS = {
    "substances(": json.loads((FIXTURES / "substance_lsd.json").read_text(encoding="utf-8"))["data"],
    "effectsBySubstance(": {"effectsBySubstance": [{"name": "Euphoria", "url": "", "substances": [{"name": "MDMA"}]}]},
    "reagents {": {"reagents": [MARQUIS]},
    "reagentColors {": {"reagentColors": [{"id": 1, "name": "Black", "hex": "#000000"}]},
    "reagentResults(": {"reagentResults": [{"query": "LSD", "matchedName": "LSD", "results": [
        {"reagent": MARQUIS, "isPositive": True, "description": "Black"}]}]},
}


def _graphql(self, query, variables=None):
    # The root field is the first line of the body: "query X(...) {\n  field(".
    root = query.split("\n")[1].strip()
    answer = next(a for field, a in ANSWERS.items() if root.startswith(field))
    if root.startswith("substances("):  # the substance that was asked for
        answer = {"substances": [{**answer["substances"][0], "name": variables["query"]}]}
    return answer


class _Session:
    """The MediaWiki API, for one page."""

    def get(self, url, **kwargs):
        assert "action=parse" in url
        return types.SimpleNamespace(status_code=200, raise_for_status=lambda: None, json=lambda: {
            "parse": {"text": {"*": "<p>LSD is a lysergamide</p>"}}})


def _run(name, capsys):
    runpy.run_path(str(EXAMPLES / name), run_name="__main__")
    return capsys.readouterr().out


@pytest.fixture
def offline(monkeypatch, tmp_path):
    index = (FIXTURES / "summary_index.html").read_text(encoding="utf-8")
    monkeypatch.setattr(Transport, "get_html", lambda self, path, **params: index)
    monkeypatch.setattr(Transport, "graphql", _graphql)
    monkeypatch.setattr(time, "sleep", lambda seconds: None)
    pages = [types.SimpleNamespace(loc=f"https://psychonautwiki.org/wiki/{p}") for p in ("LSD", "Meditation")]
    monkeypatch.setitem(sys.modules, "sitemapper", types.SimpleNamespace(
        discover=lambda url, timeout: types.SimpleNamespace(urls=pages)))
    monkeypatch.chdir(tmp_path)


def test_every_example_is_checked():
    assert sorted(p.name for p in EXAMPLES.glob("*.py")) == sorted(EXPECTED)


@pytest.mark.parametrize("name", EXPECTED)
def test_example_runs(offline, monkeypatch, capsys, name):
    if name != "05_transport.py":  # it asks the real session for its mode only
        monkeypatch.setattr(Transport, "session", _Session())
    out = _run(name, capsys)
    assert [text for text in EXPECTED[name] if text not in out] == []


@pytest.mark.parametrize("name", sorted(set(EXPECTED) - {"05_transport.py"}))  # 05 asks for no data
def test_the_check_of_each_example_notices_empty_data(offline, monkeypatch, capsys, name):
    empty = types.SimpleNamespace(get=lambda url, **kwargs: types.SimpleNamespace(
        status_code=200, raise_for_status=lambda: None,
        json=lambda: {"parse": {"text": {"*": ""}}}))
    monkeypatch.setattr(Transport, "session", empty)
    monkeypatch.setattr(Transport, "get_html", lambda self, path, **params: "<html></html>")
    monkeypatch.setattr(Transport, "graphql", lambda self, query, variables=None: {})
    monkeypatch.setitem(sys.modules, "sitemapper", types.SimpleNamespace(
        discover=lambda url, timeout: types.SimpleNamespace(urls=[])))
    try:
        out = _run(name, capsys)
    # example 02 takes the first substance; an empty Summary_index raises
    except (IndexError, RuntimeError):
        return
    assert [text for text in EXPECTED[name] if text in out] == []
