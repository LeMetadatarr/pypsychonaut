# pypsychonaut

<!-- agent-hint
covers: layout, rules, tests
source: pypsychonaut/__init__.py, pyproject.toml
generated: no
verify: python ../.github/scripts/check_examples.py
see: docs/index.md
-->

A client of PsychonautWiki: substance list, GraphQL data, name matching, corpus and exporters.

## Layout

| Path | Role |
| :--- | :--- |
| `pypsychonaut/wiki.py` | calls, name matching, client |
| `pypsychonaut/_transport.py` | session, GraphQL |
| `pypsychonaut/parse.py` | the index page parser |
| `pypsychonaut/slang.py` | street words |
| `pypsychonaut/types.py` | models |
| `pypsychonaut/dataset.py`, `effects.py`, `experiences.py` | corpus and exporters |

## Rules

- A query gives a substance only when the whole query names it. Never guess from part of a text.
- An answer for another substance is dropped.
- A failed or odd reply is an error, not an empty result.

## Test

```bash
uv pip install --prerelease=allow -e ".[test]"
pytest
```

`pytest -m live` sends requests to the API.
