# pypsychonaut
<!-- agent-hint
covers: what the package does, install, one example, links
source: pypsychonaut/__init__.py, pypsychonaut/wiki.py, pyproject.toml
generated: no
verify: python ../.github/scripts/check_examples.py
see: docs/index.md
-->

pypsychonaut reads [PsychonautWiki](https://psychonautwiki.org), a wiki on psychoactive substances. It gives the list of substances from the wiki, and doses, durations, effects and reagent tests from the GraphQL API of the wiki. It matches a name or a street word to a substance, and writes a corpus of Markdown files.

An empty result never means that something is safe. Use it for harm reduction and research.

## Install

Python 3.11 or later. The package is not on PyPI.

```bash
git clone https://github.com/LeMetadatarr/pypsychonaut
cd pypsychonaut
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow ".[stealth]"
```

The extra `stealth` adds `curl_cffi`. Cloudflare can check the wiki pages.

## Use

This code sends requests to PsychonautWiki.

```py
import pypsychonaut as pw

result = pw.search_psychonaut_wiki("ecstasy")
print(result.status, result.query)
for substance in result:
    for route in substance.roas:
        common = route.dose.common if route.dose else None
        if common and (common.min is not None or common.max is not None):
            if common.min is None:
                amount = f"up to {common.max}"
            elif common.max is None:
                amount = f"from {common.min}"
            else:
                amount = f"{common.min} to {common.max}"
            print(route.name, amount, common.units or "(unit not given)")
```

## Without the network

With your own list of substances, the match sends nothing.

```python
import pypsychonaut as pw

names = ["Cannabis", "Caffeine", "Amphetamine", "Methamphetamine"]

found = pw.match_substance("2 g of weed", substance_list=names)
print(found.status, found.name, found.word)

found = pw.match_substance("speed", substance_list=names)
print(found.status, found.candidates)
```

```text
match Cannabis weed
ambiguous ('Amphetamine', 'Methamphetamine')
```

## Documentation

| Page | Content |
| :--- | :--- |
| [Index](docs/index.md) | The reading order |
| [Quickstart](docs/quickstart.md) | List, search, match |
| [Reference](docs/api.md) | Functions and models |
| [Transport](docs/advanced.md) | Modes and settings |
| [Datasets](docs/dataset.md) | Corpus and exporters |

[`examples/`](examples/) has numbered scripts.

## Terms

You are responsible for the terms of PsychonautWiki.

## Licence

Apache-2.0.
