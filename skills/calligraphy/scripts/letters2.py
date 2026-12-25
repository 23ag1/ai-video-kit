# Flourished-script letterforms: overrides on letters.py. Straight stems, narrow loops, tall capitals.
# For a capital: the first stroke's start takes the top oval, the last stroke's end takes the big oval.
from letters import L as BASE, stem, EXIT, tail
from caps import CAPS


def asc(x=.0, top=2.9):
    return [(x + .1, 1.0), (x + .3, top * .75), (x + .24, top), (x + .14, top * .9), (x + .06, top * .5), (x, .6)]


L = dict(BASE)
L.update({
    "b": ([asc() + [(.0, .2), (.1, 0), (.28, .1), (.4, .5), (.36, .88), (.26, .82), (.34, .72), (.5, .76), (.66, .84)]], .66, "flow"),
    "d": ([BASE["a"][0][0] + [(.6, 1.9), (.56, 2.9)], stem(.56, 2.9)], 1.2, "flow"),
    "h": ([asc() + [(.0, 0)], tail(.0, .46)], 1.08, "flow"),
    "k": ([asc() + [(.0, 0)], BASE["k"][0][1]], 1.1, "flow"),
    "l": ([asc() + [(.0, .2), (.1, 0), (.28, .1), (.46, .32)]], .46, "flow"),
    "t": ([stem(.03, 2.0)], .66, "cusp", None, [(-.22, 1.02), (.1, 1.1), (.52, 1.14)]),
})
L.update({k: (v[0], v[1], "cap") for k, v in CAPS.items()})
