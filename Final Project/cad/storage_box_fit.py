"""Search the largest finger-joint box whose panels fit on Simone's three clean acrylic areas
(315 x 180, 160 x 160, 120 x 100 mm), 3 mm margin to each area's edge, 2 mm between parts."""
import itertools

BINS = [(315, 180), (160, 160), (120, 100)]
MARGIN, GAP, T = 3.0, 2.0, 3.0
RIM_H = 6.0


def maxrects(bins, items):
    """Greedy MaxRects (best short side fit) over several bins; items may rotate. Returns placements or None."""
    free = [[(MARGIN, MARGIN, bw - 2 * MARGIN + GAP, bh - 2 * MARGIN + GAP)] for bw, bh in bins]
    out = []
    for name, w, h in items:
        best = None
        for bi, fr in enumerate(free):
            for (fx, fy, fw, fh) in fr:
                for (iw, ih, rot) in ((w + GAP, h + GAP, False), (h + GAP, w + GAP, True)):
                    if iw <= fw + 1e-9 and ih <= fh + 1e-9:
                        score = (min(fw - iw, fh - ih), max(fw - iw, fh - ih))
                        if best is None or score < best[0]:
                            best = (score, bi, fx, fy, iw, ih, rot)
        if best is None:
            return None
        _, bi, x, y, iw, ih, rot = best
        out.append((name, bi, x, y, rot))
        new = []
        for (fx, fy, fw, fh) in free[bi]:
            if x >= fx + fw or x + iw <= fx or y >= fy + fh or y + ih <= fy:
                new.append((fx, fy, fw, fh)); continue
            if x > fx: new.append((fx, fy, x - fx, fh))
            if x + iw < fx + fw: new.append((x + iw, fy, fx + fw - x - iw, fh))
            if y > fy: new.append((fx, fy, fw, y - fy))
            if y + ih < fy + fh: new.append((fx, y + ih, fw, fy + fh - y - ih))
        new = [r for r in new if not any(r != o and o[0] <= r[0] and o[1] <= r[1] and
                                         o[0] + o[2] >= r[0] + r[2] and o[1] + o[3] >= r[1] + r[3] for o in new)]
        free[bi] = new
    return out


def parts(L, W, H, lid):
    p = [("bottom", L, W), ("front", L, H), ("back", L, H), ("left", W, H), ("right", W, H)]
    if lid:
        p += [("lid", L, W), ("rim_long", L - 2 * T - 0.6, RIM_H), ("rim_long", L - 2 * T - 0.6, RIM_H),
              ("rim_short", W - 4 * T - 0.6, RIM_H), ("rim_short", W - 4 * T - 0.6, RIM_H)]
    return p


def pack(L, W, H, lid):
    items = parts(L, W, H, lid)
    for key in (lambda p: -p[1] * p[2], lambda p: -max(p[1], p[2])):
        res = maxrects(BINS, sorted(items, key=key))
        if res:
            return res
    return None


if __name__ == "__main__":
    area = sum(w * h for w, h in BINS)
    for lid in (False, True):
        found = []
        for L in range(80, 311, 5):
            for W in range(60, min(L, 175) + 1, 5):
                for H in range(25, 160, 5):
                    if sum(a * b for _, a, b in parts(L, W, H, lid)) > area:
                        continue
                    vol = (L - 2 * T) * (W - 2 * T) * (H - T) / 1000
                    if found and vol <= found[-1][0] * 0.0:
                        pass
                    if pack(L, W, H, lid):
                        found.append((round(vol), L, W, H))
        found.sort(reverse=True)
        print("lid" if lid else "no lid", found[:8])
