from build123d import Align, Box, BuildPart, Cylinder, Locations, Mode, Pos

from models.zigbee_garland_enclosure.model import (
    J_LED_Y,
    LED_CHG_POS,
    PCB_HEIGHT,
    PCB_MOUNTING_HOLES,
    PCB_THICKNESS,
    PCB_WIDTH,
    SW2_X,
    XIAO_X,
    build,
    build_base,
    build_lid,
    build_pcb_tray,
)
from tests.helpers import (
    assert_bounding_box,
    assert_no_interference,
    assert_print_ready_mesh,
    assert_valid_solid,
)


def test_individual_parts_valid_and_watertight() -> None:
    for part in (build_base(), build_pcb_tray(), build_lid()):
        assert_valid_solid(part, expected_solids=1)
        assert_print_ready_mesh(part)


def test_assembled_enclosure_geometry_and_clearances() -> None:
    model = build()
    assert_valid_solid(model, expected_solids=3)
    assert_bounding_box(model, x=(60.4, 60.6), y=(51.1, 51.3), z=(43.1, 43.3))
    assert_print_ready_mesh(model)

    base, tray, lid = model.solids()
    assert_no_interference(base, tray)
    assert_no_interference(base, lid)
    assert_no_interference(tray, lid)


def test_virtual_hardware_fit_and_cutouts() -> None:
    model = build()
    base, tray, lid = model.solids()

    # 103450 LiPo pouch centered in cavity (x_center = -5.25) resting on floor (Z = 2.0..12.0)
    lipo = Pos(-5.25, 0.0, 2.0) * Box(
        50.0, 34.0, 10.0, align=(Align.CENTER, Align.CENTER, Align.MIN)
    )
    assert_no_interference(lipo, base)
    assert_no_interference(lipo, tray)
    assert_no_interference(lipo, lid)

    # Top-down drop sweep verifying battery clears corner shelf gussets during insertion
    lipo_drop = Pos(-5.25, 0.0, 12.0) * Box(
        50.0, 34.0, 30.0, align=(Align.CENTER, Align.CENTER, Align.MIN)
    )
    assert_no_interference(lipo_drop, base)

    # Mock PCB seated on tray standoffs (with assembly_gap=0.2 -> Z = 19.3..20.9)
    with BuildPart() as pcb_builder:
        Box(
            PCB_WIDTH,
            PCB_HEIGHT,
            PCB_THICKNESS,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        )
        with Locations(PCB_MOUNTING_HOLES):
            Cylinder(
                radius=1.6,
                height=PCB_THICKNESS + 0.2,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
    pcb = Pos(0.0, 0.0, 19.3) * pcb_builder.part
    assert_no_interference(pcb, base)
    assert_no_interference(pcb, tray)
    assert_no_interference(pcb, lid)

    # Mock Seeed Studio XIAO ESP32-C6 envelope above PCB (header + module + USB-C)
    xiao = Pos(XIAO_X, 4.5, 20.9) * Box(
        17.5, 21.0, 15.4, align=(Align.CENTER, Align.CENTER, Align.MIN)
    )
    assert_no_interference(xiao, base)
    assert_no_interference(xiao, lid)

    # Unobstructed probe through J_LED terminal cutout (+X wall)
    j_led_probe = Pos(23.5, J_LED_Y, 21.2) * Box(
        10.0, 7.5, 8.5, align=(Align.CENTER, Align.CENTER, Align.MIN)
    )
    assert_no_interference(j_led_probe, base)

    # Unobstructed probe through SW2 slide switch cutout (-Y wall)
    sw2_probe = Pos(SW2_X, -19.0, 20.8) * Box(
        8.0, 10.0, 4.5, align=(Align.CENTER, Align.CENTER, Align.MIN)
    )
    assert_no_interference(sw2_probe, base)

    # Unobstructed probe through XIAO USB-C cutout (+Y wall)
    usb_probe = Pos(XIAO_X, 19.0, 32.0) * Box(
        10.0, 10.0, 5.0, align=(Align.CENTER, Align.CENTER, Align.MIN)
    )
    assert_no_interference(usb_probe, base)

    # Unobstructed light-path probe through LED_CHG peephole (+Z lid)
    led_probe = Pos(LED_CHG_POS[0], LED_CHG_POS[1], 39.0) * Cylinder(
        radius=0.7,
        height=6.0,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    )
    assert_no_interference(led_probe, lid)


def test_parametric_603450_battery_and_print_layout() -> None:
    default_model = build()
    slim_model = build(battery_thickness=6.0)
    assert_valid_solid(slim_model, expected_solids=3)
    assert_print_ready_mesh(slim_model)
    z_diff = default_model.bounding_box().size.Z - slim_model.bounding_box().size.Z
    assert abs(z_diff - 4.0) < 0.05

    flat = build(print_layout=True)
    assert_valid_solid(flat, expected_solids=3)
    assert abs(flat.bounding_box().min.Z) < 1e-4
    part_a, part_b, part_c = flat.solids()
    assert abs(part_a.bounding_box().min.Z) < 1e-4
    assert abs(part_b.bounding_box().min.Z) < 1e-4
    assert abs(part_c.bounding_box().min.Z) < 1e-4
    assert_no_interference(part_a, part_b)
    assert_no_interference(part_a, part_c)
    assert_no_interference(part_b, part_c)
