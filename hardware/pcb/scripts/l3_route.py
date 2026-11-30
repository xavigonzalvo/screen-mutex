#!/usr/bin/env python3
"""Layout phase L3, step 2 (repo .venv: numpy, scipy, matplotlib): route the high-speed pairs.
    .venv/bin/python -I hardware/pcb/scripts/l3_route.py      # reads out/l3/geom.json, writes out/l3/routes.json + png

Pairs: every P/N net pair of the impedance classes TYPEC_SS / DP_100 / AUX_100 (stackup.py). Each P pad is matched
with the nearest N pad -> a PORT (midpoint, outward direction, pad pitch, which side P is on). Series parts (0 R links,
AC caps: both pads on pair nets) and the flow-through ESD (TPD4E05U06: pads 1/2 face 10/9, 4/5 face 7/6) are
PASS-THROUGH ports: the pair runs straight across them. Pull resistors / test pads are not ports (stubs later).

Router: grid 0.05 mm, layers L1 (F.Cu) and L3 (In2.Cu). A pair is routed as ONE fat centreline (half width = w + gap/2,
plus the class clearance to other nets) by A* on the free-space map of its window (scipy EDT of the obstacles: pads and
copper of other nets, NPTH, board edge band 0.3 mm, Ø7 hole keep-outs, footprint keep-outs). A via site needs the fat
radius free on both layers. Near each port the clearance relaxes to the pad clearance (breakout disc). The centreline is
then simplified (line of sight in the free map) and offset to the P and N lines (+-(w+gap)/2, mitred), which run into
their pads through short tapers. Routed copper becomes an obstacle for the next pair.
Results per pair: routed / not, P/N lengths, skew, vias, layers, polarity check (P on the same side at both ports;
a swap would need a crossover). Order: longest port distance first.
"""
import heapq
import json
import math
import os
import sys

import numpy as np
from matplotlib.path import Path as MPath
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stackup as su  # noqa: E402

OUT = os.path.join(HERE, "..", "out", "l3")
H = 0.05
LAYERS = ["F.Cu", "In2.Cu"]
EDGE = 0.30
PAD_CLEAR = 0.10
VIA = su.VIA_HS
VIA_COST = 3.0           # mm-equivalent per layer change
L3_FACTOR = 1.15         # mild preference for L1
BREAKOUT = 1.2           # mm around a port where the clearance relaxes
PAIR_CLASSES = ("TYPEC_SS", "DP_100", "AUX_100")


def load():
    with open(os.path.join(OUT, "geom.json")) as fh:
        return json.load(fh)


