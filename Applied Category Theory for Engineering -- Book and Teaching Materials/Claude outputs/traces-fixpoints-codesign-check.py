#!/usr/bin/env python3
"""
Machine checks for the report "Traces and fixed points: from relations and monotone relations
to co-design" (traces-fixpoints-codesign.tex, 26 November 2026).

Everything is brute force on small finite posets. The script checks
  * the general lemmas on the dagger of a trace (tap lemma, separable trace formula,
    trace from dagger, naturality, dinaturality and fixed-point equation for copyable maps)
    in the category of monotone relations;
  * the main theorem: the trace of the companion of a monotone function is the companion
    of the least-fixed-point trace (and the dual statement for conjoints);
  * the properties of the least-fixed-point operator (fixed point, dinaturality, Bekic);
  * Hasegawa's operator (called ddagger in the report) and its comparison with the dagger;
  * the Kleene iteration for loops of design problems (upper sets and antichains),
    the corrected antichain formula, and the counterexample to the literal formula;
  * the example on N x N from Censi's paper;
  * finite truncations of the infinite counterexamples of the report.

Usage:  python3 traces-fixpoints-codesign-check.py [number of random trials] [seed]
"""
import itertools
import math
import random
import sys

TRIALS = int(sys.argv[1]) if len(sys.argv) > 1 else 150
SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 2026
rng = random.Random(SEED)


# ---------------------------------------------------------------------------
# finite posets
# ---------------------------------------------------------------------------
class Poset:
    def __init__(self, elems, leq):
        self.elems = list(elems)
        self.leq = leq  # function (x, y) -> bool
        self._le = {(x, y): bool(leq(x, y)) for x in self.elems for y in self.elems}

    def le(self, x, y):
        return self._le[(x, y)]

    def up(self, S):
        S = list(S)
        return frozenset(y for y in self.elems if any(self.le(x, y) for x in S))

    def down(self, S):
        S = list(S)
        return frozenset(y for y in self.elems if any(self.le(y, x) for x in S))

    def minimal(self, S):
        S = set(S)
        return frozenset(x for x in S if not any(self.le(y, x) and y != x for y in S))

    def upper_sets(self):
        res = set()
        for k in range(len(self.elems) + 1):
            for c in itertools.combinations(self.elems, k):
                res.add(self.up(c))
        return res

    def bottom(self):
        for x in self.elems:
            if all(self.le(x, y) for y in self.elems):
                return x
        return None

    def top(self):
        for x in self.elems:
            if all(self.le(y, x) for y in self.elems):
                return x
        return None


def product(P, Q):
    elems = [(p, q) for p in P.elems for q in Q.elems]
    return Poset(elems, lambda x, y: P.le(x[0], y[0]) and Q.le(x[1], y[1]))


ONE = Poset([()], lambda x, y: True)


def random_poset(n, p=0.35, bottom=False, top=False, discrete=False):
    """random poset on n points (transitive closure of a random DAG)"""
    names = list(range(n))
    rel = {(i, j): (i == j) for i in names for j in names}
    if not discrete:
        for i in names:
            for j in names:
                if i < j and rng.random() < p:
                    rel[(i, j)] = True
        for k in names:
            for i in names:
                for j in names:
                    if rel[(i, k)] and rel[(k, j)]:
                        rel[(i, j)] = True
    elems = list(names)
    if bottom:
        elems = ['bot'] + elems
    if top:
        elems = elems + ['top']

    def leq(x, y):
        if x == y or x == 'bot' or y == 'top':
            return True
        if x == 'top' or y == 'bot':
            return False
        return rel[(x, y)]

    return Poset(elems, leq)


def random_monotone_map(P, Q, tries=2000):
    """random monotone function P -> Q (rejection free: build along a linear extension)"""
    order = sorted(P.elems, key=lambda x: sum(P.le(y, x) for y in P.elems))
    for _ in range(tries):
        g = {}
        ok = True
        for x in order:
            lower = [g[y] for y in g if P.le(y, x)]
            cands = [q for q in Q.elems if all(Q.le(l, q) for l in lower)]
            if not cands:
                ok = False
                break
            g[x] = rng.choice(cands)
        if ok:
            return g
    raise RuntimeError("no monotone map found")


# ---------------------------------------------------------------------------
# monotone relations (as frozensets of pairs), the category mRel
# ---------------------------------------------------------------------------
def close(P, Q, R):
    """smallest monotone relation P -|-> Q containing R"""
    return frozenset((p, q) for p in P.elems for q in Q.elems
                     if any(P.le(p, p1) and Q.le(q1, q) for (p1, q1) in R))


def random_mrel(P, Q, density=0.2):
    R = [(p, q) for p in P.elems for q in Q.elems if rng.random() < density]
    return close(P, Q, R)


def is_monotone_rel(P, Q, R):
    return close(P, Q, R) == frozenset(R)


def comp(R, S):
    """R ; S (first R, then S)"""
    byfirst = {}
    for (q, r) in S:
        byfirst.setdefault(q, []).append(r)
    return frozenset((p, r) for (p, q) in R for r in byfirst.get(q, ()))


def ident(P):
    return frozenset((x, y) for x in P.elems for y in P.elems if P.le(x, y))


def tensor(R, S):
    return frozenset(((a, c), (b, d)) for (a, b) in R for (c, d) in S)


def companion(P, Q, g):
    return frozenset((p, q) for p in P.elems for q in Q.elems if Q.le(g[p], q))


def conjoint(P, Q, g):
    """conjoint of g : P -> Q, a monotone relation Q -|-> P"""
    return frozenset((q, p) for p in P.elems for q in Q.elems if Q.le(q, g[p]))


def trace(R):
    """R : A x C -|-> B x C given as pairs ((a,c),(b,c')); the canonical trace"""
    return frozenset((a, b) for ((a, c), (b, c2)) in R if c == c2)


def hat(P, Q, R):
    return {p: frozenset(q for q in Q.elems if (p, q) in R) for p in P.elems}


# structure maps (companions of the structure maps of the cartesian category Pos)
def copy(P):
    PP = product(P, P)
    return companion(P, PP, {x: (x, x) for x in P.elems})


