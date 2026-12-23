"""The dose code of README.md and SKILL.md, on made-up replies."""
import re
from pathlib import Path

import pytest

import pypsychonaut as pw
from pypsychonaut.types import Substance

ROOT = Path(__file__).parent.parent
DOSES = [
    ({"units": "mg", "common": {"min": 2.0, "max": 3.0}}, "2.0 to 3.0 mg"),
    ({"units": "mg", "common": {"min": 2.0}}, "from 2.0 mg"),
    ({"units": "mg", "common": {"max": 3.0}}, "up to 3.0 mg"),
    ({"common": {"min": 2.0, "max": 3.0}}, "2.0 to 3.0 (unit not given)"),
]


@pytest.mark.parametrize("doc", ["README.md", "SKILL.md"])
@pytest.mark.parametrize("dose, said", DOSES)
def test_the_dose_code_of_the_docs(doc, dose, said, monkeypatch, capsys):
    blocks = re.findall(r"```py(?:thon)?\n(.*?)```", (ROOT / doc).read_text(encoding="utf-8"), re.S)
    code, = [b for b in blocks if "roa.dose" in b or "route.dose" in b]
    found = pw.wiki.SearchResults([Substance.from_graphql({"name": "LSD", "class": {"psychoactive": ["Psychedelic"]}, "roas": [{"name": "oral", "dose": dose}]})], status="match", query="LSD", word="lsd")
    monkeypatch.setattr(pw, "search_psychonaut_wiki", lambda *a, **k: found)
    exec(code, {})
    out = capsys.readouterr().out
    assert said in out and "None" not in out
