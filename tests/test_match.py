"""A substance comes only from the whole query."""
from pathlib import Path

import pytest

from pypsychonaut import dataset, wiki
from pypsychonaut.parse import parse_substance_list
from pypsychonaut.slang import AMBIGUOUS_SLANG, DRUG_SLANG

SUBSTANCES = ["LSD", "MDMA", "MDA", "Ketamine", "2F-Ketamine", "DMT", "5-MeO-DMT",
              "4-AcO-DMT", "5-MeO-DALT", "2C-B", "2C-B-FLY", "1P-LSD",
              "1,4-Butanediol", "GHB", "Cocaine", "Heroin", "Cannabis", "MET",
              "DOB", "DOI", "Caffeine", "Methamphetamine", "Amphetamine",
              "\u03b1-PVP", "5-MeO-aMT", "Folic acid"]


def match(text):
    return wiki.match_substance(text, substance_list=SUBSTANCES)


@pytest.mark.parametrize("query,name", [
    ("1P LSD", "1P-LSD"), ("1p-lsd", "1P-LSD"), ("4-AcO DMT", "4-AcO-DMT"),
    ("5 meo dmt", "5-MeO-DMT"), ("5-MeO DALT", "5-MeO-DALT"),
    ("2C-B fly", "2C-B-FLY"), ("2F ketamine", "2F-Ketamine"),
    ("alpha pvp", "\u03b1-PVP"), ("2cb", "2C-B"), ("5meodmt", "5-MeO-DMT"),
    ("1,4-butanediol", "1,4-Butanediol"), ("Folic Acid", "Folic acid"),
    ("LSD?", "LSD"), ("folic acid 400 ug", "Folic acid"), ("K\u00e9tamine", "Ketamine"), ("Special K", "Ketamine"),
    ("1 tab of acid", "LSD"), ("2 g of weed", "Cannabis"),
    ("I took 1 pill of ecstasy", None), ("1 pill of ecstasy", "MDMA"),
    ("half a g of molly", "MDMA"), ("100ug LSD", "LSD"), ("LSD 100 \u00b5g", "LSD"),
    ("molly, 100 mg", "MDMA"), ("a line of coke", None), ("2 ml of 1,4-butanediol", "1,4-Butanediol"),
])
def test_the_whole_query_is_the_name(query, name):
    found = match(query)
    assert (found.status, found.name) == (("match", name) if name else ("no_match", None))


@pytest.mark.parametrize("text", [
    "acid and heroin", "LSD with GHB", "nitric acid",
    "liquid ecstasy 2 ml", "horse tranquilizer", "poppy tea", "we met yesterday",
    "ice cream", "bob is my uncle", "bob", "not acid, but MDMA", "do I", "me t",
    "took some acid last night", "1", "2 g", "10k", "one g of it", "2 g of k",
    "1 tab of acid and 1 of molly", "acid 1 tab of molly",
])
def test_any_other_word_means_no_match(text):
    found = match(text)
    assert (found.status, found.name, found.candidates) == ("no_match", None, ())
    assert wiki.extract_substance_name(text, substance_list=SUBSTANCES) is False


@pytest.mark.parametrize("query,candidates", [
    ("k", ("Ketamine",)), ("X?", ("MDMA",)), ("g", ("GHB",)), ("l", ("LSD",)),
    ("speed", ("Amphetamine", "Methamphetamine")),
    ("1 g of crystal", ("Methamphetamine", "MDMA")),
    ("tea", ("Caffeine", "Cannabis")),
])
def test_a_word_with_several_meanings_is_ambiguous(query, candidates):
    found = match(query)
    assert (found.status, found.name, found.candidates) == ("ambiguous", None, candidates)


@pytest.mark.parametrize("key", sorted(k for k in DRUG_SLANG if len(k) > 1))
def test_every_slang_key_alone_and_with_an_amount(key):
    for query in (key, f"100 mg of {key}", f"{key} 1 line"):
        found = wiki.match_substance(query, substance_list=[])
        assert (found.status, found.name) == ("match", DRUG_SLANG[key]), query
    assert wiki.match_substance(f"I took {key} today", substance_list=[]).status == "no_match"


@pytest.mark.parametrize("key", sorted(DRUG_SLANG) + sorted(AMBIGUOUS_SLANG))
def test_every_key_is_one_clean_name(key):
    assert key == key.strip().lower() and ";" not in key
    assert not key.replace(".", "").isdigit()
    assert not (key in DRUG_SLANG and key in AMBIGUOUS_SLANG)


@pytest.mark.parametrize("key", [
    "alpha", "bob", "morphine", "codeine", "opium", "toad venom", "methcathinone",
    "jwh-018", "cp 47", "4-ma", "theobromine", "25c-nbome", "25i-nbome", "bzp",
])
def test_wrong_entries_are_gone(key):
    assert key not in DRUG_SLANG


@pytest.mark.parametrize("text,names", [
    ("not acid, but MDMA", ("LSD", "MDMA")),
    ("can I mix weed with beer?", ("Cannabis", "alcohol")),
    ("I took 1P LSD", ("1P-LSD",)),
    ("just had a sandwich", ()),
])
def test_names_in_text_are_candidates_only(text, names):
    assert wiki.names_in_text(text, substance_list=SUBSTANCES) == names


SUMMARY_PAGE = Path(__file__).parent / "fixtures" / "summary_index.html"