def discard(P):
    return companion(P, ONE, {x: () for x in P.elems})


def swap(P, Q):
    return companion(product(P, Q), product(Q, P), {(p, q): (q, p) for p in P.elems for q in Q.elems})


def cmap(P, Q, fn):
    """companion of the monotone function given by the python function fn"""
    return companion(P, Q, {x: fn(x) for x in P.elems})


# ---------------------------------------------------------------------------
# reporting
# ---------------------------------------------------------------------------
results = []


def report(name, ok, extra=""):
    results.append((name, ok))
    print(("PASS  " if ok else "FAIL  ") + name + (("   [" + extra + "]") if extra else ""))


# ---------------------------------------------------------------------------
# 1. trace axioms in mRel (sanity) and the "<=" form
# ---------------------------------------------------------------------------
def test_trace_basics():
    ok_leq = ok_yank = ok_dinat = ok_natA = ok_natB = ok_sup = True
    for _ in range(TRIALS):
        A = random_poset(rng.randint(1, 3))
        B = random_poset(rng.randint(1, 3))
        C = random_poset(rng.randint(1, 3))
        C2 = random_poset(rng.randint(1, 3))
        AC, BC = product(A, C), product(B, C)
        M = random_mrel(AC, BC, 0.15)
        leqform = frozenset((a, b) for ((a, c), (b, c2)) in M if C.le(c2, c))
        ok_leq &= (leqform == trace(M))
        # yanking
        sw = swap(C, C)
        ok_yank &= (trace(sw) == ident(C))
        # dinaturality  u : A x C -> B x C2,  v : C2 -> C
        u = random_mrel(AC, product(B, C2), 0.2)
        v = random_mrel(C2, C, 0.3)
        lhs = trace(comp(u, tensor(ident(B), v)))
        rhs = trace(comp(tensor(ident(A), v), u))
        ok_dinat &= (lhs == rhs)
        # naturality in A and B
        A2 = random_poset(rng.randint(1, 3))
        w = random_mrel(A2, A, 0.3)
        ok_natA &= (trace(comp(tensor(w, ident(C)), M)) == comp(w, trace(M)))
        w2 = random_mrel(B, A2, 0.3)
        ok_natB &= (trace(comp(M, tensor(w2, ident(C)))) == comp(trace(M), w2))
        # superposing with an arbitrary morphism E -> F: ((e,a),c) -> ((f,b),c)
        E, F = random_poset(2), random_poset(2)
        vv = random_mrel(E, F, 0.4)
        big = frozenset((((e, a), c), ((f, b), c2)) for (e, f) in vv for ((a, c), (b, c2)) in M)
        expect = frozenset(((e, a), (f, b)) for (e, f) in vv for (a, b) in trace(M))
        ok_sup &= (trace(big) == expect)
    report("mRel: '<=' form of the trace", ok_leq)
    report("mRel: yanking", ok_yank)
    report("mRel: dinaturality for all morphisms", ok_dinat)
    report("mRel: naturality in A", ok_natA)
    report("mRel: naturality in B", ok_natB)
    report("mRel: superposing", ok_sup)


# ---------------------------------------------------------------------------
# 2. the dagger: f^dagger = Tr(f ; copy),  general lemmas
# ---------------------------------------------------------------------------
def dagger(A, X, f):
    """f : A x X -|-> X ;  returns f^dagger : A -|-> X"""
    return trace(comp(f, copy(X)))


def dagger_explicit(A, X, f):
    """up-closure of the exact loop values"""
    return frozenset((a, x) for a in A.elems for x in X.elems
                     if any(X.le(y, x) and ((a, y), y) in f for y in X.elems))


def is_copyable(P, Q, d):
    return comp(d, copy(Q)) == comp(copy(P), tensor(d, d))


def is_discardable(P, Q, d):
    return comp(d, discard(Q)) == discard(P)