class Grid:
    def __init__(self, g):
        self.W, self.D, self.R = g["board"]
        self.nx, self.ny = int(round(self.W / H)) + 1, int(round(self.D / H)) + 1
        self.netidx = {}
        self.ids = {L: np.full((self.ny, self.nx), -1, dtype=np.int32) for L in LAYERS}
        xs = np.arange(self.nx) * H
        ys = np.arange(self.ny) * H
        X, Y = np.meshgrid(xs, ys)
        r, e = self.R, EDGE
        inside = (X >= e) & (X <= self.W - e) & (Y >= e) & (Y <= self.D - e)
        for cx, cy in ((r, r), (self.W - r, r), (r, self.D - r), (self.W - r, self.D - r)):
            corner = (np.abs(X - cx) <= r) & (np.abs(Y - cy) <= r) & (((X < r) | (X > self.W - r)) & ((Y < r) | (Y > self.D - r)))
            inside &= ~(corner & (np.hypot(X - cx, Y - cy) > r - e))
        for L in LAYERS:
            self.ids[L][~inside] = -2
        self.X, self.Y = X, Y
        for hx, hy in g["holes"]:
            m = np.hypot(X - hx, Y - hy) <= g["keepout_d"] / 2
            for L in LAYERS:
                self.ids[L][m] = -2

    def nid(self, net):
        if not net:
            return -3
        if net not in self.netidx:
            self.netidx[net] = len(self.netidx)
        return self.netidx[net]

    def rect(self, x0, y0, x1, y1):
        i0, i1 = max(0, int(math.floor(x0 / H))), min(self.nx - 1, int(math.ceil(x1 / H)))
        j0, j1 = max(0, int(math.floor(y0 / H))), min(self.ny - 1, int(math.ceil(y1 / H)))
        return i0, i1, j0, j1

    def fill_poly(self, poly, layer, val, grow=0.0):
        p = np.array(poly)
        i0, i1, j0, j1 = self.rect(p[:, 0].min() - grow, p[:, 1].min() - grow, p[:, 0].max() + grow, p[:, 1].max() + grow)
        if i1 < i0 or j1 < j0:
            return
        sub = np.stack([self.X[j0:j1 + 1, i0:i1 + 1].ravel(), self.Y[j0:j1 + 1, i0:i1 + 1].ravel()], 1)
        m = MPath(p).contains_points(sub, radius=2 * grow).reshape(j1 - j0 + 1, i1 - i0 + 1)
        a = self.ids[layer][j0:j1 + 1, i0:i1 + 1]
        a[m & (a != -2)] = val

    def fill_seg(self, x0, y0, x1, y1, w, layer, val):
        i0, i1, j0, j1 = self.rect(min(x0, x1) - w, min(y0, y1) - w, max(x0, x1) + w, max(y0, y1) + w)
        X, Y = self.X[j0:j1 + 1, i0:i1 + 1], self.Y[j0:j1 + 1, i0:i1 + 1]
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy
        t = np.clip(((X - x0) * dx + (Y - y0) * dy) / L2, 0, 1) if L2 > 0 else 0 * X
        d = np.hypot(X - x0 - t * dx, Y - y0 - t * dy)
        a = self.ids[layer][j0:j1 + 1, i0:i1 + 1]
        a[(d <= w / 2) & (a != -2)] = val

    def fill_disc(self, x, y, r, layer, val):
        i0, i1, j0, j1 = self.rect(x - r, y - r, x + r, y + r)
        X, Y = self.X[j0:j1 + 1, i0:i1 + 1], self.Y[j0:j1 + 1, i0:i1 + 1]
        a = self.ids[layer][j0:j1 + 1, i0:i1 + 1]
        a[(np.hypot(X - x, Y - y) <= r) & (a != -2)] = val


def build_grid(g):
    G = Grid(g)
    for p in g["pads"]:
        val = G.nid(p["net"]) if not p["npth"] else -2
        for L in LAYERS:
            if L in p["layers"] or p["drill"] > 0:
                for poly in p["poly"]:
                    G.fill_poly(poly, L, val if L in p["layers"] else -2)
    for k in g["keepouts"]:
        for L in k["layers"]:
            if L in LAYERS:
                for poly in k["poly"]:
                    G.fill_poly(poly, L, -2)
    return G


# ------------------------------------------------------------------------------------------------- pairs and ports
def pair_nets(g):
    nets = g["nets"]
    out = []
    for n, c in sorted(nets.items()):
        if c not in PAIR_CLASSES:
            continue
        for sp, sn in (("_P", "_N"), ("_P_SW", "_N_SW")):
            if n.endswith(sp) and n[: -len(sp)] + sn in nets:
                out.append((n, n[: -len(sp)] + sn, c))
    return out


def pads_by_net(g):
    d = {}
    for p in g["pads"]:
        if p["net"]:
            d.setdefault(p["net"], []).append(p)
    return d


def pad_axis(p):
    pts = np.array(p["poly"][0])
    w, h = np.ptp(pts[:, 0]), np.ptp(pts[:, 1])
    return (0.0, 1.0) if h > w else (1.0, 0.0)


def is_series(p, byref, pairset):
    pads = byref[p["ref"]]
    return len(pads) == 2 and all(q["net"] in pairset for q in pads)


