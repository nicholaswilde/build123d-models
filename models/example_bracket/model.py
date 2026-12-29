from build123d import Align, Axis, Box, BuildPart, Cylinder, Locations, Mode, Part, fillet


def build(
    length: float = 60.0,
    width: float = 30.0,
    thickness: float = 6.0,
    hole_diameter: float = 4.4,  # M4 clearance hole
    hole_spacing: float = 40.0,
    corner_radius: float = 4.0,
) -> Part:
    """Parametric mounting bracket with two M4 clearance holes."""
    with BuildPart() as bracket:
        Box(length, width, thickness, align=(Align.CENTER, Align.CENTER, Align.MIN))
        fillet(bracket.edges().filter_by(Axis.Z), radius=corner_radius)
        with Locations([(-hole_spacing / 2, 0), (hole_spacing / 2, 0)]):
            Cylinder(
                radius=hole_diameter / 2,
                height=thickness,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
    return bracket.part
