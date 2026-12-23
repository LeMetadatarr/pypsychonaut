"""The hint of ``list_wiki_pages`` when our sitemapper is not installed."""
import sys
import types

import pytest

import pypsychonaut


@pytest.mark.parametrize("installed", [None, types.ModuleType("sitemapper")],
                         ids=["nothing", "the PyPI package of that name"])
def test_the_hint_names_the_clone_and_no_pip_command(monkeypatch, installed):
    monkeypatch.setitem(sys.modules, "sitemapper", installed)
    with pytest.raises(ImportError) as error:
        pypsychonaut.list_wiki_pages()
    assert "https://github.com/LeMetadatarr/sitemapper" in str(error.value)
    assert "pip install" not in str(error.value)