def test_dagger():
    ok_expl = ok_tap = ok_sep = ok_fromdag = ok_nat = True
    ok_fix_copy = ok_dinat_copy = True
    fix_fail_noncopy = dinat_fail_noncopy = 0
    ok_copy_char = True
    ok_fix_incl = True
    for _ in range(TRIALS):
        A = random_poset(rng.randint(1, 3))
        B = random_poset(rng.randint(1, 3))
        X = random_poset(rng.randint(1, 4))
        AX = product(A, X)
        f = random_mrel(AX, X, 0.25)
        fd = dagger(A, X, f)
        ok_expl &= (fd == dagger_explicit(A, X, f))
        # tap lemma: Tr( (a,x) |-> (x, f(a,x)) ) = f^dagger
        tap = frozenset(((a, x), (x1, y)) for a in A.elems for x in X.elems
                        for x1 in X.elems for y in X.elems
                        if X.le(x, x1) and ((a, x), y) in f)
        ok_tap &= (trace(tap) == fd)
        # separable trace formula: Tr( copy_{AxX} ; (k (x) f) ) = copy_A ; (id (x) f^dagger) ; k
        k = random_mrel(AX, B, 0.25)
        sep = frozenset(((a, x), (b, y)) for ((a, x), b) in k for ((a2, x2), y) in f
                        if (a2, x2) == (a, x))
        rhs = frozenset((a, b) for (a, x) in fd for ((a2, x2), b) in k if (a2, x2) == (a, x))
        ok_sep &= (trace(sep) == rhs)
        # trace from dagger
        BX = product(B, X)
        u = random_mrel(AX, BX, 0.15)
        ABX = product(A, BX)
        ut = frozenset(((a, (b0, x)), bx) for ((a, x), bx) in u for b0 in B.elems)
        utd = dagger(A, BX, ut)
        proj = frozenset(((b, x), b1) for b in B.elems for x in X.elems for b1 in B.elems if B.le(b, b1))
        ok_fromdag &= (comp(utd, proj) == trace(u))
        # naturality in A for arbitrary monotone relations
        A2 = random_poset(rng.randint(1, 3))
        v = random_mrel(A2, A, 0.3)
        ok_nat &= (dagger(A2, X, comp(tensor(v, ident(X)), f)) == comp(v, fd))
        # fixed point equation  f^dagger = copy_A ; (id (x) f^dagger) ; f
        fixrhs = frozenset((a, x) for (a, x1) in fd for ((a2, x2), x) in f if (a2, x2) == (a, x1))
        ok_fix_incl &= (fd <= fixrhs)
        if is_copyable(AX, X, f):
            ok_fix_copy &= (fd == fixrhs)
        elif fd != fixrhs:
            fix_fail_noncopy += 1
        # copyable maps: all values of hat are down-directed
        h = hat(AX, X, f)
        directed = all(any(X.le(z, y1) and X.le(z, y2) for z in h[p]) for p in AX.elems
                       for y1 in h[p] for y2 in h[p])
        ok_copy_char &= (directed == is_copyable(AX, X, f))
        # dinaturality: f1 : A x X -> Y, g : Y -> X
        Y = random_poset(rng.randint(1, 3))
        f1 = random_mrel(AX, Y, 0.3)
        if rng.random() < 0.5:
            gm = random_monotone_map(Y, X)
            g = companion(Y, X, gm)
        else:
            g = random_mrel(Y, X, 0.3)
        lhs = dagger(A, X, comp(f1, g))
        rhs = comp(dagger(A, Y, comp(tensor(ident(A), g), f1)), g)
        if is_copyable(Y, X, g):
            ok_dinat_copy &= (lhs == rhs)
        elif lhs != rhs:
            dinat_fail_noncopy += 1
    report("dagger = up-closure of the exact loop values", ok_expl)
    report("tap lemma", ok_tap)
    report("separable trace formula", ok_sep)
    report("trace recovered from the dagger", ok_fromdag)
    report("dagger natural in A for all monotone relations", ok_nat)
    report("fixed-point equation of the dagger for copyable maps", ok_fix_copy)
    report("dagger is included in copy;(id x dagger);f for all maps", ok_fix_incl)
    report("fixed-point equation of the dagger FAILS for some non-copyable map",
           fix_fail_noncopy > 0, "%d failures found" % fix_fail_noncopy)
    report("dinaturality of the dagger for copyable g", ok_dinat_copy)
    report("dinaturality of the dagger FAILS for some non-copyable g",
           dinat_fail_noncopy > 0, "%d failures found" % dinat_fail_noncopy)
    report("copyable iff all sets hat d(p) are down-directed", ok_copy_char)


def test_copyable_are_companions():
    ok = True
    for _ in range(TRIALS):
        P = random_poset(rng.randint(1, 4))
        Q = random_poset(rng.randint(1, 4))
        d = random_mrel(P, Q, 0.3)
        if is_copyable(P, Q, d) and is_discardable(P, Q, d):
            h = hat(P, Q, d)
            mins = {p: Q.minimal(h[p]) for p in P.elems}
            ok &= all(len(mins[p]) == 1 for p in P.elems)
            g = {p: next(iter(mins[p])) for p in P.elems}
            ok &= (companion(P, Q, g) == d)
    report("finite posets: copyable + discardable = companion of a monotone function", ok)


# ---------------------------------------------------------------------------
# 3. least fixed points; the companion functor is traced
# ---------------------------------------------------------------------------
def lfp(X, g):
    """least fixed point of a monotone g on a finite poset with bottom, by Kleene iteration"""
    x = X.bottom()
    assert x is not None
    while g(x) != x:
        assert X.le(x, g(x))
        x = g(x)
    return x


def gfp(X, g):
    x = X.top()
    assert x is not None
    while g(x) != x:
        x = g(x)
    return x


def test_companion_traced():
    ok = ok_dual = ok_lpp = ok_dag = True
    for _ in range(TRIALS):
        A = random_poset(rng.randint(1, 3))
        B = random_poset(rng.randint(1, 3))
        X = random_poset(rng.randint(1, 4), bottom=True)
        AX, BX = product(A, X), product(B, X)
        u = random_monotone_map(AX, BX)
        mu = {a: lfp(X, lambda x: u[(a, x)][1]) for a in A.elems}
        # least prefixed point
        for a in A.elems:
            pre = [x for x in X.elems if X.le(u[(a, x)][1], x)]
            ok_lpp &= all(X.le(mu[a], x) for x in pre)
        tr_cart = {a: u[(a, mu[a])][0] for a in A.elems}
        ok &= (trace(companion(AX, BX, u)) == companion(A, B, tr_cart))
        # dagger of a functional loop
        g = {p: u[p][1] for p in AX.elems}
        ok_dag &= (dagger(A, X, companion(AX, X, g)) == companion(A, X, mu))
        # dual: conjoints and greatest fixed points
        Xt = random_poset(rng.randint(1, 4), top=True)
        AXt, BXt = product(A, Xt), product(B, Xt)
        w = random_monotone_map(BXt, AXt)  # conjoint is A x Xt -|-> B x Xt
        nu = {b: gfp(Xt, lambda x: w[(b, x)][1]) for b in B.elems}
        tr2 = {b: w[(b, nu[b])][0] for b in B.elems}
        ok_dual &= (trace(conjoint(BXt, AXt, w)) == conjoint(B, A, tr2))
    report("least fixed point is the least prefixed point (finite posets with bottom)", ok_lpp)
    report("MAIN THEOREM: Tr(companion of u) = companion of the lfp-trace of u", ok)
    report("dagger of a functional loop = companion of the parametrized lfp", ok_dag)
    report("dual: Tr(conjoint of w) = conjoint of the gfp-trace of w", ok_dual)


