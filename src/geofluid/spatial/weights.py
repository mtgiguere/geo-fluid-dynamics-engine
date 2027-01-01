"""County adjacency and spatial weights — the substrate of Modules 1 and 2.

Adjacency is computed by shared-vertex detection: in a topologically
consistent boundary file (Census cartographic boundaries are), two counties
share a border if and only if they share boundary vertices. This is queen
contiguity — corner-touching counties count as neighbors — the standard
choice for county-level spatial analysis, and it requires no geometry
library: just hashing vertices, which handles all 3,234 counties in seconds.
"""

from collections import defaultdict
from typing import Any

import numpy as np
import numpy.typing as npt
import pandas as pd


def _vertices(geometry: dict[str, Any]) -> list[tuple[float, float]]:
    """All boundary vertices of a Polygon or MultiPolygon."""
    if geometry["type"] == "Polygon":
        polygons = [geometry["coordinates"]]
    else:  # MultiPolygon
        polygons = geometry["coordinates"]
    return [tuple(point) for polygon in polygons for ring in polygon for point in ring]


def county_adjacency(county_geojson: dict[str, Any]) -> dict[str, frozenset[str]]:
    """Queen-contiguity neighbors for every county in the boundary file.

    Every county appears in the result — islands (Hawaii, Nantucket) map to
    an empty set. Dropping them from the keys would silently shrink the
    weights matrix and misalign every index built on it.
    """
    counties_at_vertex: defaultdict[tuple[float, float], set[str]] = defaultdict(set)
    fips_list: list[str] = []
    for feature in county_geojson["features"]:
        fips = str(feature["id"])
        fips_list.append(fips)
        for vertex in _vertices(feature["geometry"]):
            counties_at_vertex[vertex].add(fips)

    neighbors: dict[str, set[str]] = {fips: set() for fips in fips_list}
    for sharing in counties_at_vertex.values():
        for fips in sharing:
            neighbors[fips].update(sharing - {fips})
    return {fips: frozenset(found) for fips, found in neighbors.items()}


def attribute_knn_adjacency(features: pd.DataFrame, k: int) -> dict[str, frozenset[str]]:
    """A NON-geographic adjacency: each county's k nearest neighbours in
    standardized demographic feature space.

    `features` is fips-indexed (index = fips, columns = demographic variables,
    e.g. density, college share, median age). Each column is z-scored so no
    variable dominates the distance by its raw scale, then neighbours are the k
    counties closest in Euclidean distance over the standardized features.

    Returns the same `{fips: frozenset(neighbour fips)}` shape as
    `county_adjacency`, so it drops straight into Moran's I (the spatial-lag
    model needs mutual neighbours and refuses it) — the point being
    to ask whether political change co-moves along *similarity* rather than
    geography. Unlike queen adjacency this relation is intentionally ASYMMETRIC (my k
    nearest peers need not count me among theirs);
    Moran's I is well defined for asymmetric weights, so that is fine and
    documented rather than forced into symmetry.
    """
    fips = [str(f) for f in features.index]
    values = features.to_numpy(dtype=np.float64)
    std = values.std(axis=0)
    std[std == 0] = 1.0  # a constant feature carries no information; don't divide by zero
    z = (values - values.mean(axis=0)) / std

    diff = z[:, None, :] - z[None, :, :]
    dist2 = (diff**2).sum(axis=2)
    np.fill_diagonal(dist2, np.inf)  # a county is never its own neighbour

    nearest = np.argsort(dist2, axis=1)[:, :k]
    return {fips[i]: frozenset(fips[j] for j in nearest[i]) for i in range(len(fips))}


def flow_adjacency(flows: pd.DataFrame, k: int) -> dict[str, frozenset[str]]:
    """A neighbour map made of people instead of borders: each county's k
    strongest ties in a county-to-county flow table.

    `flows` is `geofluid.ingest.county_flows` output (commuting or household
    moves). The strength of a tie is the flow in both directions added up: an
    idea can come home with a commuter as well as arrive with one. Returns the
    same shape as `county_adjacency`, so any model that runs on borders runs on
    this road unchanged.

    Like `attribute_knn_adjacency`, the map is not symmetric: a suburb's
    strongest tie is its city, while the city's strongest ties are its largest
    suburbs. A county with fewer than k ties keeps the ones it has.
    """
    reverse = flows.rename(columns={"from_fips": "to_fips", "to_fips": "from_fips"})
    both_ways = pd.concat([flows, reverse])
    ties = both_ways.groupby(["from_fips", "to_fips"])["flow"].sum().reset_index()
    # Equal ties are ordered by fips, so the same file always gives the same map.
    ties = ties.sort_values(["from_fips", "flow", "to_fips"], ascending=[True, False, True])
    strongest = ties.groupby("from_fips").head(k)
    return {
        str(fips): frozenset(partners)
        for fips, partners in strongest.groupby("from_fips")["to_fips"]
    }


def spatial_weights(
    adjacency: dict[str, frozenset[str]],
) -> tuple[npt.NDArray[np.float64], list[str]]:
    """Row-standardized spatial weights matrix W from an adjacency map.

    Returns (W, fips_order): rows and columns are aligned to SORTED fips,
    and the order is returned explicitly — every consumer must align by it,
    never by assumption (TDD_CONTRACT.md Bug #3 was exactly that assumption).

    Row standardization: each county's neighbors share weight 1/k, so
    W @ x gives "the average value of x among my neighbors" — the spatial
    lag every diffusion and Durbin model is built on. Islands (no neighbors)
    keep an all-zero row: their spatial lag is undefined and must surface
    as zero influence, not as a division error.
    """
    order = sorted(adjacency)
    index = {fips: i for i, fips in enumerate(order)}
    matrix = np.zeros((len(order), len(order)), dtype=np.float64)
    for fips, neighbors in adjacency.items():
        if neighbors:
            weight = 1.0 / len(neighbors)
            for neighbor in neighbors:
                matrix[index[fips], index[neighbor]] = weight
    return matrix, order


def state_adjacency(counties: dict[str, frozenset[str]]) -> dict[str, frozenset[str]]:
    """Which states border which, read off `county_adjacency`.

    Two states touch when any of their counties do, so Arizona and Colorado,
    which meet only at the Four Corners point, count as neighbours. States are
    two-digit FIPS codes; one with no bordering state (Alaska, Hawaii) is left
    out, because it has no neighbours to learn from.
    """
    states: dict[str, set[str]] = {}
    for fips, neighbours in counties.items():
        for other in {n[:2] for n in neighbours} - {fips[:2]}:
            states.setdefault(fips[:2], set()).add(other)
    return {state: frozenset(others) for state, others in states.items()}
