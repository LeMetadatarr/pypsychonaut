"""Markdown corpus rendering + resumable dump (offline via fixture)."""
import dataclasses
import json
import os

from pypsychonaut import dataset
from pypsychonaut.types import Dose, Range, Substance

FIX = os.path.join(os.path.dirname(__file__), "fixtures")


def _substance():
    with open(os.path.join(FIX, "substance_lsd.json"), encoding="utf-8") as fh:
        node = json.load(fh)["data"]["substances"][0]
    return Substance.from_graphql(node)


def test_slug():
    assert dataset._slug("LSD") == "lsd"
    assert dataset._slug("2C-B") == "2c-b"
    assert dataset._slug("Psilocybin mushrooms") == "psilocybin_mushrooms"


def test_substance_to_markdown_frontmatter_and_body():
    md = dataset.substance_to_markdown(_substance())
    assert md.startswith("---\n")
    assert "name: LSD" in md
    assert "psychoactive_class: [Psychedelic]" in md
    assert "routes: [sublingual]" in md
    # body has the ROA dose table and effects + source link
    assert "## Routes of administration" in md
    assert "### sublingual" in md
    assert "| Common |" in md
    assert "## Effects" in md
    assert "Source: <https://psychonautwiki.org/wiki/LSD>" in md


def test_dump_substance_resumable(tmp_path, monkeypatch):
    sub = _substance()

    calls = {"n": 0}

    def fake_search(name, *, resolve_name=True, transport=None):
        calls["n"] += 1
        return [sub]

    monkeypatch.setattr(dataset, "search_psychonaut_wiki", fake_search)

    path = dataset.dump_substance("LSD", str(tmp_path))
    assert path and os.path.exists(path)
    assert calls["n"] == 1

    # second call skips (resumable) — no extra fetch
    again = dataset.dump_substance("LSD", str(tmp_path))
    assert again == path
    assert calls["n"] == 1


def test_build_corpus_sample(tmp_path, monkeypatch):
    sub = _substance()
    monkeypatch.setattr(dataset, "search_psychonaut_wiki",
                        lambda name, **k: [dataclasses.replace(sub, name=name)])
    summary = dataset.build_corpus(str(tmp_path),
                                   names=["LSD", "MDMA", "Ketamine"],
                                   delay=0)
    assert summary == {"written": 3, "skipped": 0, "missing": 0, "failed": [], "total": 3}
    assert len(list(tmp_path.glob("*.md"))) == 3
    # re-run is fully skipped
    summary2 = dataset.build_corpus(str(tmp_path),
                                    names=["LSD", "MDMA", "Ketamine"], delay=0)
    assert summary2["skipped"] == 3 and summary2["written"] == 0


def test_a_dose_row_has_its_unit_once():
    md = dataset.substance_to_markdown(_substance())
    for row in ("| Threshold | 15.0 µg |", "| Light | 15.0-75.0 µg |", "| Common | 75.0-150.0 µg |",
                "| Strong | 150.0-300.0 µg |", "| Heavy | 300.0 µg |"):
        assert row in md


def test_a_range_with_one_end_says_which():
    sub = _substance()
    dose = sub.roas[0].dose
    dose.light.min = None
    dose.common.max = None
    sub.roas[0].duration.total.min = None
    md = dataset.substance_to_markdown(sub)
    assert "| Light | up to 75.0 µg |" in md
    assert "| Common | from 75.0 µg |" in md
    assert "| Total | up to 12.0 hours |" in md


def test_a_dose_built_by_hand_gets_the_unit_of_the_dose():
    sub = _substance()
    sub.roas[0].dose.common = Range(min=75.0)
    assert "| Common | from 75.0 µg |" in dataset.substance_to_markdown(sub)


def test_a_dose_without_a_unit_says_so():
    sub = _substance()
    sub.roas[0].dose = Dose.from_graphql({"threshold": 1.0, "heavy": 5.0, "common": {"min": 2.0, "max": 3.0}})
    md = dataset.substance_to_markdown(sub)
    for row in ("| Threshold | 1.0 (unit not given) |", "| Common | 2.0-3.0 (unit not given) |",
                "| Heavy | 5.0 (unit not given) |"):
        assert row in md


def test_bioavailability_is_a_percentage():
    sub = _substance()
    assert "**Bioavailability:** 71.0-71.0%" in dataset.substance_to_markdown(sub)
    sub.roas[0].bioavailability.max = None
    assert "**Bioavailability:** from 71.0%" in dataset.substance_to_markdown(sub)
