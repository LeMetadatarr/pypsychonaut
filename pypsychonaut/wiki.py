from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import unquote

from pypsychonaut._transport import Transport, default_transport, is_missing, listed
from pypsychonaut.parse import parse_page_links, parse_substance_index, parse_substance_list
from pypsychonaut.slang import AMBIGUOUS_SLANG, DRUG_SLANG
from pypsychonaut.types import Effect, ErowidExperience, Reagent, ReagentColor, Substance, SubstanceReagents

SUMMARY_INDEX = "/wiki/Summary_index"

SUBSTANCE_QUERY = """
query Substances($query: String!) {
  substances(query: $query) {
    name
    url
    featured
    class { chemical psychoactive }
    tolerance { full half zero }
    roa {
      oral     { name dose { units threshold heavy light { min max } common { min max } strong { min max } }
                 duration { afterglow { min max units } comeup { min max units } duration { min max units }
                            offset { min max units } onset { min max units } peak { min max units }
                            total { min max units } }
                 bioavailability { min max } }
      sublingual   { name dose { units threshold heavy light { min max } common { min max } strong { min max } }
                 duration { afterglow { min max units } comeup { min max units } duration { min max units }
                            offset { min max units } onset { min max units } peak { min max units }
                            total { min max units } }
                 bioavailability { min max } }
      buccal       { name dose { units threshold heavy light { min max } common { min max } strong { min max } }
                 duration { afterglow { min max units } comeup { min max units } duration { min max units }
                            offset { min max units } onset { min max units } peak { min max units }
                            total { min max units } }
                 bioavailability { min max } }
      insufflated  { name dose { units threshold heavy light { min max } common { min max } strong { min max } }
                 duration { afterglow { min max units } comeup { min max units } duration { min max units }
                            offset { min max units } onset { min max units } peak { min max units }
                            total { min max units } }
                 bioavailability { min max } }
      rectal       { name dose { units threshold heavy light { min max } common { min max } strong { min max } }
                 duration { afterglow { min max units } comeup { min max units } duration { min max units }
                            offset { min max units } onset { min max units } peak { min max units }
                            total { min max units } }
                 bioavailability { min max } }
      transdermal  { name dose { units threshold heavy light { min max } common { min max } strong { min max } }
                 duration { afterglow { min max units } comeup { min max units } duration { min max units }
                            offset { min max units } onset { min max units } peak { min max units }
                            total { min max units } }
                 bioavailability { min max } }
      subcutaneous { name dose { units threshold heavy light { min max } common { min max } strong { min max } }
                 duration { afterglow { min max units } comeup { min max units } duration { min max units }
                            offset { min max units } onset { min max units } peak { min max units }
                            total { min max units } }
                 bioavailability { min max } }
      intramuscular{ name dose { units threshold heavy light { min max } common { min max } strong { min max } }
                 duration { afterglow { min max units } comeup { min max units } duration { min max units }
                            offset { min max units } onset { min max units } peak { min max units }
                            total { min max units } }
                 bioavailability { min max } }
      intravenous  { name dose { units threshold heavy light { min max } common { min max } strong { min max } }
                 duration { afterglow { min max units } comeup { min max units } duration { min max units }
                            offset { min max units } onset { min max units } peak { min max units }
                            total { min max units } }
                 bioavailability { min max } }
      smoked       { name dose { units threshold heavy light { min max } common { min max } strong { min max } }
                 duration { afterglow { min max units } comeup { min max units } duration { min max units }
                            offset { min max units } onset { min max units } peak { min max units }
                            total { min max units } }
                 bioavailability { min max } }
    }
    roas {
      name
      dose { units threshold heavy light { min max } common { min max } strong { min max } }
      duration { afterglow { min max units } comeup { min max units } duration { min max units }
                 offset { min max units } onset { min max units } peak { min max units }
                 total { min max units } }
      bioavailability { min max }
    }
    effects { name url }
    addictionPotential
    toxicity
    crossTolerances
    commonNames
    systematicName
    summary
    images { thumb image }
    uncertainInteractions { name url addictionPotential toxicity summary }
    unsafeInteractions { name url addictionPotential toxicity summary }
    dangerousInteractions { name url addictionPotential toxicity summary }
    reagents { substanceName rawName results { reagent { id name fullName shortName whiteFirstColor }
                startColors { id name hex simple } endColors { id name hex simple }
                isPositive description } }
  }
}
""".strip()