def test_lfp_conway():
    ok_din = ok_bek = ok_diag = True
    for _ in range(TRIALS):
        A = random_poset(rng.randint(1, 3))
        X = random_poset(rng.randint(1, 3), bottom=True)
        Y = random_poset(rng.randint(1, 3), bottom=True)
        AX = product(A, X)
        f = random_monotone_map(AX, Y)
        g = random_monotone_map(Y, X)
        for a in A.elems:
            lhs = lfp(X, lambda x: g[f[(a, x)]])
            rhs = g[lfp(Y, lambda y: f[(a, g[y])])]
            ok_din &= (lhs == rhs)
        XY = product(X, Y)
        AXY = product(A, XY)
        F = random_monotone_map(AXY, X)
        G = random_monotone_map(AXY, Y)
        for a in A.elems:
            both = lfp(XY, lambda p: (F[(a, p)], G[(a, p)]))
            gd = {x: lfp(Y, lambda y: G[(a, (x, y))]) for x in X.elems}
            xs = lfp(X, lambda x: F[(a, (x, gd[x]))])
            ok_bek &= (both == (xs, gd[xs]))
        XX = product(X, X)
        H = random_monotone_map(product(A, XX), X)
        for a in A.elems:
            inner = {x: lfp(X, lambda y: H[(a, (x, y))]) for x in X.elems}
            ok_diag &= (lfp(X, lambda x: inner[x]) == lfp(X, lambda x: H[(a, (x, x))]))
    report("lfp: dinaturality (rolling rule)", ok_din)
    report("lfp: Bekic property", ok_bek)
    report("lfp: diagonal property", ok_diag)


# ---------------------------------------------------------------------------
# 4. Hasegawa's operator (ddagger): greatest invariant upper set
# ---------------------------------------------------------------------------
def image(d, S):
    return frozenset(y for (x, y) in d if x in S)


def nu_rel(X, e):
    """largest S with S = e[S] (S is automatically an upper set)"""
    S = frozenset(X.elems)
    while image(e, S) != S:
        S = image(e, S) & S if not image(e, S) <= S else image(e, S)
    return S


def nu_rel_bruteforce(X, e):
    best = frozenset()
    for S in X.upper_sets():
        if image(e, S) == S:
            best = best | S
    return best


def ddagger(A, X, d):
    res = set()
    for a in A.elems:
        da = frozenset((x, y) for ((a2, x), y) in d if a2 == a)
        for x in nu_rel(X, da):
            res.add((a, x))
    return frozenset(res)


def test_ddagger():
    ok_nu = ok_formula = ok_fix = ok_din = ok_incl = ok_fun = ok_mono = True
    strict = 0
    for _ in range(TRIALS):
        A = random_poset(rng.randint(1, 3))
        X = random_poset(rng.randint(1, 4))
        AX = product(A, X)
        d = random_mrel(AX, X, 0.3)
        dd = ddagger(A, X, d)
        ok_mono &= is_monotone_rel(A, X, dd)
        for a in A.elems:
            da = frozenset((x, y) for ((a2, x), y) in d if a2 == a)
            ok_nu &= (nu_rel(X, da) == nu_rel_bruteforce(X, da))
        # fixed-point equation for ALL d
        fixrhs = frozenset((a, x) for (a, x1) in dd for ((a2, x2), x) in d if (a2, x2) == (a, x1))
        ok_fix &= (dd == fixrhs)
        # comparison with the dagger
        dg = dagger(A, X, d)
        ok_incl &= (dg <= dd)
        if dg != dd:
            strict += 1
        # dinaturality: d1 : A x X -> Y, e : Y -> X  (all monotone relations)
        Y = random_poset(rng.randint(1, 3))
        d1 = random_mrel(AX, Y, 0.3)
        e = random_mrel(Y, X, 0.3)
        lhs = ddagger(A, X, comp(d1, e))
        rhs = comp(ddagger(A, Y, comp(tensor(ident(A), e), d1)), e)
        ok_din &= (lhs == rhs)
        # Hasegawa's formula through the upper-set functor U (small cases only)
        if len(X.elems) <= 3:
            ups = sorted(X.upper_sets(), key=lambda s: (len(s), sorted(map(str, s))))
            UX = Poset(ups, lambda S, T: S >= T)  # reverse inclusion
            AUX = product(A, UX)
            m = {}
            for a in A.elems:
                da = frozenset((x, y) for ((a2, x), y) in d if a2 == a)
                for S in ups:
                    m[(a, S)] = image(da, S)
            big = companion(AUX, product(UX, UX), {p: (m[p], m[p]) for p in AUX.elems})
            eps = frozenset((S, x) for S in ups for x in S)
            ok_formula &= (comp(trace(big), eps) == dd)
        # functional loops on posets with bottom: dagger = ddagger = companion of lfp
        Xb = random_poset(rng.randint(1, 4), bottom=True)
        g = random_monotone_map(product(A, Xb), Xb)
        gc = companion(product(A, Xb), Xb, g)
        mu = {a: lfp(Xb, lambda x: g[(a, x)]) for a in A.elems}
        ok_fun &= (ddagger(A, Xb, gc) == companion(A, Xb, mu) == dagger(A, Xb, gc))
    report("ddagger: iteration computes the largest invariant upper set", ok_nu)
    report("ddagger is a monotone relation", ok_mono)
    report("ddagger = Hasegawa's formula Tr^{UX}(J(theta;Ud;Delta));eps", ok_formula)
    report("ddagger: fixed-point equation for ALL monotone relations", ok_fix)
    report("ddagger: dinaturality for ALL monotone relations", ok_din)
    report("dagger is included in ddagger", ok_incl, "strict in %d of %d trials" % (strict, TRIALS))
    report("functional loops with bottom: dagger = ddagger = companion of lfp", ok_fun)
    # Hasegawa's Example 7.2.8 (failure of the diagonal property), in Rel = discrete posets
    Bo = Poset(['t', 'f'], lambda x, y: x == y)
    BB = product(Bo, Bo)
    R = frozenset({(('t', 'f'), 'f'), (('f', 't'), 't')})
    Rd = ddagger(Bo, Bo, R)
    ex1 = (Rd == frozenset({('t', 'f'), ('f', 't')}))
    Rdd = nu_rel(Bo, Rd)
    diag = frozenset((x, y) for ((x1, x2), y) in R for x in [x1] if x1 == x2)
    ex2 = (Rdd == frozenset({'t', 'f'})) and (nu_rel(Bo, diag) == frozenset())
    report("Hasegawa's Example 7.2.8: R^ddagger and failure of the diagonal property", ex1 and ex2)
    # ddagger is not natural in A for relations: swap example
    X2 = Poset([1, 2], lambda x, y: x == y)
    A2 = Poset([1, 2], lambda x, y: x == y)
    d = frozenset({((1, 1), 2), ((2, 2), 1)})
    v = frozenset({((), 1), ((), 2)})
    lhs = ddagger(ONE, X2, comp(tensor(v, ident(X2)), d))
    rhs = comp(v, ddagger(A2, X2, d))
    report("ddagger is NOT natural in A for relations (two-point example)",
           lhs == frozenset({((), 1), ((), 2)}) and rhs == frozenset())


