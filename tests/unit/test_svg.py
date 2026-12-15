"""Tests for the inline-SVG projection shared by the public page builders.

Three builders draw county choropleths as self-contained SVG. The projection
(equirectangular with a cos(latitude) aspect correction, 1000 units wide) is
pure arithmetic that was duplicated across untested scripts; here it lives
once, under test, and the scripts call it.
"""

import math

from geofluid.map.svg import grid_paths, lerp_hex, project_rings


def test_unit_square_projects_to_the_full_width_with_aspect_correction() -> None:
    """One ring, the square lon 0..1 x lat 0..1. Width is fixed at 1000, so
    px(0) = 0 and px(1) = 1000. Height = 1000 * dlat / (dlon * cos(midlat))
    with midlat 0.5 degrees -> 1000 / cos(0.5 deg) = 1000.038...; y runs
    downward so py(1) = 0 and py(0) = height. The path visits the ring's
    points in order and closes with Z; coordinates are rounded to 0.1.
    The bounding-box centroid is the box centre: (500.0, height/2)."""
    rings = {"X": [[[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0), (0.0, 0.0)]]]}

    paths, centroids, height = project_rings(rings)

    expected_height = 1000 / math.cos(math.radians(0.5))
    assert abs(height - expected_height) < 1e-9
    assert paths["X"] == "M0.0,1000.0L1000.0,1000.0L1000.0,0.0L0.0,0.0L0.0,1000.0Z"
    assert centroids["X"] == (500.0, 500.0)


def test_colour_ramp_blends_each_channel_and_rounds_to_hex() -> None:
    """A quarter of the way from #000000 to #FF8040: each channel moves a
    quarter of its distance: 255 * 0.25 = 63.75 -> 64 (0x40), 128 * 0.25 =
    32 (0x20), 64 * 0.25 = 16 (0x10). The ends return the end colours."""
    assert lerp_hex("#000000", "#FF8040", 0.25) == "#402010"
    assert (lerp_hex("#000000", "#FF8040", 0.0), lerp_hex("#000000", "#FF8040", 1.0)) == (
        "#000000",
        "#ff8040",
    )


def test_map_metres_become_whole_grid_steps_with_y_pointing_down() -> None:
    """A map already in flat metres (INEGI's Mexico) needs no projection, only
    scaling. The box is 100 m wide and 50 m tall; at width 10 one step is
    10 m, so height is 5. The square's corner (0, 0) is bottom-left: (0, 5).
    Moves are relative, which is shorter: right 10, up 5, left 10, close."""
    paths, height = grid_paths({"X": [[[(0, 0), (100, 0), (100, 50), (0, 50), (0, 0)]]]}, width=10)

    assert (paths["X"], height) == ("M0,5l10,0 0,-5 -10,0z", 5)


def test_detail_finer_than_the_grid_is_dropped_the_same_way_on_both_sides() -> None:
    """Two squares share the border x = 50, which wiggles by 1 m at (51, 25).
    One step is 10 m, so the wiggle snaps to (5, y) like the border itself.
    Every point is snapped by the same rule, so both sides get the same
    border and no crack opens. (51, 48) and (50, 50) land on one grid point:
    the repeat is dropped. y = 25 is 2.5 steps down and rounds to 2 (half to
    even), so the border climbs 3 steps and then 2."""
    border: list[tuple[float, float]] = [(50, 0), (51, 25), (51, 48), (50, 50)]
    paths, _height = grid_paths(
        {
            "L": [[[(0, 0), *border, (0, 50), (0, 0)]]],
            "R": [[[(100, 0), *border, (100, 50), (100, 0)]]],
        },
        width=10,
    )

    assert paths["L"] == "M0,5l5,0 0,-3 0,-2 -5,0z"
    assert paths["R"] == "M10,5l-5,0 0,-3 0,-2 5,0z"


def test_an_islet_smaller_than_the_grid_goes_but_the_place_stays() -> None:
    """One step is 10 m. The place has a mainland 100 m wide and a 2 m islet,
    which would be a single point: it is left out. A second place that is
    nothing but a 2 m square keeps a one-step square, because a municipality
    must never vanish from the map."""
    islet: list[tuple[float, float]] = [(80, 80), (82, 80), (82, 82), (80, 82), (80, 80)]
    mainland: list[tuple[float, float]] = [(0, 0), (100, 0), (100, 50), (0, 50), (0, 0)]

    paths, _height = grid_paths({"A": [[mainland], [islet]], "B": [[islet]]}, width=10)

    assert paths["A"].count("M") == 1
    assert paths["B"] == "M8,0l1,0 0,1 -1,0z"