def ports_of(pn, nn, g, byref, pairset, bynet):
    """ports of one pair: list of dict(x, y, dir, pitch, pside, ref, kind, pads)"""
    P, N = bynet.get(pn, []), bynet.get(nn, [])
    ports = []
    used = set()
    for p in P:
        if p["ref"].startswith(("TP",)) or (p["ref"][0] in "RC" and not is_series(p, byref, pairset)):
            continue
        cands = [q for q in N if id(q) not in used and math.hypot(q["x"] - p["x"], q["y"] - p["y"]) < 1.6
                 and not (q["ref"][0] in "RC" and not is_series(q, byref, pairset))]
        if not cands:
            continue
        q = min(cands, key=lambda q: math.hypot(q["x"] - p["x"], q["y"] - p["y"]))
        used.add(id(q))
        mx, my = (p["x"] + q["x"]) / 2, (p["y"] + q["y"]) / 2
        ax = pad_axis(p)
        if p["ref"] == "J4":           # DP out: enter the tails from the north (owner L3: mirrored bundle otherwise)
            d = (0.0, 1.0)
        elif p["ref"] in ("J2", "J3") and p["num"].startswith("B"):
            # USB-C rear row: cannot pass between the front-row pads (0.2 gaps); leave toward the connector face and
            # drop to L3 right behind the pads
            d = (0.0, 1.0)
        elif p["ref"] == q["ref"] and p["ref"][0] != "R" and p["ref"][0] != "C":
            cx, cy = p["fp_x"], p["fp_y"]
            s = 1.0 if (mx - cx) * ax[0] + (my - cy) * ax[1] >= 0 else -1.0
            d = (ax[0] * s, ax[1] * s)
        else:      # series 2-pin parts: outward = from the part's other pad to this pad
            o = [r for r in byref[p["ref"]] if r is not p][0]
            v = (p["x"] - o["x"], p["y"] - o["y"])
            n = math.hypot(*v) or 1.0
            d = (v[0] / n, v[1] / n)
        cross = d[0] * (p["y"] - my) - d[1] * (p["x"] - mx)
        ports.append(dict(x=mx, y=my, dir=d, pitch=math.hypot(q["x"] - p["x"], q["y"] - p["y"]), pside=1 if cross > 0 else -1,
                          ref=p["ref"], kind="esd" if p["ref"].startswith("D") else ("series" if p["ref"][0] in "RC" else "end"),
                          pads=[p, q], layers=[L for L in LAYERS if L in p["layers"]]))
    return ports


def segments(ports):
    """chain the ports: ESD port pairs are fixed pass-throughs; series parts appear in two different nets' pairs
    so within one pair net each port is an end; connect ends nearest-neighbour along the chain."""
    esd = {}
    for pt in ports:
        if pt["kind"] == "esd":
            esd.setdefault(pt["ref"], []).append(pt)
    ends = [pt for pt in ports if pt["kind"] != "esd"]
    segs, fixed = [], []
    for ref, two in esd.items():
        if len(two) == 2:
            fixed.append((two[0], two[1]))
            ends += two
    # greedy chain: start at an 'end' port that is not ESD, connect to nearest unconnected port that is not its ESD twin
    if len(ends) < 2:
        return segs, fixed
    twin = {}
    for a, b in fixed:
        twin[id(a)], twin[id(b)] = b, a
    start = next((pt for pt in ends if pt["kind"] != "esd"), ends[0])
    seen = {id(start)}
    cur = start
    while len(seen) < len(ends):
        cand = [pt for pt in ends if id(pt) not in seen]
        nxt = min(cand, key=lambda pt: math.hypot(pt["x"] - cur["x"], pt["y"] - cur["y"]))
        segs.append((cur, nxt))
        seen.add(id(nxt))
        if id(nxt) in twin and id(twin[id(nxt)]) not in seen:
            cur = twin[id(nxt)]
            seen.add(id(cur))
        else:
            cur = nxt
    return segs, fixed


