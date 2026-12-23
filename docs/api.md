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
| `fetch_page_text(title)` | text of a wiki page without superscripts, so a power such as 10⁻⁶ reads as 10. `""` when the page does not exist |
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

A `Roa` has `name`, `dose`, `duration` and `bioavailability`, a `Range` in percent. The source gives no unit for bioavailability: percent is taken. A `Dose` has `units`, `threshold`, `light`, `common`, `strong` and `heavy`. `threshold` and `heavy` are one number. `light`, `common` and `strong` are a `Range` with `min` and `max`. The unit of all of them is `Dose.units`. Never show a dose without `Dose.units`. A `Duration` has `onset`, `comeup`, `peak`, `offset`, `total`, `afterglow` and `duration`, each a `Range` with its own `units`.

| Model | Fields |
| :--- | :--- |
| `Effect` | `name`, `url`, `substances` |
| `SubstanceInteraction` | `name`, `url`, `addiction_potential`, `toxicity`, `summary` |
| `SubstanceImage` | `thumb`, `image` |
| `Reagent` | `id`, `name`, `full_name`, `short_name`, `white_first_color` |
| `ReagentColor` | `id`, `name`, `hex`, `simple`, `simple_color_id` |
| `SubstanceReagents` | `substance_name`, `raw_name`, `results` |
| `ReagentTestResult` | `reagent`, `start_colors`, `end_colors`, `is_positive`, `description` |
| `ErowidExperience` | `title`, `author`, `substance`, `body`, `meta`, `substance_info`, `erowid_notes`, `pull_quotes` |
| `ErowidMeta` | `erowid_id`, `gender`, `published`, `year`, `age`, `views` |
| `ErowidSubstanceInfo` | `amount`, `method`, `substance`, `form` |
| `RoaTypes` | `oral`, `sublingual`, `buccal`, `insufflated`, `rectal`, `transdermal`, `subcutaneous`, `intramuscular`, `intravenous`, `smoked` |

`pypsychonaut.SUBSTANCE_QUERY` is the query for a substance. `Transport().graphql(query, variables)` sends a query of your own.

---
[← Prev](quickstart.md) · [Home](index.md) · [Next →](advanced.md)