# ---------------------------------------------------------------------------
# 5. Kleene iteration for loops
# ---------------------------------------------------------------------------
def Phi(X, H, S):
    """Phi(S) = union over x in S of H(x) cap up(x)"""
    res = set()
    for x in S:
        res |= {y for y in H[x] if X.le(x, y)}
    return frozenset(res)


def kleene_upper(X, H):
    seq = [frozenset(X.elems)]
    while True:
        nxt = Phi(X, H, seq[-1])
        if nxt == seq[-1]:
            return seq
        seq.append(nxt)


def Phi_antichain(X, h, R):
    """corrected antichain formula: Min of the union over r in R of (up h(r)) cap up(r)"""
    res = set()
    for r in R:
        res |= {y for y in X.up(h[r]) if X.le(r, y)}
    return X.minimal(res)


def Psi_literal(X, h, R):
    """literal formula of Censi, Def. 22: Min of the union over r in R of h(r) cap up(r)"""
    res = set()
    for r in R:
        res |= {y for y in h[r] if X.le(r, y)}
    return X.minimal(res)


def test_kleene():
    ok_gfp = ok_chain = ok_anti = ok_fixed = ok_pref = ok_e = True
    literal_wrong = literal_nonmono = 0
    for _ in range(TRIALS):
        X = random_poset(rng.randint(1, 5), bottom=True)
        d = random_mrel(X, X, 0.3)  # the relation d_a for a fixed functionality a
        H = hat(X, X, d)
        E = frozenset(x for x in X.elems if x in H[x])
        T = X.up(E)
        seq = kleene_upper(X, H)
        ok_gfp &= (seq[-1] == T)
        ok_fixed &= (Phi(X, H, T) == T)
        # every post-fixed upper set is contained in T (largest fixed point)
        for S in X.upper_sets():
            if S <= Phi(X, H, S):
                ok_gfp &= (S <= T)
        # n-step characterization
        def nstep(x, n):
            if n == 0:
                return True
            return any(X.le(y, x) and x in H[y] and nstep(y, n - 1) for y in X.elems)
        for n, S in enumerate(seq[:4]):
            ok_chain &= (S == frozenset(x for x in X.elems if nstep(x, n)))
        # iteration with e = d cap (<=)
        e = frozenset((x, y) for (x, y) in d if X.le(x, y))
        ok_e &= is_monotone_rel(X, X, e)
        ok_e &= all(image(e, S) == Phi(X, H, S) for S in X.upper_sets())
        ok_e &= (nu_rel(X, e) == T)
        # antichains
        h = {x: X.minimal(H[x]) for x in X.elems}
        R = frozenset({X.bottom()})
        S = frozenset(X.elems)
        for _i in range(len(X.elems) + 2):
            ok_anti &= (X.up(R) == S and X.minimal(S) == R)
            R, S = Phi_antichain(X, h, R), Phi(X, H, S)
        ok_anti &= (R == X.minimal(T))
        # prefixed antichains (in the antichain order) are the antichains inside E
        anti = [frozenset(c) for k in range(len(X.elems) + 1)
                for c in itertools.combinations(X.elems, k)
                if all(not (X.le(p, q) and p != q) for p in c for q in c)]
        for Rr in anti:
            prefixed = X.up(Phi_antichain(X, h, Rr)) >= X.up(Rr)
            ok_pref &= (prefixed == (Rr <= E))
        # literal formula
        R = frozenset({X.bottom()})
        for _i in range(len(X.elems) + 2):
            R = Psi_literal(X, h, R)
        if R != X.minimal(T):
            literal_wrong += 1
        for R1 in anti:
            for R2 in anti:
                if X.up(R1) >= X.up(R2):
                    if not (X.up(Psi_literal(X, h, R1)) >= X.up(Psi_literal(X, h, R2))):
                        literal_nonmono += 1
                        break
            else:
                continue
            break
    report("Kleene on upper sets: limit = largest fixed point = up-closure of exact loop values", ok_gfp)
    report("up-closure of the exact loop values is a fixed point of Phi", ok_fixed)
    report("S_n = set of n-step feasible requirements", ok_chain)
    report("Phi(S) = e[S] with e = d cap (<=), and the limit is the largest e-invariant upper set", ok_e)
    report("corrected antichain iteration = Min of the upper-set iteration", ok_anti)
    report("prefixed antichains = antichains of exact loop values", ok_pref)
    report("literal antichain formula is NOT monotone in some random example",
           literal_nonmono > 0, "%d of %d" % (literal_nonmono, TRIALS))


def test_literal_lfp():
    """the literal map of Censi, Def. 22, is not monotone, but its least fixed point (and its least
    prefixed point) in the antichain order still is Min of the exact loop values"""
    ok_fix = ok_pre = True
    for _ in range(TRIALS):
        X = random_poset(rng.randint(1, 5), bottom=True)
        d = random_mrel(X, X, 0.3)
        H = hat(X, X, d)
        h = {x: X.minimal(H[x]) for x in X.elems}
        E = frozenset(x for x in X.elems if x in H[x])
        target = X.minimal(E)
        anti = [frozenset(c) for k in range(len(X.elems) + 1)
                for c in itertools.combinations(X.elems, k)
                if all(not (X.le(p, q) and p != q) for p in c for q in c)]
        fixed = [R for R in anti if Psi_literal(X, h, R) == R]
        pre = [R for R in anti if X.up(Psi_literal(X, h, R)) >= X.up(R)]
        ok_fix &= (target in fixed and all(X.up(target) >= X.up(R) for R in fixed))
        ok_pre &= (target in pre and all(X.up(target) >= X.up(R) for R in pre))
    report("literal antichain map: least fixed point = Min of exact loop values", ok_fix)
    report("literal antichain map: least prefixed point = Min of exact loop values", ok_pre)


