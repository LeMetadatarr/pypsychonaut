# Reference
<!-- agent-hint
covers: functions and models
source: pypsychonaut/wiki.py, pypsychonaut/types.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: quickstart.md
-->

## Functions

All take `transport=` by name, except `list_wiki_pages`.

| Call | Result |
| :--- | :--- |
| `get_substance_list()` | list of names |
| `get_substance_index()` | nested `dict` |
| `match_substance(sentence, *, substance_list=None)` | `SubstanceMatch` |
| `extract_substance_name(sentence, *, substance_list=None)` | a name, or `False` |
| `names_in_text(sentence, *, substance_list=None)` | tuple of names |
| `search_psychonaut_wiki(substance, *, resolve_name=True, substance_list=None)` | `SearchResults`, a list of `Substance` |
| `query_effects(substance)` | list of `Effect` |
| `query_erowid_experiences(substance, *, limit=100)` | list of `ErowidExperience` |
| `query_reagents()` | list of `Reagent` |
| `query_reagent_colors()` | list of `ReagentColor` |
| `query_reagent_results(substance)` | list of `dict` |
| `fetch_page_text(title)` | text of a wiki page, or `""` when the page does not exist |
| `list_wiki_pages(timeout=30.0)` | titles from the sitemap |

`list_wiki_pages` needs [sitemapper](https://github.com/LeMetadatarr/sitemapper) from a clone. The package of that name on PyPI is a different project.

`get_substance_list` and `get_substance_index` raise `RuntimeError` when the page has no substance, as a block page does.

`PsychonautWiki(transport=None, *, flaresolverr_url, flaresolverr_timeout_ms, wayback, wayback_fallback)` has these as methods, with one [transport](advanced.md) and a kept substance list. There `search` is `search_psychonaut_wiki`, and `query_erowid` is `query_erowid_experiences`.

## `Substance`

| Field | Content |
| :--- | :--- |
| `name`, `url`, `featured`, `summary` | the page |
| `common_names`, `systematic_name` | other names |
| `substance_class` | `chemical` and `psychoactive` lists |
| `tolerance` | `full`, `half`, `zero` |
| `roas`, `roa_typed` | routes as a list, and by route name |
| `effects` | list of `Effect` |
| `addiction_potential`, `toxicity`, `cross_tolerances` | risk data |
| `uncertain_interactions`, `unsafe_interactions`, `dangerous_interactions` | lists of `SubstanceInteraction` |
| `reagents`, `images` | reagent tests, pictures |

`page_url` is `url`, or the wiki address from the name. `Substance.from_graphql(node)` builds one from an API node. Each model has `to_dict()`.

A `Roa` has `name`, `dose`, `duration` and `bioavailability`. A `Dose` has `units`, `threshold`, `light`, `common`, `strong` and `heavy`. A `Range` has `min`, `max` and `units`.

`pypsychonaut.SUBSTANCE_QUERY` is the query for a substance. `Transport().graphql(query, variables)` sends a query of your own.

---
[← Prev](quickstart.md) · [Home](index.md) · [Next →](advanced.md)