EROWID_QUERY = """
query Erowid($substance: String!, $limit: Int, $offset: Int) {
  erowid(substance: $substance, limit: $limit, offset: $offset) {
    title author substance body
    meta { erowidId gender published year age views }
    erowidNotes
    pullQuotes
    substanceInfo { amount method substance form }
  }
}
""".strip()

EFFECTS_QUERY = """
query EffectsBySubstance($substance: String!) {
  effectsBySubstance(substance: $substance) {
    name
    url
    substances { name }
  }
}
""".strip()

REAGENTS_QUERY = """
query Reagents {
  reagents { id name fullName shortName whiteFirstColor }
}
""".strip()

REAGENT_COLORS_QUERY = """
query ReagentColors {
  reagentColors { id name hex simple simpleColorId }
}
""".strip()

REAGENT_RESULTS_QUERY = """
query ReagentResults($substance: String!) {
  reagentResults(substance: $substance) {
    query
    matchedName
    pwSubstance { name url }
    results {
      reagent { id name fullName shortName whiteFirstColor }
      startColors { id name hex simple simpleColorId }
      endColors { id name hex simple simpleColorId }
      isPositive
      description
    }
  }
}
""".strip()


def _t(transport: Optional[Transport]) -> Transport:
    return transport or default_transport()


def get_substance_list(*, transport: Optional[Transport] = None) -> List[str]:
    names = parse_substance_list(_t(transport).get_html(SUMMARY_INDEX))
    if not names:
        raise RuntimeError("Summary_index has no substance: the page was not read")
    return names


def get_substance_index(*, transport: Optional[Transport] = None) -> Dict[str, Any]:
    return parse_substance_index(_summary_page(_t(transport)))


def _summary_page(transport: Transport) -> str:
    html = transport.get_html(SUMMARY_INDEX)
    if not parse_substance_list(html):
        raise RuntimeError("Summary_index has no substance: the page was not read")
    return html


# The only words that are taken from the start or the end of a query: an amount.
_AMOUNT = (
    r"(?P<number>\d+(?:[.,/]\d+)?|half an?|half|an?|one|two|three)\s*"
    r"(?P<unit>mg|g|ug|µg|μg|mcg|kg|ml|l|milligrams?|micrograms?|grams?|tabs?|pills?"
    r"|lines?|hits?|capsules?|caps?|doses?|drops?|puffs?|points?|blotters?|bumps?)"
)
_LEADING_AMOUNT = re.compile(rf"^{_AMOUNT}(?:\s+of)?\s+")
_TRAILING_AMOUNT = re.compile(rf"[\s,]+{_AMOUNT}$")
# no dose is this large, so with a slang word they mean something else
_BULK_UNITS = frozenset({"kg", "l"})
_GREEK = {"α": "alpha", "β": "beta"}


@dataclass(frozen=True)
class SubstanceMatch:
    """What a text names.

    ``status`` is ``"match"``, ``"ambiguous"`` or ``"no_match"``. Only a match
    has a ``name``, and ``word`` is the part of the text that led to it.
    ``candidates`` holds the substances of an ambiguous text.
    """

    status: str
    name: Optional[str] = None
    word: Optional[str] = None
    candidates: Tuple[str, ...] = ()


class SearchResults(List[Substance]):
    """The substances of a search, with what was looked up.

    ``status`` is that of :class:`SubstanceMatch`, or ``"unresolved"`` when the
    text went to the API as it is. ``query`` is what was looked up, or ``None``
    when nothing was. ``word`` led to ``query``. An empty result says nothing
    about a risk.
    """

    def __init__(self, substances=(), *, status: str, query: Optional[str] = None,
                 word: Optional[str] = None, candidates: Tuple[str, ...] = ()) -> None:
        super().__init__(substances)
        self.status = status
        self.query = query
        self.word = word
        self.candidates = candidates