def test_square_counterexample():
    """the four-element counterexample of the report"""
    els = [(0, 0), (1, 0), (0, 1), (1, 1)]
    X = Poset(els, lambda x, y: x[0] <= y[0] and x[1] <= y[1])
    bot, a, b, c = els
    h = {bot: frozenset({a, b}), a: frozenset({b}), b: frozenset({a}), c: frozenset({c})}
    H = {x: X.up(h[x]) for x in els}
    mono = all(H[x] >= H[y] for x in els for y in els if X.le(x, y))
    E = frozenset(x for x in els if x in H[x])
    lit = [frozenset({bot})]
    cor = [frozenset({bot})]
    for _ in range(4):
        lit.append(Psi_literal(X, h, lit[-1]))
        cor.append(Phi_antichain(X, h, cor[-1]))
    ok = (mono and E == frozenset({c})
          and lit[1] == frozenset({a, b}) and lit[2] == frozenset() and lit[-1] == frozenset()
          and cor[1] == frozenset({a, b}) and cor[2] == frozenset({c}) and cor[-1] == frozenset({c}))
    # non-monotonicity of the literal map: {a,b} <= {c} but Psi{a,b} = {} is not <= Psi{c} = {c}
    ok &= (Psi_literal(X, h, frozenset({a, b})) == frozenset()
           and Psi_literal(X, h, frozenset({c})) == frozenset({c}))
    report("four-element counterexample to the literal antichain formula", ok)


def test_censi_example():
    """x + y >= ceil(sqrt x) + ceil(sqrt y) + c on N x N (truncated grid)"""
    N = 14
    els = [(x, y) for x in range(N + 1) for y in range(N + 1)]
    X = Poset(els, lambda p, q: p[0] <= q[0] and p[1] <= q[1])

    def cs(n):
        r = math.isqrt(n)
        return r if r * r == n else r + 1

    out = {}
    for c in range(0, 5):
        H = {p: frozenset(q for q in els if q[0] + q[1] >= cs(p[0]) + cs(p[1]) + c) for p in els}
        h = {p: X.minimal(H[p]) for p in els}
        truth = X.minimal(p for p in els if p[0] + p[1] >= cs(p[0]) + cs(p[1]) + c)
        seq = [frozenset({(0, 0)})]
        while True:
            nxt = Phi_antichain(X, h, seq[-1])
            if nxt == seq[-1]:
                break
            seq.append(nxt)
        seq_lit = [frozenset({(0, 0)})]
        while True:
            nxt = Psi_literal(X, h, seq_lit[-1])
            if nxt == seq_lit[-1]:
                break
            seq_lit.append(nxt)
        out[c] = (seq, seq_lit, truth)
        print("   c = %d: %d iterations to the fixed point; limit = %s" % (c, len(seq) - 1, sorted(seq[-1])))
        if c in (1, 2):
            for i, R in enumerate(seq):
                print("        R_%d = %s" % (i, sorted(R)))
    ok = all(out[c][0][-1] == out[c][2] for c in out)
    ok_lit = all(out[c][1] == out[c][0] for c in out)
    expected = {
        0: {(0, 0)},
        1: {(0, 3), (3, 0)},
        2: {(0, 4), (3, 3), (4, 0)},
        3: {(0, 6), (3, 4), (4, 3), (6, 0)},
        4: {(0, 7), (3, 6), (4, 4), (6, 3), (7, 0)},
    }
    ok_vals = all(out[c][2] == frozenset(expected[c]) for c in out)
    report("Censi's example on N x N: Kleene limit = brute-force minimal solutions", ok)
    report("Censi's example: literal and corrected formulas give the same sequences here", ok_lit)
    report("Censi's example: h(0..4) as stated in the report", ok_vals)
    # the paper's claim h(1) = {(0,1),(1,0)} is not feasible
    report("Censi's example: <0,1> is NOT a solution for c = 1",
           not (0 + 1 >= cs(0) + cs(1) + 1))
    s1 = out[1][0]
    s2 = out[2][0]
    ok_seq = (len(s1) == 6 and s1[5] == frozenset({(0, 3), (3, 0)})
              and s1[4] == frozenset({(0, 3), (2, 2), (3, 0)})
              and len(s2) == 5
              and s2[2] == frozenset({(0, 4), (1, 3), (2, 2), (3, 1), (4, 0)})
              and s2[3] == frozenset({(0, 4), (2, 3), (3, 2), (4, 0)}))
    report("Censi's example: the sequences for c = 1 and c = 2 printed in the report", ok_seq)


# ---------------------------------------------------------------------------
# 6. uniformity: companions are lax, conjoints are oplax, left adjoints are strict
# ---------------------------------------------------------------------------
def has_right_adjoint(X, Y, h):
    for y in Y.elems:
        below = [x for x in X.elems if Y.le(h[x], y)]
        if not any(all(X.le(z, x) for z in below) for x in below):
            return False
    return True


def all_monotone_maps(P, Q):
    res = []
    for vals in itertools.product(Q.elems, repeat=len(P.elems)):
        g = dict(zip(P.elems, vals))
        if all(Q.le(g[x], g[y]) for x in P.elems for y in P.elems if P.le(x, y)):
            res.append(g)
    return res


def all_monotone_rels(P, Q):
    pairs = [(p, q) for p in P.elems for q in Q.elems]
    res = set()
    for k in range(len(pairs) + 1):
        for c in itertools.combinations(pairs, k):
            res.add(close(P, Q, c))
    return res