# ------------------------------------------------------------------------------------------------- routing
def free_maps(G, own, R, win):
    i0, i1, j0, j1 = win
    out = {}
    for L in LAYERS:
        a = G.ids[L][j0:j1 + 1, i0:i1 + 1]
        obs = (a != -1) & ~np.isin(a, own)
        dist = ndimage.distance_transform_edt(~obs) * H
        out[L] = dist
    return out


def astar(dist, R, Rb, start, goal, win, ports_xy, slay, glay):
    i0, i1, j0, j1 = win
    ny, nx = j1 - j0 + 1, i1 - i0 + 1
    Ls = list(dist.keys())
    xs = (np.arange(nx) + i0) * H
    ys = (np.arange(ny) + j0) * H
    X, Y = np.meshgrid(xs, ys)
    near = np.zeros((ny, nx), bool)
    for (px, py) in ports_xy:
        near |= np.hypot(X - px, Y - py) <= BREAKOUT
    free = {L: (dist[L] >= np.where(near, Rb, R) + H / 2) for L in Ls}
    via_ok = free[Ls[0]] & free[Ls[1]] & (dist[Ls[0]] >= max(R, VIA[0] / 2 + 0.2)) & (dist[Ls[1]] >= max(R, VIA[0] / 2 + 0.2))
    def cell(x, y):
        return int(round(y / H)) - j0, int(round(x / H)) - i0
    s, t = cell(*start), cell(*goal)
    for L in Ls:
        for (cj, ci) in (s, t):
            if 0 <= cj < ny and 0 <= ci < nx:
                free[L][max(0, cj - 2):cj + 3, max(0, ci - 2):ci + 3] = True
    moves = [(0, 1, 1.0), (1, 0, 1.0), (0, -1, 1.0), (-1, 0, 1.0), (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]
    INF = 1e18
    best = {}
    tl = [li for li, L in enumerate(Ls) if L in glay] or [0]
    sl = [li for li, L in enumerate(Ls) if L in slay] or [0]
    h0 = lambda j, i: math.hypot(j - t[0], i - t[1]) * H
    pq = []
    for li in sl:
        best[(s[0], s[1], li)] = 0.0
        heapq.heappush(pq, (h0(*s), 0.0, s[0], s[1], li, -1))
    parent = {}
    goalnode = None
    while pq:
        f, gcost, j, i, li, md = heapq.heappop(pq)
        if gcost > best.get((j, i, li), INF) + 1e-9:
            continue
        if (j, i) == t and li in tl:
            goalnode = (j, i, li)
            break
        fac = L3_FACTOR if Ls[li] == "In2.Cu" else 1.0
        for k, (dj, di, c) in enumerate(moves):
            nj, ni = j + dj, i + di
            if not (0 <= nj < ny and 0 <= ni < nx) or not free[Ls[li]][nj, ni]:
                continue
            ng = gcost + c * H * fac + (0.02 if md not in (-1, k) else 0.0)
            key = (nj, ni, li)
            if ng < best.get(key, INF):
                best[key] = ng
                parent[key] = (j, i, li)
                heapq.heappush(pq, (ng + h0(nj, ni), ng, nj, ni, li, k))
        if via_ok[j, i]:
            for lo in range(len(Ls)):
                if lo != li:
                    key = (j, i, lo)
                    ng = gcost + VIA_COST
                    if ng < best.get(key, INF):
                        best[key] = ng
                        parent[key] = (j, i, li)
                        heapq.heappush(pq, (ng + h0(j, i), ng, j, i, lo, -1))
    if goalnode is None:
        return None, free
    path = [goalnode]
    while path[-1] in parent:
        path.append(parent[path[-1]])
    path.reverse()
    return [((i + i0) * H, (j + j0) * H, Ls[li]) for (j, i, li) in path], free


def simplify(path, free, win):
    """split per layer, then line-of-sight shortcutting inside the free map of that layer"""
    i0, i1, j0, j1 = win
    out = []
    runs = []
    for p in path:
        if runs and runs[-1][0] == p[2]:
            runs[-1][1].append((p[0], p[1]))
        else:
            runs.append([p[2], [(p[0], p[1])]])
    for L, pts in runs:
        F = free[L]
        def los(a, b):
            n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / (H / 2)))
            for k in range(n + 1):
                x = a[0] + (b[0] - a[0]) * k / n
                y = a[1] + (b[1] - a[1]) * k / n
                j, i = int(round(y / H)) - j0, int(round(x / H)) - i0
                if not (0 <= j < F.shape[0] and 0 <= i < F.shape[1]) or not F[j, i]:
                    return False
            return True
        keep = [pts[0]]
        k = 0
        while k < len(pts) - 1:
            m = len(pts) - 1
            while m > k + 1 and not los(pts[k], pts[m]):
                m -= 1
            keep.append(pts[m])
            k = m
        out.append((L, keep))
    return out


