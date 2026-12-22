"""Street/slang name → canonical substance lexicon for PsychonautWiki.

``DRUG_SLANG`` maps a colloquial name (lower-case key) to the canonical
substance name PsychonautWiki indexes it under. It powers
:func:`pypsychonaut.extract_substance_name`, which normalises free text into a
queryable substance before hitting the GraphQL API.

This is a hand-curated mapping; the values are the spellings PsychonautWiki
prefers (e.g. ``"acid"`` → ``"lsd"``). A key matches a whole query only. A key
of one letter is ambiguous.
"""
from __future__ import annotations

from typing import Dict, Tuple

DRUG_SLANG: Dict[str, str] = {
    'marijuana': 'cannabis',
    'hashish': 'cannabis',
    'hash': 'cannabis',
    'weed': 'cannabis',
    'marijjuana': 'cannabis',
    'cannabis': 'cannabis',
    'benzo fury': '6-apb',
    'l': 'lsd',
    'x': 'mdma',
    'pepper oil': 'capsaicin',
    'cpp': 'piperazines',
    'blow': 'cocaine',
    'foxy': '5-meo-dipt',
    'symmetry': 'salvinorin b ethoxymethyl ether',
    'nexus': '2c-b',
    'robo': 'dxm',
    'tussin': 'dxm',
    'methylethyltryptamine': 'met',
    'it-290': 'amt',
    'coffee': 'caffeine',
    'mpa': 'methiopropamine',
    'ergine': 'lsa',
    'mxe': 'methoxetamine',
    '4-ho-met': '4-hydroxy-met',
    'metocin': '4-hydroxy-met',
    'methylcybin': '4-hydroxy-met',
    'mdea': 'mde',
    'elavil': 'amitriptyline',
    'bk-mdma': 'methylone',
    'eve': 'mde',
    'dimitri': 'dmt',
    'dr. bob': 'dob',
    'doctor bob': 'dob',
    'mini thins': 'ephedrine',
    'meth': 'methamphetamine',
    'acid': 'lsd',
    'wine': 'alcohol',
    'methyl-j': 'mbdb',
    'krokodil': 'desomorphine',
    '5-hydroxy-dmt': 'bufotenin',
    '3-cpp': 'mcpp',
    'special k': 'ketamine',
    'ice': 'methamphetamine',
    'gravel': 'alpha-pvp',
    'whippits': 'nitrous',
    'g': 'ghb',
    'k': 'ketamine',
    'quaaludes': 'methaqualone',
    'u4ea': '4-methylaminorex',
    'horse': 'heroin',
    '4-b': '1,4-butanediol',
    'naptha': 'petroleum ether',
    'beer': 'alcohol',
    'bees': '2c-b',
    '2c-bromo-fly': '2c-b-fly',
    'flatliner': '4-mta',
    'orexins': 'hypocretin',
    "meduna's mixture": 'carbogen',
    'bdo': '1,4-butanediol',
    'fatal meperedine-analog contaminant': 'mptp',
    'paramethoxyamphetamine': 'pma',
    'eden': 'mbdb',
    'la-111': 'lsa',
    'yaba': 'methamphetamine',
    'ethyl cat': 'ethylcathinone',
    'stp': 'dom',
    'flakka': 'alpha-pvp',
    'yage': 'ayahuasca',
    'ecstasy': 'mdma',
    'molly': 'mdma',
    'ludes': 'methaqualone',
    'golden eagle': '4-mta',
    '4-mma': 'pmma',
    'o-dms': '5-meo-amt',
    'liquor': 'alcohol',
    'mephedrone': '4-methylmethcathinone',
    'phencyclidine': 'pcp',
    'pink adrenaline': 'adrenochrome',
    '4-mec': '4-methylethcathinone',
    'green fairy': 'absinthe',
    'laa': 'lsa',
    'paramethoxymethylamphetamine': 'pmma',
    'flephedrone': '4-fluoromethcathinone',
    'foxy methoxy': '5-meo-dipt',
    '3c-bromo-dragonfly': 'bromo-dragonfly',
    'mdai': 'mdai',
}

#: Words that stand for more than one substance.
AMBIGUOUS_SLANG: Dict[str, Tuple[str, ...]] = {
    "crystal": ("methamphetamine", "mdma"),
    "speed": ("amphetamine", "methamphetamine"),
    "tea": ("caffeine", "cannabis"),
}

__all__ = ["DRUG_SLANG", "AMBIGUOUS_SLANG"]