def _plain(text: str) -> str:
    """Lower case without accents, with one kind of dash and apostrophe."""
    text = "".join(_GREEK.get(c, c) for c in text.lower())
    text = "".join(c for c in unicodedata.normalize("NFKD", text)
                   if not unicodedata.combining(c))
    text = re.sub(r"[\u2010-\u2015\u2212]", "-", text).replace("\u2019", "'")
    return re.sub(r"\s+", " ", text).strip(" .,;:!?\"")


def _key(text: str) -> str:
    """A space and a hyphen are the same."""
    return re.sub(r"[\s_-]*[\s_-]", "-", _plain(text))


def _names(substance_list: List[str]) -> Dict[str, Tuple[str, ...]]:
    """What each name stands for, by key. A substance name beats slang."""
    listed: Dict[str, Tuple[str, ...]] = {}
    for name in substance_list:
        listed[_key(name)] = tuple(dict.fromkeys(listed.get(_key(name), ()) + (name,)))

    def shown(canonical: str) -> str:
        return listed.get(_key(canonical), (canonical,))[0]

    names = {_key(word): (shown(value),) for word, value in DRUG_SLANG.items()}
    names.update({_key(word): tuple(map(shown, values))
                  for word, values in AMBIGUOUS_SLANG.items()})
    names.update(listed)
    return names


def _look_up(text: str, names: Dict[str, Tuple[str, ...]]) -> Tuple[str, ...]:
    found = names.get(_key(text), ())
    if not found and " " not in text:  # "2cb" for "2C-B"
        joined = _key(text).replace("-", "")
        found = tuple(dict.fromkeys(
            name for key, values in names.items()
            if len(joined) > 1 and key.replace("-", "") == joined
            for name in values))
    return found


def _same_name(one: str, other: str) -> bool:
    return _key(one).replace("-", "") == _key(other).replace("-", "")


def _asked_names(name: str, answered: List[str], transport: Transport) -> List[str]:
    """The *answered* names that stand for *name*.

    The API can answer with the title of the page that the index links *name*
    to: ``"PCP"`` for ``"Phencyclidine"``.
    """
    same = [a for a in answered if _same_name(a, name)]
    if same or not answered:
        return same
    titles = [title for text, title in parse_page_links(_summary_page(transport))
              if _same_name(text, name)]
    return [a for a in answered if any(_same_name(a, title) for title in titles)]


def match_substance(sentence: str, *,
                    substance_list: Optional[List[str]] = None,
                    transport: Optional[Transport] = None) -> SubstanceMatch:
    """The substance that a whole query names, by its name or by a slang word.

    Case, accents, spaces and hyphens do not count. One amount at the start or
    the end (``"2 g of"``, ``"100ug"``) is set aside. Nothing else is: a text
    with any other word gives ``"no_match"``. A slang word with several
    meanings, or of one letter, is ambiguous.
    """
    if substance_list is None:
        substance_list = get_substance_list(transport=transport)
    names = _names(substance_list)
    text = _plain(sentence)

    listed = {_key(name): (name,) for name in substance_list}

    word, found = text, _look_up(text, names)
    for pattern in (_LEADING_AMOUNT, _TRAILING_AMOUNT):
        if found:
            break
        amount = pattern.search(text)
        if not amount:
            continue
        rest = pattern.sub("", text).strip(" .,;:!?\"")
        # a letter alone counts only unaided
        if len(rest) < 2 or (amount["unit"] in _BULK_UNITS and not _look_up(rest, listed)):
            continue
        word, found = rest, _look_up(rest, names)
        # "2C-T 7 pills" may be seven pills of 2C-T, or 2C-T-7
        longer = (_look_up(f"{rest} {amount['number']}", names)
                  or _look_up(rest + amount["number"], names))
        if found and longer:
            return SubstanceMatch("ambiguous", word=rest,
                                  candidates=tuple(dict.fromkeys(found + longer)))

    if not found:
        return SubstanceMatch("no_match")
    if len(found) > 1 or len(word) == 1:
        return SubstanceMatch("ambiguous", word=word, candidates=found)
    return SubstanceMatch("match", name=found[0], word=word)