def offset_poly(pts, o):
    """parallel offset of a polyline (left = +o), mitred joins"""
    if len(pts) < 2:
        return pts
    res = []
    for k in range(len(pts)):
        if k == 0:
            d = np.subtract(pts[1], pts[0])
            n = np.array([-d[1], d[0]]) / (np.hypot(*d) or 1)
            res.append(tuple(np.add(pts[0], n * o)))
        elif k == len(pts) - 1:
            d = np.subtract(pts[-1], pts[-2])
            n = np.array([-d[1], d[0]]) / (np.hypot(*d) or 1)
            res.append(tuple(np.add(pts[-1], n * o)))
        else:
            d1 = np.subtract(pts[k], pts[k - 1]); d1 = d1 / (np.hypot(*d1) or 1)
            d2 = np.subtract(pts[k + 1], pts[k]); d2 = d2 / (np.hypot(*d2) or 1)
            n1 = np.array([-d1[1], d1[0]]); n2 = np.array([-d2[1], d2[0]])
            b = n1 + n2
            bl = np.hypot(*b)
            if bl < 1e-6:
                res.append(tuple(np.add(pts[k], n1 * o)))
            else:
                b = b / bl
                m = o / max(0.5, float(np.dot(b, n1)))
                res.append(tuple(np.add(pts[k], b * m)))
    return res


SWAP_S = 0.45        # half spacing of the lines inside the crossover
SWAP_L = 1.2         # crossover length
SWAP_T = 0.3         # taper in/out


def find_macro_site(runs, dist, win, c):
    """a straight segment of a run with room for the crossover on both layers: (run index, segment index, t0)"""
    i0, i1, j0, j1 = win
    need = SWAP_L + 2 * SWAP_T + 0.2
    Rm = SWAP_S + max(c["w"].values()) / 2 + PAD_CLEAR + 0.05     # inside the crossover: pad-level clearance
    Rv = SWAP_S + VIA[0] / 2 + PAD_CLEAR + 0.05
    best = None
    for ri, (L, pts) in enumerate(runs):
        for k in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[k], pts[k + 1]
            seg = math.hypot(x1 - x0, y1 - y0)
            if seg < need:
                continue
            ux, uy = (x1 - x0) / seg, (y1 - y0) / seg
            for t0 in np.arange(0.1, seg - need + 0.1, 0.25):
                ok = True
                for tt in np.arange(t0, t0 + need, H * 2):
                    x, y = x0 + ux * tt, y0 + uy * tt
                    j, i = int(round(y / H)) - j0, int(round(x / H)) - i0
                    if not (0 <= j < dist[LAYERS[0]].shape[0] and 0 <= i < dist[LAYERS[0]].shape[1]):
                        ok = False; break
                    if any(dist[Lx][j, i] < max(Rm, Rv) for Lx in LAYERS):
                        ok = False; break
                if ok:
                    score = -seg
                    if best is None or score < best[0]:
                        best = (score, ri, k, float(t0))
                    break
    return None if best is None else (best[1], best[2], best[3])


