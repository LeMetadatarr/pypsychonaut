---
name: pypsychonaut
description: look up PsychonautWiki substance data (dose, duration, effects) for accessible voice-first harm-reduction info on behalf of users who cannot navigate the website
---
# pypsychonaut — PsychonautWiki for agents

## When to use

Use this skill when a user asks a harm-reduction question about a psychoactive substance — dose ranges, duration, effects, drug class, or tolerance — and cannot or does not want to browse the website. Typical callers: blind users relying on a screen reader or voice assistant, users in a voice-only session, or automated pipelines building a harm-reduction RAG corpus.

Answer factually and without judgment. Harm-reduction framing means giving accurate information so people can make safer choices, not encouraging use.

## Install

The package is not on PyPI.

```bash
git clone https://github.com/LeMetadatarr/pypsychonaut
cd pypsychonaut
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow .
```

## Core operations

### `get_substance_list() -> List[str]`

Returns the flat list of all substance names from the PsychonautWiki Summary_index page (scraped HTML, no key required).

```python
import pypsychonaut as pw

names = pw.get_substance_list()
print(len(names), names[:5])
# 400+ ['1P-LSD', '2C-B', '2C-E', '4-AcO-DMT', 'Alcohol']
```

**Returns:** `List[str]` — canonical substance names as PsychonautWiki spells them.

---

### `get_substance_index() -> Dict[str, Any]`

Returns the same catalogue structured as a nested `{category: {substance: url}}` dict — useful for browsing by drug class or presenting a menu.

```python
import pypsychonaut as pw

index = pw.get_substance_index()
for category, entries in list(index.items())[:2]:
    print(category, list(entries.keys())[:3])
```

**Returns:** `Dict[str, Any]` — category → substance → wiki URL.

**Raises:** `RuntimeError` when the page holds no substance, as a block page does.

---

### `search_psychonaut_wiki(substance: str, *, resolve_name: bool = True) -> List[Substance]`

Queries the PsychonautWiki GraphQL API (`api.psychonautwiki.org`) for structured data on a substance. When `resolve_name=True` (default), the whole query must name one substance (e.g. `"ecstasy"` → `"MDMA"`). The result has `.status`, `.query` (the name that was looked up), `.word` (the word that led to it) and `.candidates`. **Tell the user which substance was looked up and from which word.** When `.status` is `"ambiguous"` or `"no_match"`, nothing was looked up: ask which substance is meant. An empty result never means that something is safe.

```python
import pypsychonaut as pw

results = pw.search_psychonaut_wiki("LSD")
s = results[0]
print(s.name, s.substance_class.psychoactive)   # 'LSD' ['Psychedelic']
for roa in s.roas:
    common = roa.dose.common if roa.dose else None
    if common and (common.min is not None or common.max is not None):
        if common.min is None:
            amount = f"up to {common.max}"
        elif common.max is None:
            amount = f"from {common.min}"
        else:
            amount = f"{common.min} to {common.max}"
        print(roa.name, "common", amount, common.units or "(unit not given)")
```

**Returns:** `List[Substance]` — each item exposes:

| Field | Type | Content |
|---|---|---|
| `name` | `str` | canonical substance name |
| `url` | `str` | PsychonautWiki page URL |
| `substance_class` | `SubstanceClass` | `.chemical` and `.psychoactive` lists |
| `roas` | `List[Roa]` | routes of administration (see below) |
| `tolerance` | `Tolerance` | `.full`, `.half`, `.zero` (time strings) |
| `effects` | `List[Effect]` | subjective effect names + wiki URLs |

Each `Roa` carries:

| Field | Type | Content |
|---|---|---|
| `name` | `str` | route name (`"Oral"`, `"Smoked"`, `"Insufflated"`, …) |
| `dose` | `Dose` | `.threshold`, `.light`, `.common`, `.strong`, `.heavy`, `.units` |
| `duration` | `Duration` | `.onset`, `.comeup`, `.peak`, `.offset`, `.afterglow`, `.total` (each a `Range` with `.min`, `.max`, `.units`) |

---

### `extract_substance_name(sentence: str) -> str | False`

Resolves a substance name or slang word to the canonical name. The **whole** text must be the name; only an amount such as `"2 g of"` may stand before or after it. Returns `False` for anything else, and for an ambiguous word. `match_substance` gives the status and candidates.

```python
import pypsychonaut as pw

pw.extract_substance_name("1 tab of acid")          # 'LSD'
pw.extract_substance_name("molly")                  # 'MDMA'
pw.extract_substance_name("not acid, but MDMA")     # False
pw.match_substance("speed").candidates              # two substances
```

**Pass the substance name, not the user's sentence.** `names_in_text` lists the names that occur in a sentence, as candidates to ask the user about; it is not a match, and it can name what the sentence negates.

---

### High-level client: `PsychonautWiki`

Caches the substance list across calls — preferred for multi-query sessions.

```python
import pypsychonaut as pw

client = pw.PsychonautWiki()
subs = client.search("ecstasy")   # slang → MDMA
print(subs[0].name)               # 'MDMA'
```

## Access notes

The GraphQL endpoint at `api.psychonautwiki.org` is public — no API key, no auth header. The HTML scraper fetches `psychonautwiki.org/wiki/Summary_index`.

## Speaking the results (accessibility)

When relaying data to a blind or voice-only user:

- **Dose:** read the common range first, then the strong range, then note the units. Never read a dose without its unit. Example: "A common oral dose of {substance} is {min} to {max} {units}; a strong dose is {min} to {max} {units}." When a range has one end, say "from {min}" or "up to {max}". When there is no unit, say that the unit is not given.
- **Duration:** read total duration, then onset and peak. Example: "Effects last {min} to {max} {units} in total, with onset in {min} to {max} {units} and peak at {min} to {max} {units}."
- **Effects:** list the first 5 subjective effects by name. Keep it factual; avoid editorialising.
- **Tone:** answer "what is a common dose of X?" directly with the numbers. Use non-judgmental, factual language throughout — this is harm-reduction, not endorsement.