def names_in_text(sentence: str, *,
                  substance_list: Optional[List[str]] = None,
                  transport: Optional[Transport] = None) -> Tuple[str, ...]:
    """Substance names and slang words that occur in a text, for review only.

    A candidate is not a match: the text can negate it, or mean another thing
    ("folic acid"). No search uses this to fetch doses.
    """
    if substance_list is None:
        substance_list = get_substance_list(transport=transport)
    text = _plain(sentence)
    hits = []
    for key, values in _names(substance_list).items():
        if len(key) < 2:
            continue
        pattern = r"[\s-]".join(map(re.escape, key.split("-")))
        for match in re.finditer(rf"(?<![\w-]){pattern}(?![\w-])", text):
            hits.append((match.start(), match.end(), values))
    kept: List[Tuple[int, int, Tuple[str, ...]]] = []
    for start, end, values in sorted(hits, key=lambda h: (h[0] - h[1], h[0])):
        if all(end <= s_ or start >= e for s_, e, _ in kept):
            kept.append((start, end, values))
    return tuple(dict.fromkeys(name for _, _, values in sorted(kept) for name in values))


def extract_substance_name(sentence: str, *,
                           substance_list: Optional[List[str]] = None,
                           transport: Optional[Transport] = None):
    """The substance that a whole query names, or ``False``.

    ``False`` also stands for an ambiguous query: see :func:`match_substance`.
    """
    found = match_substance(sentence, substance_list=substance_list,
                            transport=transport)
    return found.name or False


def search_psychonaut_wiki(substance: str, *,
                           resolve_name: bool = True,
                           substance_list: Optional[List[str]] = None,
                           transport: Optional[Transport] = None) -> SearchResults:
    """The data of the substance that a text names.

    With ``resolve_name``, a query without a match asks the API for nothing
    and gives an empty result. An answer for another substance than the one
    asked for is dropped, and the status is ``"no_match"``.
    """
    t = _t(transport)
    found = SubstanceMatch("unresolved", name=substance, word=substance)
    if resolve_name:
        found = match_substance(substance, substance_list=substance_list,
                                transport=t)
    nodes = []
    if found.name is not None:
        data = t.graphql(SUBSTANCE_QUERY, {"query": found.name})
        nodes = listed(data, "substances")
    if found.status == "match" and nodes:
        # the API searches loosely: keep the substance that was asked for only
        asked = _asked_names(found.name, [n.get("name") or "" for n in nodes], t)
        nodes = [n for n in nodes if n.get("name") in asked]
        if not nodes:
            found = SubstanceMatch("no_match", name=found.name, word=found.word)
    return SearchResults((Substance.from_graphql(node) for node in nodes),
                         status=found.status, query=found.name, word=found.word,
                         candidates=found.candidates)


def query_effects(substance: str, *,
                  transport: Optional[Transport] = None) -> List[Effect]:
    data = _t(transport).graphql(EFFECTS_QUERY, {"substance": substance})
    return [Effect.from_graphql(node) for node in (listed(data, "effectsBySubstance"))]


def query_erowid_experiences(substance: str, *,
                             limit: int = 100,
                             transport: Optional[Transport] = None) -> List[ErowidExperience]:
    data = _t(transport).graphql(EROWID_QUERY, {"substance": substance, "limit": limit})
    return [ErowidExperience.from_graphql(node) for node in (listed(data, "erowid"))]


def query_reagents(*, transport: Optional[Transport] = None) -> List[Reagent]:
    data = _t(transport).graphql(REAGENTS_QUERY)
    return [Reagent.from_graphql(node) for node in (listed(data, "reagents"))]


def query_reagent_colors(*, transport: Optional[Transport] = None) -> List[ReagentColor]:
    data = _t(transport).graphql(REAGENT_COLORS_QUERY)
    return [ReagentColor.from_graphql(node) for node in (listed(data, "reagentColors"))]


def query_reagent_results(substance: str, *,
                          transport: Optional[Transport] = None) -> List[Dict[str, Any]]:
    data = _t(transport).graphql(REAGENT_RESULTS_QUERY, {"substance": substance})
    return listed(data, "reagentResults")


