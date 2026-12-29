import tempfile
from pathlib import Path

import trimesh
from build123d import Compound, Part, Shape, export_stl


def assert_valid_solid(shape: Shape, *, expected_solids: int = 1) -> None:
    """Assert the B-Rep shape is topologically valid with positive volume."""
    assert shape.is_valid, "B-Rep shape failed OpenCASCADE validity check"
    solids = shape.solids()
    assert len(solids) == expected_solids, (
        f"Expected {expected_solids} solid(s), found {len(solids)}"
    )
    assert shape.volume > 0, "Shape volume must be positive"


def assert_bounding_box(
    shape: Shape,
    *,
    x: tuple[float, float] | None = None,
    y: tuple[float, float] | None = None,
    z: tuple[float, float] | None = None,
) -> None:
    """Assert bounding-box dimensions (in mm) fall within expected min/max ranges."""
    size = shape.bounding_box().size
    if x is not None:
        assert x[0] <= size.X <= x[1], f"X size {size.X:.2f}mm outside {x}"
    if y is not None:
        assert y[0] <= size.Y <= y[1], f"Y size {size.Y:.2f}mm outside {y}"
    if z is not None:
        assert z[0] <= size.Z <= z[1], f"Z size {size.Z:.2f}mm outside {z}"


def assert_print_ready_mesh(
    shape: Shape,
    *,
    tolerance: float = 0.01,
    angular_tolerance: float = 0.1,
    max_build_volume: tuple[float, float, float] = (250.0, 250.0, 250.0),
) -> trimesh.Trimesh:
    """Export to STL and verify watertight manifold mesh and build-volume fit."""
    with tempfile.TemporaryDirectory() as tmp:
        stl_path = Path(tmp) / "check.stl"
        export_stl(
            shape,
            str(stl_path),
            tolerance=tolerance,
            angular_tolerance=angular_tolerance,
        )
        mesh = trimesh.load(stl_path, force="mesh")

    assert isinstance(mesh, trimesh.Trimesh), "Exported STL did not load as a single mesh"
    assert mesh.is_watertight, "Mesh is not watertight (non-manifold edges or holes detected)"
    assert mesh.is_winding_consistent, "Mesh has inconsistent face normals"
    assert mesh.volume > 0, "Mesh volume is non-positive (inverted normals)"

    extents = mesh.extents
    for axis, ext, limit in zip(("X", "Y", "Z"), extents, max_build_volume, strict=True):
        assert ext <= limit, f"{axis} extent {ext:.2f}mm exceeds {limit:.2f}mm build limit"

    return mesh


def assert_no_interference(part_a: Part | Compound, part_b: Part | Compound) -> None:
    """Assert two mating assembly parts do not overlap."""
    overlap = part_a.intersect(part_b)
    vol = sum(s.volume for s in overlap.solids()) if overlap else 0.0
    assert vol < 1e-3, f"Assembly interference detected: {vol:.4f} mm^3 overlap"