def macro_lines(pts, k, t0, sp, off, c, L, pn, nn):
    """lines of a run with a P/N crossover on segment k at t0: N stays on layer L, P dips to the other layer."""
    other = LAYERS[1] if L == LAYERS[0] else LAYERS[0]
    (x0, y0), (x1, y1) = pts[k], pts[k + 1]
    seg = math.hypot(x1 - x0, y1 - y0)
    u = np.array([(x1 - x0) / seg, (y1 - y0) / seg])
    v = np.array([-u[1], u[0]])
    A = np.array([x0, y0])
    def at(t, o):
        q = A + u * t + v * o
        return (float(q[0]), float(q[1]))
    t1, t2, t3 = t0 + SWAP_T, t0 + SWAP_T + SWAP_L, t0 + 2 * SWAP_T + SWAP_L
    pre = pts[:k + 1] + [at(t0, 0)]
    post = [at(t3, 0)] + pts[k + 1:]
    Ppre, Npre = offset_poly(pre, off * sp), offset_poly(pre, -off * sp)
    Ppost, Npost = offset_poly(post, -off * sp), offset_poly(post, off * sp)
    V1, V2 = at(t1, sp * SWAP_S), at(t2, -sp * SWAP_S)
    P1 = Ppre + [V1]
    P2 = [V1, V2]
    P3 = [V2] + Ppost
    N1 = Npre + [at(t1, -sp * SWAP_S), at(t2, sp * SWAP_S)] + Npost
    vias = [dict(net=pn, x=V1[0], y=V1[1]), dict(net=pn, x=V2[0], y=V2[1])]
    pieces = [(pn, L, P1), (pn, other, P2), (pn, L, P3), (nn, L, N1)]
    return pieces, vias, -sp