def test_lax_uniformity():
    ok = ok_op = True
    checked = checked_op = 0
    for _ in range(TRIALS * 3):
        A = random_poset(rng.randint(1, 2))
        B = random_poset(rng.randint(1, 2))
        X = random_poset(rng.randint(1, 3))
        Y = random_poset(rng.randint(1, 3))
        hm = random_monotone_map(X, Y)
        hc = companion(X, Y, hm)
        v = random_mrel(product(A, Y), product(B, Y), 0.3)
        u = random_mrel(product(A, X), product(B, X), 0.15)
        if comp(u, tensor(ident(B), hc)) <= comp(tensor(ident(A), hc), v):
            checked += 1
            ok &= (trace(u) <= trace(v))
        km = random_monotone_map(Y, X)
        kc = conjoint(Y, X, km)  # X -|-> Y
        v2 = random_mrel(product(A, Y), product(B, Y), 0.15)
        u2 = random_mrel(product(A, X), product(B, X), 0.3)
        if comp(tensor(ident(A), kc), v2) <= comp(u2, tensor(ident(B), kc)):
            checked_op += 1
            ok_op &= (trace(v2) <= trace(u2))
    report("lax uniformity: u;(id x h_*) <= (id x h_*);v implies Tr(u) <= Tr(v)", ok,
           "%d instances" % checked)
    report("oplax uniformity for conjoints: (id x k^*);v <= u;(id x k^*) implies Tr(v) <= Tr(u)", ok_op,
           "%d instances" % checked_op)


def test_strict_maps_exhaustive():
    """A = B = 1: all commuting squares u;h_* = h_*;v over a few small posets"""
    chain2 = Poset([0, 1], lambda x, y: x <= y)
    chain3 = Poset([0, 1, 2], lambda x, y: x <= y)
    anti2 = Poset(['p', 'q'], lambda x, y: x == y)
    vee = Poset(['b', 'l', 'r'], lambda x, y: x == y or x == 'b')
    posets = [ONE, chain2, chain3, anti2, vee]
    ok_adj = True
    squares = 0
    nonstrict_found = 0
    for X in posets:
        relsX = all_monotone_rels(X, X)
        for Y in posets:
            relsY = all_monotone_rels(Y, Y)
            for h in all_monotone_maps(X, Y):
                hc = companion(X, Y, h)
                adj = has_right_adjoint(X, Y, h)
                bad = False
                left = {}
                for u in relsX:
                    left.setdefault(comp(u, hc), []).append(u)
                for v in relsY:
                    for u in left.get(comp(hc, v), ()):
                        squares += 1
                        tu = any(x == y for (x, y) in u)
                        tv = any(x == y for (x, y) in v)
                        if tu != tv:
                            bad = True
                if adj:
                    ok_adj &= (not bad)
                elif bad:
                    nonstrict_found += 1
    report("companions of left adjoints are strict (exhaustive, A = B = 1)", ok_adj, "%d squares" % squares)
    report("some companion of a map without right adjoint is not strict", nonstrict_found > 0,
           "%d such maps" % nonstrict_found)
    # the example of the report: Y = {b < t}, h = constant t, u empty, v = {(b,b),(b,t)}
    hc = companion(ONE, chain2, {(): 1})
    u = frozenset()
    v = frozenset({(0, 0), (0, 1)})
    ok = is_monotone_rel(chain2, chain2, v) and comp(u, hc) == comp(hc, v) and trace_endo(v) and not trace_endo(u)
    report("example: a constant map at a non-least element is not strict", ok)


def trace_endo(e):
    return any(x == y for (x, y) in e)


# ---------------------------------------------------------------------------
# 7. truncations of the infinite counterexamples
# ---------------------------------------------------------------------------
def test_tree_example(N=7):
    """bottom, top x, and for n = 1..N a chain y^n_n < ... < y^n_1 < x.
    H(y^n_{k+1}) = up(y^n_k), H(y^n_1) = {x}, H(x) = {}, H(bottom) = everything but bottom."""
    els = ['bot', 'x'] + [(n, k) for n in range(1, N + 1) for k in range(1, n + 1)]

    def leq(p, q):
        if p == q or p == 'bot' or q == 'x':
            return True
        if p == 'x' or q == 'bot':
            return False
        return p[0] == q[0] and p[1] >= q[1]  # larger k is lower

    X = Poset(els, leq)
    H = {}
    H['bot'] = frozenset(e for e in els if e != 'bot')
    H['x'] = frozenset()
    for n in range(1, N + 1):
        H[(n, 1)] = frozenset({'x'})
        for k in range(2, n + 1):
            H[(n, k)] = X.up([(n, k - 1)])
    mono = all(H[p] >= H[q] for p in els for q in els if X.le(p, q))
    upper = all(X.up(H[p]) == H[p] for p in els)
    E = [p for p in els if p in H[p]]
    seq = kleene_upper(X, H)
    # x survives exactly N + 1 applications of Phi
    first_without_x = next(i for i, S in enumerate(seq) if 'x' not in S)
    ok = mono and upper and E == [] and seq[-1] == frozenset() and first_without_x == N + 2
    report("tree example (truncated to %d branches): x survives %d steps, although nothing is feasible"
           % (N, N + 1), ok)


def test_scott_example(K=40):
    """R = {bot} + {r_m : m in N} + {x};  F = N + {inf}.
    H(n, r_m) = {r_m, x} if m >= n (n finite) else {};  H(n, x) = {};
    H(n, bot) = {r_m : m >= n} + {x} for n finite, H(inf, bot) = {x}.
    Sets are represented by membership predicates; all checks are on the window m, n < K."""
    INF = 'inf'
    pts = ['bot', 'x'] + [('r', m) for m in range(K)]
    funs = list(range(K)) + [INF]

    def leqR(p, q):
        return p == q or p == 'bot' or q == 'x'

    def leqF(n, n2):
        return n == n2 or n2 == INF or (n != INF and n2 != INF and n <= n2)

    def inH(n, r, y):
        """y in H(n, r)"""
        if r == 'x':
            return False
        if r == 'bot':
            if y == 'x':
                return True
            return y != 'bot' and n != INF and y[1] >= n
        # r = r_m
        if n == INF or r[1] < n:
            return False
        return y == r or y == 'x'

    upper = all((not inH(n, r, y)) or inH(n, r, y2) for n in funs for r in pts for y in pts for y2 in pts
                if leqR(y, y2))
    mono = all((not inH(n2, r2, y)) or inH(n, r, y) for n in funs for n2 in funs for r in pts for r2 in pts
               for y in pts if leqF(n, n2) and leqR(r, r2))
    # continuity in n at infinity: y in H(inf, r) iff y in H(n, r) for all finite n (window)
    # (finite n range over 0..K, one more than the window of the points r_m, m < K)
    cont = all(inH(INF, r, y) == all(inH(n, r, y) for n in range(K + 1)) for r in pts for y in pts)

    def inT(n, y):
        """y in T_n = up-closure of {r : r in H(n, r)}"""
        return any(leqR(r, y) and inH(n, r, r) for r in pts)

    t_fin = all(inT(n, y) == (y == 'x' or (y != 'bot' and y[1] >= n)) for n in range(K) for y in pts)
    t_inf = not any(inT(INF, y) for y in pts)
    x_in_all = all(inT(n, 'x') for n in range(K))
    r_leaves = all(not inT(m + 1, ('r', m)) for m in range(K))
    report("example: the loop does not preserve Scott continuity (symbolic check on a window)",
           upper and mono and cont and t_fin and t_inf and x_in_all and r_leaves)