class _Api:
    def __init__(self):
        self.asked = []

    def get_html(self, url):
        return SUMMARY_PAGE.read_text(encoding="utf-8")

    def graphql(self, query, variables):
        self.asked.append(variables["query"])
        return {"substances": [{"name": variables["query"]}]}


@pytest.fixture
def client():
    api = _Api()
    pw = wiki.PsychonautWiki.__new__(wiki.PsychonautWiki)
    pw.transport, pw._substance_list = api, SUBSTANCES
    return pw, api


@pytest.mark.parametrize("function", ["search", "search_psychonaut_wiki"])
def test_search_says_what_it_looked_up(client, function):
    pw, api = client
    found = getattr(pw, function)("1 tab of acid")
    assert api.asked == ["LSD"] and [s.name for s in found] == ["LSD"]
    assert (found.status, found.query, found.word) == ("match", "LSD", "acid")


@pytest.mark.parametrize("text,status,candidates", [
    ("2 g", "no_match", ()), ("nitric acid", "no_match", ()),
    ("not acid, but MDMA", "no_match", ()),
    ("speed", "ambiguous", ("Amphetamine", "Methamphetamine")),
])
def test_search_without_a_match_asks_nothing(client, text, status, candidates):
    pw, api = client
    found = pw.search(text)
    assert api.asked == [] and found == []
    assert (found.status, found.query, found.candidates) == (status, None, candidates)


def test_search_without_resolution_asks_for_the_text(client):
    pw, api = client
    found = pw.search("Adderall", resolve_name=False)
    assert api.asked == ["Adderall"]
    assert (found.status, found.query) == ("unresolved", "Adderall")


def test_module_search_uses_the_fetched_list(monkeypatch):
    monkeypatch.setattr(wiki, "get_substance_list", lambda transport=None: SUBSTANCES)
    api = _Api()
    assert wiki.search_psychonaut_wiki("2 g of weed", transport=api).query == "Cannabis"


def _index():
    html = SUMMARY_PAGE.read_text(encoding="utf-8")
    return parse_substance_list(html)


@pytest.mark.parametrize("query", [
    "{name} 7 pills", "{name} 7 mg", "{name} 7mg", "7 tabs of {name}", "7 mg {name}",
])
def test_a_number_that_completes_another_name_is_ambiguous(query):
    index = _index()
    assert len(index) > 100
    for name in index:
        listed = [name, f"{name}-7"]
        found = wiki.match_substance(query.format(name=name), substance_list=listed)
        assert (found.status, found.name) == ("ambiguous", None), name
        assert set(found.candidates) == set(listed), name


@pytest.mark.parametrize("query,candidates", [
    ("2C-T 7 pills", ("2C-T", "2C-T-7")), ("2C-T 2 tabs", ("2C-T", "2C-T-2")),
    ("2C-T 21 mg", ("2C-T", "2C-T-21")), ("21 mg of 2ct", ("2C-T", "2C-T-21")),
])
def test_the_2ct_family(query, candidates):
    found = wiki.match_substance(query, substance_list=["2C-T", "2C-T-2", "2C-T-7", "2C-T-21"])
    assert (found.status, found.candidates) == ("ambiguous", candidates)


@pytest.mark.parametrize("query", [
    "1 l of ice", "1 kg of ice", "1 l of acid", "1 l of speed", "acid 2 l", "1 kg weed",
])
def test_no_bulk_amount_of_a_slang_word(query):
    assert match(query).status == "no_match"


@pytest.mark.parametrize("query,name", [
    ("1 kg of caffeine", "Caffeine"), ("1 l of 1,4-butanediol", "1,4-Butanediol"),
    ("1 ml of acid", "LSD"),
])
def test_a_substance_name_keeps_the_larger_units(query, name):
    assert match(query).name == name


def test_4_mma_names_nothing():
    assert match("4-mma").status == "no_match"


def test_an_answer_for_another_substance_gives_no_doses(client):
    pw, api = client
    api.graphql = lambda query, variables: {"substances": [{"name": "25I-NBOMe"}]}
    found = pw.search("LSD")
    assert found == [] and (found.status, found.query) == ("no_match", "LSD")


def test_the_corpus_files_no_other_substance(tmp_path):
    api = _Api()
    api.graphql = lambda query, variables: {"substances": [{"name": "25I-NBOMe"}]}
    assert dataset.dump_substance("LSD", str(tmp_path), transport=api) is None
    assert list(tmp_path.iterdir()) == []


# index name, title of the page that the index links it to
PAGE_TITLES = [
    ("Phencyclidine", "PCP"), ("Eticyclidine", "PCE"), ("Hydroxetamine", "HXE"),
    ("Methoxisopropamine", "MXiPr"), ("Nitrous oxide", "Nitrous"), ("2'-Oxo-PCE", "O-PCE"),
]


def _answers(name):
    api = _Api()
    api.graphql = lambda query, variables: {"substances": [{"name": name}]}
    return api


@pytest.mark.parametrize("name,title", PAGE_TITLES)
def test_an_answer_under_the_page_title_is_the_substance(tmp_path, name, title):
    found = wiki.search_psychonaut_wiki(name, substance_list=_index(), transport=_answers(title))
    assert (found.status, found.query, [s.name for s in found]) == ("match", name, [title])
    assert dataset.dump_substance(name, str(tmp_path), transport=_answers(title))


def test_the_page_title_of_another_substance_gives_no_doses():
    found = wiki.search_psychonaut_wiki(
        "Phencyclidine", substance_list=_index(), transport=_answers("PCE"))
    assert found == [] and found.status == "no_match"