def list_wiki_pages(timeout: float = 30.0) -> List[str]:
    try:
        from sitemapper import discover
    except ImportError:
        raise ImportError(
            "list_wiki_pages() needs sitemapper from a clone of "
            "https://github.com/LeMetadatarr/sitemapper. "
            "The package of that name on PyPI is a different project."
        )
    d = discover("https://psychonautwiki.org", timeout=timeout)
    wiki_urls = [u.loc for u in d.urls if "/wiki/" in u.loc]
    titles = [unquote(url.split("/wiki/")[-1]) for url in wiki_urls]
    return sorted(set(titles))


def fetch_page_text(title: str, *, transport: Optional[Transport] = None) -> str:
    """Fetch the rendered text of a wiki page via MediaWiki action=parse.

    A page that does not exist gives ``""``; a failed request raises.
    """
    session = _t(transport).session
    url = ("https://psychonautwiki.org/w/api.php?action=parse&prop=text&format=json"
           f"&page={title.replace(' ', '%20')}")
    r = session.get(url, timeout=30,
                    headers={"User-Agent": "tgbot/1.0 (research; harm-reduction dataset)"})
    try:
        r.raise_for_status()
    except Exception as exc:
        if is_missing(exc):
            return ""
        raise
    data = r.json()
    if "parse" not in data:
        if data.get("error", {}).get("code") == "missingtitle":
            return ""
        raise RuntimeError(f"no text for {title!r}: {data.get('error')}")
    return _clean_html_text(data["parse"]["text"]["*"])


def _clean_html_text(html: str) -> str:
    import re
    try:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "sup"]):
            tag.decompose()
        return re.sub(r"\n{3,}", "\n\n", soup.get_text("\n"))
    except Exception:
        return re.sub(r"<[^>]+>", " ", html)


class PsychonautWiki:
    def __init__(self, transport=None, *, flaresolverr_url: Optional[str] = None,
                 flaresolverr_timeout_ms: Optional[int] = None,
                 wayback: bool = False,
                 wayback_fallback: Optional[bool] = None) -> None:
        if isinstance(transport, Transport):
            self.transport = transport
        else:
            mode = "wayback" if wayback else transport
            self.transport = Transport(
                mode=mode,
                flaresolverr_url=flaresolverr_url,
                flaresolverr_timeout_ms=flaresolverr_timeout_ms,
                wayback_fallback=wayback_fallback,
            )
        self._substance_list: Optional[List[str]] = None

    @property
    def substance_list(self) -> List[str]:
        if self._substance_list is None:
            self._substance_list = get_substance_list(transport=self.transport)
        return self._substance_list

    def get_substance_list(self) -> List[str]:
        return self.substance_list

    def get_substance_index(self) -> Dict[str, Any]:
        return get_substance_index(transport=self.transport)

    def extract_substance_name(self, sentence: str):
        return extract_substance_name(sentence, substance_list=self.substance_list,
                                      transport=self.transport)

    def match_substance(self, sentence: str) -> SubstanceMatch:
        return match_substance(sentence, substance_list=self.substance_list,
                               transport=self.transport)

    def names_in_text(self, sentence: str) -> Tuple[str, ...]:
        return names_in_text(sentence, substance_list=self.substance_list)

    def search(self, substance: str, *, resolve_name: bool = True) -> SearchResults:
        return search_psychonaut_wiki(
            substance, resolve_name=resolve_name, transport=self.transport,
            substance_list=self.substance_list if resolve_name else None)

    def query_effects(self, substance: str) -> List[Effect]:
        return query_effects(substance, transport=self.transport)

    def query_erowid(self, substance: str, limit: int = 100) -> List[ErowidExperience]:
        return query_erowid_experiences(substance, limit=limit, transport=self.transport)

    def query_reagents(self) -> List[Reagent]:
        return query_reagents(transport=self.transport)

    def query_reagent_colors(self) -> List[ReagentColor]:
        return query_reagent_colors(transport=self.transport)

    def query_reagent_results(self, substance: str) -> List[Dict[str, Any]]:
        return query_reagent_results(substance, transport=self.transport)

    def list_wiki_pages(self, timeout: float = 30.0) -> List[str]:
        return list_wiki_pages(timeout=timeout)

    def fetch_page_text(self, title: str) -> str:
        return fetch_page_text(title, transport=self.transport)

    search_psychonaut_wiki = search