def test_rel_discrete():
    """Rel as the discrete case: graphs of functions"""
    ok_fix = ok_inv = True
    for _ in range(TRIALS):
        A = random_poset(rng.randint(1, 3), discrete=True)
        X = random_poset(rng.randint(1, 5), discrete=True)
        AX = product(A, X)
        g = {p: rng.choice(X.elems) for p in AX.elems}
        gr = companion(AX, X, g)  # the graph
        ok_fix &= (dagger(A, X, gr) == frozenset((a, x) for a in A.elems for x in X.elems if g[(a, x)] == x))
        # ddagger = points lying on a cycle of g(a,-)
        dd = ddagger(A, X, gr)
        for a in A.elems:
            per = set()
            for x in X.elems:
                y = x
                for _i in range(len(X.elems)):
                    y = g[(a, y)]
                    if y == x:
                        per.add(x)
            ok_inv &= (frozenset(x for (a2, x) in dd if a2 == a) == frozenset(per))
    report("Rel: dagger of a graph = set of all fixed points", ok_fix)
    report("Rel: ddagger of a graph = set of all periodic points", ok_inv)


def test_rel_sum():
    """the trace of (Rel, +): Tr(R) = R_AB + R_AX ; R_XX^* ; R_XB, and the induced Conway operator"""
    ok = True
    for _ in range(TRIALS):
        nA, nX = rng.randint(1, 3), rng.randint(1, 4)
        Aels, Xels = list(range(nA)), list(range(nX))
        RA = frozenset((a, x) for a in Aels for x in Xels if rng.random() < 0.3)
        RX = frozenset((x, y) for x in Xels for y in Xels if rng.random() < 0.3)
        star = frozenset((x, x) for x in Xels)
        while True:
            nxt = star | comp(star, RX)
            if nxt == star:
                break
            star = nxt
        dag = comp(RA, star)
        # least solution of S = RA + S;RX
        S = frozenset()
        while True:
            nxt = RA | comp(S, RX)
            if nxt == S:
                break
            S = nxt
        ok &= (S == dag)
        # trace formula applied to R ; Delta, with blocks AX_out = RA, A->loop = RA, X->out = RX, X->loop = RX
        tr = RA | comp(comp(RA, star), RX)
        ok &= (tr == dag)
    report("(Rel,+): dagger = R_A ; rtc(R_X) = least solution of S = R_A + S ; R_X", ok)


def test_loop_is_dagger():
    """Censi's loop of a design problem with implementations = dagger of its feasibility relation"""
    ok = True
    for _ in range(TRIALS):
        F1 = random_poset(rng.randint(1, 3))
        R = random_poset(rng.randint(1, 4))
        n_impl = rng.randint(0, 6)
        impl = [(rng.choice(F1.elems), rng.choice(R.elems), rng.choice(R.elems)) for _i in range(n_impl)]
        # (exec1, exec2, eval)
        FR = product(F1, R)
        d = frozenset(((f1, f2), r) for f1 in F1.elems for f2 in R.elems for r in R.elems
                      if any(F1.le(f1, e1) and R.le(f2, e2) and R.le(ev, r) for (e1, e2, ev) in impl))
        loop = frozenset((f1, r) for f1 in F1.elems for r in R.elems
                         if any(F1.le(f1, e1) and R.le(ev, r) and R.le(ev, e2) for (e1, e2, ev) in impl))
        ok &= (dagger(F1, R, d) == loop)
    report("Censi's loop(dp) = dagger of the feasibility relation of dp", ok)


def search_literal_counterexample():
    found = 0
    for _ in range(4000):
        X = random_poset(rng.randint(3, 5), p=0.5, bottom=True)
        d = random_mrel(X, X, 0.25)
        H = hat(X, X, d)
        h = {x: X.minimal(H[x]) for x in X.elems}
        T = X.up(x for x in X.elems if x in H[x])
        R = frozenset({X.bottom()})
        for _i in range(len(X.elems) + 2):
            R = Psi_literal(X, h, R)
        if R != X.minimal(T):
            found += 1
    print("INFO  random search: literal antichain formula started at bottom gives a wrong limit in %d of 4000 examples" % found)


if __name__ == "__main__":
    print("trials per test: %d, seed: %d" % (TRIALS, SEED))
    test_trace_basics()
    test_dagger()
    test_copyable_are_companions()
    test_companion_traced()
    test_lfp_conway()
    test_ddagger()
    test_kleene()
    test_literal_lfp()
    test_square_counterexample()
    test_censi_example()
    test_lax_uniformity()
    test_strict_maps_exhaustive()
    test_tree_example()
    test_scott_example()
    test_rel_discrete()
    test_rel_sum()
    test_loop_is_dagger()
    search_literal_counterexample()
    bad = [n for (n, ok) in results if not ok]
    print()
    print("%d checks, %d failed" % (len(results), len(bad)))
    for n in bad:
        print("   FAILED: " + n)
    sys.exit(1 if bad else 0)