def route_pair(G, pn, nn, cls, segs_fixed, results, poly_out):
    c = su.CLASSES[cls]
    segs, fixed = segs_fixed
    own = [G.nid(pn), G.nid(nn)]
    for a, b in segs:
        wl = {L: c["w"][L] for L in LAYERS}
        wmax = max(wl.values())
        R = wmax + c["gap"] / 2 + c["clearance"]
        Rb = wmax + c["gap"] / 2 + PAD_CLEAR
        # start/goal: the port point pushed out along its direction
        def out_pt(pt):
            # start beyond the far end of the port's pads along its direction (J4 tails are 2.4 long)
            ext = max(max((qx - pt["x"]) * pt["dir"][0] + (qy - pt["y"]) * pt["dir"][1] for qx, qy in pp["poly"][0])
                      for pp in pt["pads"])
            k = ext + PAD_CLEAR + max(c["w"].values()) + c["gap"] / 2 + 3 * H
            return (pt["x"] + pt["dir"][0] * k, pt["y"] + pt["dir"][1] * k)
        s, t = out_pt(a), out_pt(b)
        m = 4.0
        win = G.rect(min(s[0], t[0]) - m, min(s[1], t[1]) - m, max(s[0], t[0]) + m, max(s[1], t[1]) + m)
        dist = free_maps(G, own, R, win)
        path, free = astar(dist, R, Rb, s, t, win, [(a["x"], a["y"]), (b["x"], b["y"])], a["layers"], b["layers"])
        rec = dict(p=pn, n=nn, cls=cls, a=a["ref"], b=b["ref"], ok=path is not None)
        if path is None:
            results.append(rec)
            continue
        runs = simplify(path, free, win)
        # polarity: P side at a (leaving a) vs at b (entering b)
        side_a = a["pside"]
        side_b = -b["pside"]
        rec["polarity_ok"] = side_a == side_b
        lp = ln = 0.0
        vias = []
        tracks = []
        macro = None
        if not rec["polarity_ok"]:
            macro = find_macro_site(runs, dist, win, c)
            rec["crossover"] = macro is not None
        sp = side_a
        for idx, (L, pts) in enumerate(runs):
            w = c["w"][L]
            off = (w + c["gap"]) / 2
            if idx == 0:
                pts = [(a["x"], a["y"]), s] + pts
            if idx == len(runs) - 1:
                pts = pts + [t, (b["x"], b["y"])]
            pieces = []      # (net, layer, line)
            if macro is not None and macro[0] == idx:
                k, t0 = macro[1], macro[2]
                pieces, extra_vias, sp_after = macro_lines(pts, k, t0, sp, off, c, L, pn, nn)
                vias += extra_vias
            else:
                Pl = offset_poly(pts, off * sp)
                Nl = offset_poly(pts, -off * sp)
                pieces = [(pn, L, Pl), (nn, L, Nl)]
                sp_after = sp
            # tapers into the pads at the two ends
            for i, (net, lay, line) in enumerate(pieces):
                if idx == 0 and line is pieces[0][2] and net == pn:
                    line[0] = (a["pads"][0]["x"], a["pads"][0]["y"])
                if idx == 0 and net == nn and i == next(j for j, q in enumerate(pieces) if q[0] == nn):
                    line[0] = (a["pads"][1]["x"], a["pads"][1]["y"])
                lastP = max(j for j, q in enumerate(pieces) if q[0] == pn)
                lastN = max(j for j, q in enumerate(pieces) if q[0] == nn)
                if idx == len(runs) - 1 and i == lastP:
                    line[-1] = (b["pads"][0]["x"], b["pads"][0]["y"])
                if idx == len(runs) - 1 and i == lastN:
                    line[-1] = (b["pads"][1]["x"], b["pads"][1]["y"])
            for net, lay, line in pieces:
                wl = c["w"][lay]
                for (x0, y0), (x1, y1) in zip(line, line[1:]):
                    if math.hypot(x1 - x0, y1 - y0) < 1e-4:
                        continue
                    tracks.append(dict(net=net, layer=lay, x0=x0, y0=y0, x1=x1, y1=y1, w=wl))
                    G.fill_seg(x0, y0, x1, y1, wl, lay, G.nid(net))
                ll = sum(math.hypot(x1 - x0, y1 - y0) for (x0, y0), (x1, y1) in zip(line, line[1:]))
                if net == pn:
                    lp += ll
                else:
                    ln += ll
            if idx < len(runs) - 1:
                for net, lay, line in (pieces[-2], pieces[-1]) if len(pieces) >= 2 else pieces:
                    vx, vy = line[-1]
                    vias.append(dict(net=net, x=vx, y=vy))
            sp = sp_after
        for v in vias:
            for L2 in LAYERS:
                G.fill_disc(v["x"], v["y"], VIA[0] / 2, L2, G.nid(v["net"]))
        if not rec["polarity_ok"] and macro is not None:
            rec["polarity_ok"] = True
        rec.update(len_p=round(lp, 3), len_n=round(ln, 3), skew=round(abs(lp - ln), 3), vias=len(vias),
                   layers=[L for L, _ in runs])
        results.append(rec)
        poly_out["tracks"] += tracks
        poly_out["vias"] += vias
    for a, b in fixed:   # straight through the ESD pad pairs
        for i, net in enumerate((pn, nn)):
            pa, pb = a["pads"][i], b["pads"][i]
            if pa["net"] != net:
                pa, pb = a["pads"][1 - i], b["pads"][1 - i]
            w = c["w"]["F.Cu"]
            poly_out["tracks"].append(dict(net=net, layer="F.Cu", x0=pa["x"], y0=pa["y"], x1=pb["x"], y1=pb["y"], w=w))
            G.fill_seg(pa["x"], pa["y"], pb["x"], pb["y"], w, "F.Cu", G.nid(net))


