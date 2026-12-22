"""Resume of the effects crawl (no network)."""
from pypsychonaut import effects


def test_resume_after_a_stop_at_any_byte_of_a_row(monkeypatch, tmp_path):
    monkeypatch.setattr(effects, "_discover_effect_slugs", lambda t: ["a", "b", "c"])
    monkeypatch.setattr(effects, "_parse_effect_page",
                        lambda slug, t: {"slug": slug, "name": slug, "description": "ação \n fim"})
    out = tmp_path / "effects.jsonl"
    effects.export_jsonl(str(out), delay=0)
    whole = out.read_bytes()
    lines = whole.splitlines(keepends=True)
    first, second = len(lines[0]), len(lines[0] + lines[1])
    assert second - first > 50
    for cut in range(first, second + 1):
        out.write_bytes(whole[:cut])
        effects.export_jsonl(str(out), delay=0)
        assert out.read_bytes() == whole, cut
