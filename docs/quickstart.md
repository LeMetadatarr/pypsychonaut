# Quickstart
<!-- agent-hint
covers: list, search, match
source: pypsychonaut/wiki.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: api.md
-->

All calls on this page send requests to PsychonautWiki.

```py
import pypsychonaut as pw

names = pw.get_substance_list()      # from the Summary_index page
index = pw.get_substance_index()     # nested by category, with addresses

result = pw.search_psychonaut_wiki("LSD")
pw.extract_substance_name("1 tab of acid")

client = pw.PsychonautWiki()         # keeps the substance list
client.search("molly")
```

## How a query is matched

The whole query must be a name or a street word. One amount at the start or the end is set aside, such as `"2 g of"`. Case, accents, spaces and hyphens do not count. A text with another word gives `no_match`.

The `status` of a result is one of these.

| Status | Meaning |
| :--- | :--- |
| `match` | one substance. A search can still be empty, when the API has no data for it |
| `ambiguous` | several substances, in `candidates`. A street word of one letter is always ambiguous |
| `no_match` | nothing. The API is not asked, or its answer was for another substance |
| `unresolved` | `resolve_name=False`: the text went to the API as it is. The answer can be for another substance: check `name` |

An amount in litres or kilograms is set aside only before the name of a substance, not before a street word. `"2C-T 7 pills"` is ambiguous, because the number can belong to the name. An answer under the title of the page that the index links the name to is the same substance, such as `PCP` for `Phencyclidine`. `query` and `word` say what was looked up.

`names_in_text(sentence)` lists the names that occur in a longer text. It is for review: a name in a text can be negated or mean another thing. No search uses it.

---
[← Prev](index.md) · [Home](index.md) · [Next →](api.md)
