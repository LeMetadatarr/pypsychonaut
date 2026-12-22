from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import unquote

from pypsychonaut._transport import Transport, default_transport
from pypsychonaut.parse import parse_substance_index, parse_substance_list
from pypsychonaut.slang import DRUG_SLANG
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
    return parse_substance_list(_t(transport).get_html(SUMMARY_INDEX))


def get_substance_index(*, transport: Optional[Transport] = None) -> Dict[str, Any]:
    return parse_substance_index(_t(transport).get_html(SUMMARY_INDEX))


# A number, a unit or a count of something: none of them names a substance.
_QUANTITY = re.compile(r"(?:\d+(?:[.,]\d+)?)?\s*(?:mg|g|ug|µg|μg|mcg|ml|l|k|x)?")


@dataclass(frozen=True)
class SubstanceMatch:
    """What a text names.

    ``status`` is ``"match"``, ``"ambiguous"`` or ``"none"``. Only a match has
    a ``name``, and ``word`` is the part of the text that led to it.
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
    text = re.sub(r"[\u2010-\u2015\u2212]", "-", text.lower())
    return text.replace("\u2019", "'")


def match_substance(sentence: str, *,
                    substance_list: Optional[List[str]] = None,
                    transport: Optional[Transport] = None) -> SubstanceMatch:
    """Find the substance that a text names, by its name or by a slang word.

    Names match as whole words. A longer match beats a shorter one inside it,
    and a substance name beats slang for the same words. Two substances in one
    text are ambiguous. A key of one letter counts only as the whole text, and
    is ambiguous.
    """
    if substance_list is None:
        substance_list = get_substance_list(transport=transport)
    text = _plain(sentence)
    listed = {_plain(name): name for name in substance_list}

    def shown(canonical: str) -> str:
        return listed.get(canonical, canonical)

    alone = text.strip(" \t\n.,;:!?\"'()")
    if len(alone) == 1 and alone in DRUG_SLANG:
        return SubstanceMatch("ambiguous", word=alone,
                              candidates=(shown(DRUG_SLANG[alone]),))

    names = {**DRUG_SLANG, **{key: key for key in listed}}  # a name beats slang
    hits = []
    for key, canonical in names.items():
        if len(key) < 2 or _QUANTITY.fullmatch(key) or key not in text:
            continue
        # a hyphen or a number with a comma continues a word
        pattern = rf"(?<![\w-])(?<!\d[.,]){re.escape(key)}(?![\w-])(?![.,]\d)"
        hits += [(m.start(), m.end(), canonical) for m in re.finditer(pattern, text)]

    kept: List[Tuple[int, int, str]] = []
    for start, end, canonical in sorted(hits, key=lambda h: (h[0] - h[1], h[0])):
        if all(end <= s or start >= e for s, e, _ in kept):
            kept.append((start, end, canonical))
    kept.sort()
    found = tuple(dict.fromkeys(shown(canonical) for _, _, canonical in kept))
    if not found:
        return SubstanceMatch("none")
    if len(found) > 1:
        return SubstanceMatch("ambiguous", candidates=found)
    start, end, _ = kept[0]
    return SubstanceMatch("match", name=found[0], word=text[start:end])


def extract_substance_name(sentence: str, *,
                           substance_list: Optional[List[str]] = None,
                           transport: Optional[Transport] = None):
    """The one substance that a text names, or ``False``.

    ``False`` also stands for an ambiguous text: see :func:`match_substance`.
    """
    found = match_substance(sentence, substance_list=substance_list,
                            transport=transport)
    return found.name or False


def search_psychonaut_wiki(substance: str, *,
                           resolve_name: bool = True,
                           substance_list: Optional[List[str]] = None,
                           transport: Optional[Transport] = None) -> SearchResults:
    """The data of the substance that a text names.

    With ``resolve_name``, a text without exactly one match asks the API for
    nothing and gives an empty result.
    """
    t = _t(transport)
    found = SubstanceMatch("unresolved", name=substance, word=substance)
    if resolve_name:
        found = match_substance(substance, substance_list=substance_list,
                                transport=t)
    nodes = []
    if found.name is not None:
        data = t.graphql(SUBSTANCE_QUERY, {"query": found.name})
        nodes = data.get("substances") or []
    return SearchResults((Substance.from_graphql(node) for node in nodes),
                         status=found.status, query=found.name, word=found.word,
                         candidates=found.candidates)


def query_effects(substance: str, *,
                  transport: Optional[Transport] = None) -> List[Effect]:
    data = _t(transport).graphql(EFFECTS_QUERY, {"substance": substance})
    return [Effect.from_graphql(node) for node in (data.get("effectsBySubstance") or [])]


def query_erowid_experiences(substance: str, *,
                             limit: int = 100,
                             transport: Optional[Transport] = None) -> List[ErowidExperience]:
    data = _t(transport).graphql(EROWID_QUERY, {"substance": substance, "limit": limit})
    return [ErowidExperience.from_graphql(node) for node in (data.get("erowid") or [])]


def query_reagents(*, transport: Optional[Transport] = None) -> List[Reagent]:
    data = _t(transport).graphql(REAGENTS_QUERY)
    return [Reagent.from_graphql(node) for node in (data.get("reagents") or [])]


def query_reagent_colors(*, transport: Optional[Transport] = None) -> List[ReagentColor]:
    data = _t(transport).graphql(REAGENT_COLORS_QUERY)
    return [ReagentColor.from_graphql(node) for node in (data.get("reagentColors") or [])]


def query_reagent_results(substance: str, *,
                          transport: Optional[Transport] = None) -> List[Dict[str, Any]]:
    data = _t(transport).graphql(REAGENT_RESULTS_QUERY, {"substance": substance})
    return data.get("reagentResults") or []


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
    """Fetch the rendered text of a wiki page via MediaWiki action=parse."""
    session = _t(transport).session
    url = ("https://psychonautwiki.org/w/api.php?action=parse&prop=text&format=json"
           f"&page={title.replace(' ', '%20')}")
    r = session.get(url, timeout=30,
                    headers={"User-Agent": "tgbot/1.0 (research; harm-reduction dataset)"})
    if r.status_code >= 400:
        return ""
    try:
        return _clean_html_text(r.json()["parse"]["text"]["*"])
    except (KeyError, ValueError, TypeError):
        return ""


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
