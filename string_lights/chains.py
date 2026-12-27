# SPDX-License-Identifier: GPL-3.0-or-later
"""Joins edges to lines."""


def chains(edges):
    """Joins edges (pairs of indices) into chains: [(indices, closed)]. Forks start a new chain."""
    near = {}
    for a, b in edges:
        near.setdefault(a, []).append(b)
        near.setdefault(b, []).append(a)
    left = {frozenset(e) for e in edges}
    out = []

    def walk(a, b):
        left.discard(frozenset((a, b)))
        c = [a, b]
        while len(near[c[-1]]) == 2:
            n = next((x for x in near[c[-1]] if frozenset((c[-1], x)) in left), None)
            if n is None:
                break
            left.discard(frozenset((c[-1], n)))
            c.append(n)
        return c
    for v in sorted(near):
        if len(near[v]) != 2:
            for w in near[v]:
                if frozenset((v, w)) in left:
                    out.append((walk(v, w), False))
    while left:
        a, b = sorted(min(left, key=sorted))
        c = walk(a, b)
        closed = c[0] == c[-1]
        out.append((c[:-1] if closed else c, closed))
    return out
