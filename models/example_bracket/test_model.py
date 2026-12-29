from models.example_bracket.model import build
from tests.helpers import (
    assert_bounding_box,
    assert_print_ready_mesh,
    assert_valid_solid,
)


def test_bracket_geometry_and_dfm() -> None:
    model = build()
    assert_valid_solid(model, expected_solids=1)
    assert_bounding_box(model, x=(59.9, 60.1), y=(29.9, 30.1), z=(5.9, 6.1))
    assert_print_ready_mesh(model)
