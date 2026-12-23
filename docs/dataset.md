# Datasets
<!-- agent-hint
covers: corpus and exporters
source: pypsychonaut/dataset.py, pypsychonaut/effects.py, pypsychonaut/experiences.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: api.md
-->

All calls on this page send requests to PsychonautWiki. A full run makes many requests: try a small one first.

## Markdown corpus

```py
from pypsychonaut import dataset

print(dataset.build_corpus("corpus", limit=5, delay=1.0))
```

`build_corpus(out_dir, *, names=None, limit=None, delay=1.0, overwrite=False, transport=None)` writes one file for each substance. The header of a file has `name`, `url`, `chemical_class`, `psychoactive_class`, `routes` and `effects`. The text has dose and duration tables for each route, tolerance, effects and the source address. The files hold no interactions, toxicity or addiction data.

It returns `written`, `skipped`, `missing`, `failed` and `total`. `missing` counts the names that the API does not know. `failed` lists the names whose request failed. A later run asks for them again. A run skips a file that exists, and a file appears only when it is complete. So a corpus of an older version keeps its text, such as "3.0 mg" for a range with one end, until you build it with `overwrite=True`. `dump_substance(name, out_dir)` writes one file.

## Effects and experience reports

```bash
python -m pypsychonaut.effects --out effects.jsonl --delay 1.5
python -m pypsychonaut.experiences --out experiences.jsonl --strategy graphql --limit 20
```

The effects command reads the effect pages of the wiki. The experience command has two sources: the Erowid reports of the GraphQL API (`graphql`), and the report pages of the wiki (`html`). The default is `both`. `--substances FILE` gives one name on each line, and then the substance list is not read. Without `--out`, the files go to `~/.cache/metadatarr/scrapers/`.

A run adds rows to the file and does not repeat them. When a report without an Erowid id changes on the site, a later run adds a row and keeps the old one.

When a request fails, the run goes on and raises `CrawlIncomplete` at the end, with the names in `failed`. An index that lists nothing raises `RuntimeError`, as on a block page.

---
[← Prev](advanced.md) · [Home](index.md)
