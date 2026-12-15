"""Inline-SVG projection for the public pages' county choropleths.

Equirectangular with a cos(mid-latitude) aspect correction, 1000 units wide,
y pointing down: good enough for a single state at a glance, dependency-free,
and identical across every page that draws one. Shared here so the arithmetic
is under test once instead of copied into three untested build scripts.
"""

import math
from collections.abc import Mapping
from itertools import groupby

Ring = list[tuple[float, float]]
MultiPolygon = list[list[Ring]]  # polygons -> rings -> (lon, lat) points


def project_rings(
    rings: Mapping[str, MultiPolygon], *, width: float = 1000.0
) -> tuple[dict[str, str], dict[str, tuple[float, float]], float]:
    """Project MultiPolygon rings (lon, lat) keyed by id into SVG path strings.

    Returns (paths, centroids, height): `paths` maps id -> "M..L..Z" path
    data; `centroids` maps id -> the bounding-box centre in SVG units (where
    a marker goes); `height` is the viewBox height that keeps the aspect
    honest at the rings' mid-latitude. Coordinates are rounded to 0.1.
    """
    pts = [p for parts in rings.values() for poly in parts for ring in poly for p in ring]
    lon0, lon1 = min(p[0] for p in pts), max(p[0] for p in pts)
    lat0, lat1 = min(p[1] for p in pts), max(p[1] for p in pts)
    kx = math.cos(math.radians((lat0 + lat1) / 2))
    height = width * (lat1 - lat0) / ((lon1 - lon0) * kx)

    def px(lon: float) -> float:
        return round((lon - lon0) / (lon1 - lon0) * width, 1)

    def py(lat: float) -> float:
        return round((lat1 - lat) / (lat1 - lat0) * height, 1)

    paths: dict[str, str] = {}
    centroids: dict[str, tuple[float, float]] = {}
    for fid, parts in rings.items():
        segs = []
        for poly in parts:
            for ring in poly:
                segs.append(
                    "".join(
                        f"{'M' if i == 0 else 'L'}{px(p[0])},{py(p[1])}" for i, p in enumerate(ring)
                    )
                    + "Z"
                )
        paths[fid] = "".join(segs)
        own = [p for poly in parts for ring in poly for p in ring]
        cx = (px(min(p[0] for p in own)) + px(max(p[0] for p in own))) / 2
        cy = (py(min(p[1] for p in own)) + py(max(p[1] for p in own))) / 2
        centroids[fid] = (round(cx, 1), round(cy, 1))
    return paths, centroids, height


def lerp_hex(c1: str, c2: str, t: float) -> str:
    """The colour a fraction `t` of the way from `c1` to `c2` ("#RRGGBB").

    Each channel moves linearly and rounds to the nearest integer; the
    result is lower-case hex. The page builders' colour ramps are built on
    it (`t` = 0 gives `c1`, 1 gives `c2`).
    """
    a = [int(c1[i : i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(a[i] + (b[i] - a[i]) * t):02x}" for i in range(3))


def grid_paths(rings: Mapping[str, MultiPolygon], *, width: int) -> tuple[dict[str, str], int]:
    """SVG paths for a map already in flat metres, snapped to a whole grid.

    Returns (paths, height): the viewBox is `width` x `height` steps, y down.
    Every point is snapped by the same rule, so two neighbours keep the same
    border and no crack opens between them. Rings smaller than the grid are
    dropped, but a place with nothing else keeps a one-step square.
    """
    pts = [p for parts in rings.values() for poly in parts for ring in poly for p in ring]
    x0, y1 = min(p[0] for p in pts), max(p[1] for p in pts)
    step = (max(p[0] for p in pts) - x0) / width
    paths = {}
    for fid, parts in rings.items():
        out = []
        for poly in parts:
            for ring in poly:
                snapped = [(round((x - x0) / step), round((y1 - y) / step)) for x, y in ring[:-1]]
                grid = [p for p, _repeats in groupby(snapped)]
                if len(set(grid)) < 3:
                    continue
                moves = " ".join(
                    f"{b[0] - a[0]},{b[1] - a[1]}" for a, b in zip(grid, grid[1:], strict=False)
                )
                out.append(f"M{grid[0][0]},{grid[0][1]}l{moves}z")
        if not out:
            x, y = parts[0][0][0]
            out = [f"M{round((x - x0) / step)},{round((y1 - y) / step)}l1,0 0,1 -1,0z"]
        paths[fid] = "".join(out)
    return paths, round((y1 - min(p[1] for p in pts)) / step)