def render(g, G, poly, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(15, 10.5))
    W, D, _ = g["board"]
    ax.add_patch(plt.Rectangle((0, 0), W, D, fill=False, lw=1))
    for p in g["pads"]:
        for poly_ in p["poly"]:
            ax.add_patch(plt.Polygon(poly_, closed=True, color="#999" if p["cls"] not in PAIR_CLASSES else "#c90", lw=0))
    col = {"F.Cu": "#d03030", "In2.Cu": "#2060d0"}
    for t in poly["tracks"]:
        ax.plot([t["x0"], t["x1"]], [t["y0"], t["y1"]], color=col[t["layer"]], lw=max(0.5, t["w"] * 6), solid_capstyle="round")
    for v in poly["vias"]:
        ax.add_patch(plt.Circle((v["x"], v["y"]), VIA[0] / 2, fill=False, color="k", lw=0.6))
    ax.set_xlim(-1, W + 1); ax.set_ylim(-1, D + 1); ax.set_aspect("equal")
    ax.set_title("L3 high-speed pairs: L1 red, L3 blue, vias black (board mm, front edge at the bottom)")
    fig.tight_layout(); fig.savefig(path, dpi=110); plt.close(fig)


def main():
    g = load()
    G = build_grid(g)
    bynet = pads_by_net(g)
    byref = {}
    for p in g["pads"]:
        byref.setdefault(p["ref"], []).append(p)
    pairs = pair_nets(g)
    pairset = {n for p_, n_, c_ in pairs for n in (p_, n_)}
    jobs = []
    for pn, nn, cls in pairs:
        ports = ports_of(pn, nn, g, byref, pairset, bynet)
        sf = segments(ports)
        span = sum(math.hypot(a["x"] - b["x"], a["y"] - b["y"]) for a, b in sf[0])
        jobs.append((span, pn, nn, cls, sf, len(ports)))
    jobs.sort(key=lambda j: -j[0])
    # rip-up and retry: each pass starts from the bare board and routes the pairs that failed in the previous pass
    # first (kept in their relative order), then the rest; the pass with the most routed segments is kept
    order = [j[1] for j in jobs]
    byname = {j[1]: j for j in jobs}
    best = None
    for it in range(6):
        G = build_grid(g)
        results, poly = [], dict(tracks=[], vias=[])
        for name in order:
            span, pn, nn, cls, sf, npt = byname[name]
            if not sf[0]:
                results.append(dict(p=pn, n=nn, cls=cls, ok=False, note="no ports (%d)" % npt))
                continue
            route_pair(G, pn, nn, cls, sf, results, poly)
        nok = sum(r["ok"] for r in results)
        failed = []
        for r in results:
            if not r["ok"] and r["p"] not in failed:
                failed.append(r["p"])
        print("pass %d: %d / %d segments routed" % (it + 1, nok, len(results)))
        if best is None or nok > best[0]:
            best = (nok, results, poly, G)
        if not failed:
            break
        order = failed + [n for n in order if n not in failed]
    nok, results, poly, G = best
    with open(os.path.join(OUT, "routes.json"), "w") as fh:
        json.dump(dict(results=results, **poly), fh, indent=0)
    render(g, G, poly, os.path.join(OUT, "l3_pairs.png"))
    ok = sum(r["ok"] for r in results)
    print("pairs: %d segments routed of %d; polarity swaps needed: %d" % (ok, len(results), sum(1 for r in results if r.get("ok") and not r.get("polarity_ok", True))))
    for r in results:
        print("  %-14s %-14s %-8s %-5s->%-5s %s" % (r["p"], r["n"], r["cls"], r.get("a", ""), r.get("b", ""),
              ("len %.2f/%.2f skew %.3f vias %d %s pol %s" % (r["len_p"], r["len_n"], r["skew"], r["vias"], "/".join(r["layers"]),
               "ok" if r["polarity_ok"] else "SWAP")) if r["ok"] else ("FAILED " + r.get("note", ""))))


if __name__ == "__main__":
    main()
