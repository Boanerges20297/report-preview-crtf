"""R5.4 real geometry overlap; test invariance to label IDs and boundary validity."""
import pytest
from shapely.geometry import box

from scripts.r54_topologia_real import topology_from_polygons


def _rectangle():
    left=box(-38.60,-3.80,-38.58,-3.76)
    right=box(-38.58,-3.80,-38.56,-3.76)
    bottom=box(-38.60,-3.80,-38.56,-3.78)
    top=box(-38.60,-3.78,-38.56,-3.76)
    return left,right,bottom,top


def test_same_partition_with_id_permutation_has_perfect_shape_and_topology():
    left,right,_,_=_rectangle()
    result=topology_from_polygons([left,right],[right,left])
    assert result["matched_area_fraction"]==pytest.approx(1.)
    assert result["median_matched_region_iou"]==pytest.approx(1.)
    assert result["area_weighted_matched_iou"]==pytest.approx(1.)
    assert result["adjacency_jaccard"]==pytest.approx(1.)
    assert result["regions_iou_at_least_half"]==2


def test_same_area_margins_can_have_different_real_spatial_partition():
    left,right,bottom,top=_rectangle()
    result=topology_from_polygons([left,right],[bottom,top])
    # Both partitions have two equal-area territories, yet different places.
    assert result["matched_area_fraction"]==pytest.approx(.5,abs=1e-5)
    assert result["median_matched_region_iou"]==pytest.approx(1/3,abs=1e-5)
    assert result["regions_iou_at_least_half"]==0


def test_noncomparable_city_footprint_rejected():
    left,right,_,top=_rectangle()
    shifted=box(-38.55,-3.78,-38.53,-3.76)
    with pytest.raises(ValueError,match="Different municipal footprints"):
        topology_from_polygons([left,right],[top,shifted])


def test_overlapping_polygons_rejected_even_if_city_union_matches():
    left,right,_,_= _rectangle()
    with pytest.raises(ValueError,match="overlap"):
        topology_from_polygons([left,right],[left.union(right),left])


def test_partition_size_and_invalid_polygon_blocked():
    left,right,bottom,_=_rectangle()
    with pytest.raises(ValueError,match="K>=2"):
        topology_from_polygons([left],[left])
    with pytest.raises(ValueError,match="positive-area"):
        topology_from_polygons([left,right],[bottom,box(-38.58,-3.8,-38.58,-3.7)])
