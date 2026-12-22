"""A number, a unit or a chance word must not pick the substance of a sentence."""
import pytest

from pypsychonaut import wiki
from pypsychonaut.slang import DRUG_SLANG

SUBSTANCES = ["LSD", "MDMA", "Ketamine", "DMT", "5-MeO-DMT", "4-AcO-DMT", "2C-B",
              "1P-LSD", "1,4-Butanediol", "GHB", "THC", "Cocaine", "Heroin",
              "Cannabis"]


def extract(sentence):
    return wiki.extract_substance_name(sentence, substance_list=SUBSTANCES)


def match(sentence):
    return wiki.match_substance(sentence, substance_list=SUBSTANCES)


@pytest.mark.parametrize("sentence,name", [
    ("1 tab of acid", "LSD"),
    ("I took 1 pill of ecstasy", "MDMA"),
    ("2 g of weed", "THC"),
    ("100ug of lsd", "LSD"),
    ("1 l of beer", "alcohol"),
    ("2 x 100 mg of molly and ecstasy", "MDMA"),
    ("half a g of special k", "Ketamine"),
    ("20 mg of 2C-B", "2C-B"),
    ("15mg 4-AcO-DMT, 1 time", "4-AcO-DMT"),
    ("1 tab of 1P-LSD.", "1P-LSD"),
    ("5 mg 5-MeO-DMT", "5-MeO-DMT"),
    ("2 ml of 1,4-butanediol", "1,4-Butanediol"),
    ("crystal meth", "methamphetamines"),
])
def test_the_named_substance_is_found(sentence, name):
    assert extract(sentence) == name


@pytest.mark.parametrize("key", sorted(k for k in DRUG_SLANG if len(k) > 1))
@pytest.mark.parametrize("sentence", ["{}", "I took {} today",
                                      "1 x 100 mg of {}, 2 g and 1 l"])
def test_every_slang_key_among_numbers_and_units(key, sentence):
    found = wiki.match_substance(sentence.format(key), substance_list=[])
    assert (found.status, found.name) == ("match", DRUG_SLANG[key])


@pytest.mark.parametrize("key", sorted(DRUG_SLANG))
def test_every_key_is_one_clean_name(key):
    assert key == key.strip().lower() and ";" not in key
    assert not key.replace(".", "").isdigit() and key not in ("etc.", "unknown")


@pytest.mark.parametrize("sentence", [
    "1", "2 g", "100 µg", "5 ml", "10k", "2x", "1 1 1", "one g of it",
    "my k key is broken", "e", "she got an e in the exam", "draw an x here",
    "vitamin g is old", "an l shaped room", "we ran a 5 k", "x marks the spot",
    "see the list, etc.", "an unknown thing", "just had a sandwich", "x-ray",
    "a methodical teammate", "20 mg of 2-CBX",
])
def test_no_substance_in_ordinary_words_and_quantities(sentence):
    assert extract(sentence) is False
    assert match(sentence).status == "none"


@pytest.mark.parametrize("query,candidate", [
    ("k", "Ketamine"), ("K?", "Ketamine"), (" x ", "MDMA"),
    ("g", "GHB"), ("l", "LSD"),
])
def test_one_letter_alone_is_ambiguous(query, candidate):
    found = match(query)
    assert (found.status, found.name, found.candidates) == ("ambiguous", None, (candidate,))
    assert extract(query) is False


@pytest.mark.parametrize("sentence,candidates", [
    ("acid and molly", ("LSD", "MDMA")),
    ("can I mix 2 g of weed with 1 beer", ("THC", "alcohol")),
    ("lsd, 2C-B", ("LSD", "2C-B")),
    ("ice tea", ("methamphetamines", "caffeine")),
])
def test_two_substances_are_ambiguous(sentence, candidates):
    found = match(sentence)
    assert (found.status, found.name, found.candidates) == ("ambiguous", None, candidates)
    assert extract(sentence) is False


class _Api:
    def __init__(self):
        self.asked = []

    def get_html(self, url):
        raise AssertionError("no page is needed")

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


@pytest.mark.parametrize("sentence,status,candidates", [
    ("2 g", "none", ()), ("something for a cold", "none", ()),
    ("k", "ambiguous", ("Ketamine",)),
    ("acid and molly", "ambiguous", ("LSD", "MDMA")),
])
def test_search_without_one_match_asks_nothing(client, sentence, status, candidates):
    pw, api = client
    found = pw.search(sentence)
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
    assert wiki.search_psychonaut_wiki("2 g of weed", transport=api).query == "THC"
