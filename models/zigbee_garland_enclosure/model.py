from dataclasses import dataclass

from build123d import (
    Align,
    Box,
    BuildLine,
    BuildPart,
    BuildSketch,
    Circle,
    Color,
    Compound,
    Cylinder,
    Locations,
    Mode,
    Part,
    Plane,
    Polyline,
    Pos,
    RectangleRounded,
    Rot,
    chamfer,
    extrude,
    make_face,
)

# Reference dimensions from nicholaswilde/tscircuit-boards zigbee-garland-controller
PCB_WIDTH = 45.0
PCB_HEIGHT = 35.0
PCB_THICKNESS = 1.6
PCB_MOUNTING_HOLES: tuple[tuple[float, float], ...] = (
    (-19.0, 14.0),
    (19.0, 14.0),
    (-19.0, -14.0),
    (19.0, -14.0),
)
J_LED_Y = 2.25
SW2_X = -9.5
XIAO_X = -2.0
LED_CHG_POS = (13.0, 15.5)

BASE_COLOR = "#4a6fa5"
TRAY_COLOR = "#d99b26"
LID_COLOR = "#6c8ebf"


@dataclass(frozen=True)
class EnclosureDims:
    battery_length: float
    battery_width: float
    battery_thickness: float
    wall_thickness: float
    floor_thickness: float
    lid_thickness: float
    tray_thickness: float
    standoff_height: float
    xiao_header_height: float
    fit_clearance: float
    assembly_gap: float
    screw_pilot_diameter: float
    pcb_clearance: float
    battery_clearance_xy: float
    battery_clearance_z: float
    x_inner_min: float
    x_inner_max: float
    inner_x: float
    inner_y: float
    x_center: float
    outer_x: float
    outer_y: float
    outer_corner_radius: float
    boss_radius: float
    boss_positions: tuple[tuple[float, float], ...]
    z_shelf: float
    z_pcb_bottom: float
    z_pcb_top: float
    z_usb_center: float
    usb_cutout_w: float
    usb_cutout_h: float
    z_base_top: float
    ledge_depth: float
    ledge_y_len: float
    lip_height: float
    lip_wall: float
    screw_clearance_diameter: float
    screw_pilot_depth: float
    standoff_radius: float
    pin_radius: float
    pin_height: float
    boss_socket_diameter: float
    boss_socket_depth: float
    led_peephole_diameter: float


def _compute_dims(
    battery_length: float = 50.0,
    battery_width: float = 34.0,
    battery_thickness: float = 10.0,
    wall_thickness: float = 2.0,
    floor_thickness: float = 2.0,
    lid_thickness: float = 2.5,
    tray_thickness: float = 1.6,
    standoff_height: float = 3.5,
    xiao_header_height: float = 8.5,
    fit_clearance: float = 0.25,
    assembly_gap: float = 0.2,
    screw_pilot_diameter: float = 2.9,
) -> EnclosureDims:
    pcb_clearance = 0.5
    battery_clearance_xy = 1.0
    battery_clearance_z = 2.0

    x_inner_max = PCB_WIDTH / 2 + pcb_clearance
    inner_x = max(battery_length + 6.5, PCB_WIDTH + 11.5)
    x_inner_min = x_inner_max - inner_x
    inner_y = max(PCB_HEIGHT + 2 * pcb_clearance, battery_width + 2 * battery_clearance_xy)
    x_center = (x_inner_min + x_inner_max) / 2

    outer_x = inner_x + 2 * wall_thickness
    outer_y = inner_y + 2 * wall_thickness
    outer_corner_radius = 3.0

    boss_radius = 4.0
    x_boss_left = x_inner_min - wall_thickness + boss_radius
    x_boss_right = x_inner_max + wall_thickness - boss_radius
    y_boss = inner_y / 2 + wall_thickness + 1.6
    boss_positions = (
        (x_boss_left, y_boss),
        (x_boss_right, y_boss),
        (x_boss_left, -y_boss),
        (x_boss_right, -y_boss),
    )

    z_shelf = floor_thickness + battery_thickness + battery_clearance_z
    z_pcb_bottom = z_shelf + tray_thickness + standoff_height
    z_pcb_top = z_pcb_bottom + PCB_THICKNESS

    # Female header + male spacer + XIAO PCB + USB-C half-height
    z_usb_center = z_pcb_top + xiao_header_height + 2.5 + 1.2 + 1.6
    usb_cutout_w = 12.5
    usb_cutout_h = 7.2
    z_base_top = max(z_pcb_top + 19.8, z_usb_center + usb_cutout_h / 2 + 2.4)

    return EnclosureDims(
        battery_length=battery_length,
        battery_width=battery_width,
        battery_thickness=battery_thickness,
        wall_thickness=wall_thickness,
        floor_thickness=floor_thickness,
        lid_thickness=lid_thickness,
        tray_thickness=tray_thickness,
        standoff_height=standoff_height,
        xiao_header_height=xiao_header_height,
        fit_clearance=fit_clearance,
        assembly_gap=assembly_gap,
        screw_pilot_diameter=screw_pilot_diameter,
        pcb_clearance=pcb_clearance,
        battery_clearance_xy=battery_clearance_xy,
        battery_clearance_z=battery_clearance_z,
        x_inner_min=x_inner_min,
        x_inner_max=x_inner_max,
        inner_x=inner_x,
        inner_y=inner_y,
        x_center=x_center,
        outer_x=outer_x,
        outer_y=outer_y,
        outer_corner_radius=outer_corner_radius,
        boss_radius=boss_radius,
        boss_positions=boss_positions,
        z_shelf=z_shelf,
        z_pcb_bottom=z_pcb_bottom,
        z_pcb_top=z_pcb_top,
        z_usb_center=z_usb_center,
        usb_cutout_w=usb_cutout_w,
        usb_cutout_h=usb_cutout_h,
        z_base_top=z_base_top,
        ledge_depth=1.8,
        ledge_y_len=8.0,
        lip_height=2.0,
        lip_wall=1.2,
        screw_clearance_diameter=3.4,
        screw_pilot_depth=10.0,
        standoff_radius=2.9,
        pin_radius=1.45,
        pin_height=2.5,
        boss_socket_diameter=3.4,
        boss_socket_depth=3.0,
        led_peephole_diameter=1.8,
    )


def _sketch_outer_silhouette(dims: EnclosureDims) -> None:
    """Draw the unified 2D outer footprint (main rounded box + 4 corner screw bosses)."""
    with Locations((dims.x_center, 0.0)):
        RectangleRounded(dims.outer_x, dims.outer_y, radius=dims.outer_corner_radius)
    with Locations(dims.boss_positions):
        Circle(radius=dims.boss_radius)


def _build_base_from_dims(dims: EnclosureDims) -> Part:
    with BuildPart() as base:
        # Outer body from 2D sketch union avoids 3D fillets on boss-box seams
        with BuildSketch(Plane.XY):
            _sketch_outer_silhouette(dims)
        extrude(amount=dims.z_base_top)

        # Hollow interior cavity above base floor
        with Locations((dims.x_center, 0.0, dims.floor_thickness)):
            Box(
                dims.inner_x,
                dims.inner_y,
                dims.z_base_top,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )

        # Four support-free 45-degree corner shelf gussets supporting the PCB tray
        for y_start in (-dims.inner_y / 2, dims.inner_y / 2 - dims.ledge_y_len):
            plane_left = Plane.XZ.offset(-y_start)
            with BuildSketch(plane_left):
                with BuildLine():
                    Polyline(
                        (dims.x_inner_min, dims.z_shelf - dims.ledge_depth),
                        (dims.x_inner_min, dims.z_shelf),
                        (dims.x_inner_min + dims.ledge_depth, dims.z_shelf),
                        close=True,
                    )
                make_face()
            extrude(amount=-dims.ledge_y_len)

            with BuildSketch(plane_left):
                with BuildLine():
                    Polyline(
                        (dims.x_inner_max, dims.z_shelf - dims.ledge_depth),
                        (dims.x_inner_max, dims.z_shelf),
                        (dims.x_inner_max - dims.ledge_depth, dims.z_shelf),
                        close=True,
                    )
                make_face()
            extrude(amount=-dims.ledge_y_len)

        # Blind M3 pilot holes in the 4 outer corner screw bosses
        with Locations(
            [(bx, by, dims.z_base_top - dims.screw_pilot_depth) for bx, by in dims.boss_positions]
        ):
            Cylinder(
                radius=dims.screw_pilot_diameter / 2,
                height=dims.screw_pilot_depth + 0.1,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )

        # J_LED screw terminal cutout on +X wall (KF350-3.5-2P)
        with Locations((dims.x_inner_max + dims.wall_thickness / 2, J_LED_Y, dims.z_pcb_top)):
            Box(
                dims.wall_thickness + 1.0,
                9.0,
                10.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )

        # SW2 slide switch through-slot + exterior finger-access recess on -Y wall (SK12D07VG4)
        sw2_z_min = dims.z_pcb_top - 0.4
        sw2_slot_h = 5.6
        sw2_z_center = sw2_z_min + sw2_slot_h / 2
        with Locations((SW2_X, -dims.inner_y / 2 - dims.wall_thickness / 2, sw2_z_min)):
            Box(
                10.0,
                dims.wall_thickness + 1.0,
                sw2_slot_h,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
        recess_depth = 0.8
        with Locations((SW2_X, -dims.outer_y / 2 + recess_depth / 2 - 0.1, sw2_z_center)):
            Box(
                14.0,
                recess_depth + 0.2,
                8.0,
                align=(Align.CENTER, Align.CENTER, Align.CENTER),
                mode=Mode.SUBTRACT,
            )

        # XIAO ESP32-C6 USB-C rounded window on +Y wall
        usb_plane = Plane.XZ.offset(-(dims.inner_y / 2 - 0.5))
        with BuildSketch(usb_plane), Locations((XIAO_X, dims.z_usb_center)):
            RectangleRounded(dims.usb_cutout_w, dims.usb_cutout_h, radius=2.5)
        extrude(amount=-(dims.wall_thickness + 1.0), mode=Mode.SUBTRACT)

    part = base.part
    part.label = "base"
    part.color = Color(BASE_COLOR)
    return part


def _build_pcb_tray_from_dims(dims: EnclosureDims) -> Part:
    tray_x = dims.inner_x - 2 * dims.fit_clearance
    tray_y = dims.inner_y - 2 * dims.fit_clearance
    notch_x_min = dims.x_inner_min + dims.fit_clearance
    notch_x_max = -PCB_WIDTH / 2 - 1.0
    notch_y_min = -6.0
    notch_y_max = 9.5

    with BuildPart() as tray:
        with BuildSketch(Plane.XY.offset(dims.z_shelf)), Locations((dims.x_center, 0.0)):
            RectangleRounded(tray_x, tray_y, radius=1.0)
        extrude(amount=dims.tray_thickness)

        # Battery lead pass-through slot on -X edge aligned under J_BAT (clears corner ledges)
        notch_w = notch_x_max - notch_x_min + 0.5
        notch_h = notch_y_max - notch_y_min
        with Locations(
            (
                notch_x_min - 0.5 + notch_w / 2,
                (notch_y_min + notch_y_max) / 2,
                dims.z_shelf - 0.5,
            )
        ):
            Box(
                notch_w,
                notch_h,
                dims.tray_thickness + 1.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )

        # 4 integral M3 PCB standoffs + alignment pins
        standoff_z0 = dims.z_shelf + dims.tray_thickness
        with Locations([(hx, hy, standoff_z0) for hx, hy in PCB_MOUNTING_HOLES]):
            Cylinder(
                radius=dims.standoff_radius,
                height=dims.standoff_height,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )

        pin_z0 = dims.z_shelf + dims.tray_thickness + dims.standoff_height
        with Locations([(hx, hy, pin_z0) for hx, hy in PCB_MOUNTING_HOLES]):
            Cylinder(
                radius=dims.pin_radius,
                height=dims.pin_height,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )

        top_pin_edges = tray.edges().filter_by(
            lambda e: abs(e.center().Z - (pin_z0 + dims.pin_height)) < 0.05
        )
        chamfer(top_pin_edges, length=0.3)

    part = tray.part
    part.label = "pcb_tray"
    part.color = Color(TRAY_COLOR)
    return part


def _build_lid_from_dims(dims: EnclosureDims) -> Part:
    lip_outer_x = dims.inner_x - 2 * dims.fit_clearance
    lip_outer_y = dims.inner_y - 2 * dims.fit_clearance
    lip_inner_x = lip_outer_x - 2 * dims.lip_wall
    lip_inner_y = lip_outer_y - 2 * dims.lip_wall
    boss_z_min = dims.z_pcb_top + 0.1
    boss_height = dims.z_base_top - boss_z_min

    with BuildPart() as lid:
        with BuildSketch(Plane.XY.offset(dims.z_base_top)):
            _sketch_outer_silhouette(dims)
        extrude(amount=dims.lid_thickness)

        # Inner alignment lip extending down into base cavity
        with (
            BuildSketch(Plane.XY.offset(dims.z_base_top - dims.lip_height)),
            Locations((dims.x_center, 0.0)),
        ):
            RectangleRounded(lip_outer_x, lip_outer_y, radius=1.0)
            RectangleRounded(lip_inner_x, lip_inner_y, radius=0.5, mode=Mode.SUBTRACT)
        extrude(amount=dims.lip_height)

        # Four downward PCB clamping bosses with sockets receiving tray alignment pins
        with Locations([(hx, hy, boss_z_min) for hx, hy in PCB_MOUNTING_HOLES]):
            Cylinder(
                radius=dims.standoff_radius,
                height=boss_height,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )
            Cylinder(
                radius=dims.boss_socket_diameter / 2,
                height=dims.boss_socket_depth,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )

        # 4 M3 through clearance holes in outer corner bosses
        with Locations([(bx, by, dims.z_base_top - 0.5) for bx, by in dims.boss_positions]):
            Cylinder(
                radius=dims.screw_clearance_diameter / 2,
                height=dims.lid_thickness + 1.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )

        # Charge status LED peephole (LED_CHG)
        with Locations((LED_CHG_POS[0], LED_CHG_POS[1], dims.z_base_top - 0.5)):
            Cylinder(
                radius=dims.led_peephole_diameter / 2,
                height=dims.lid_thickness + 1.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )

    part = lid.part
    part.label = "lid"
    part.color = Color(LID_COLOR)
    return part


def build_base(
    battery_length: float = 50.0,
    battery_width: float = 34.0,
    battery_thickness: float = 10.0,
    wall_thickness: float = 2.0,
    floor_thickness: float = 2.0,
    lid_thickness: float = 2.5,
    tray_thickness: float = 1.6,
    standoff_height: float = 3.5,
    xiao_header_height: float = 8.5,
    fit_clearance: float = 0.25,
    assembly_gap: float = 0.2,
    screw_pilot_diameter: float = 2.9,
) -> Part:
    """Build the lower enclosure shell housing the LiPo pouch, PCB tray, and wall cutouts."""
    dims = _compute_dims(
        battery_length=battery_length,
        battery_width=battery_width,
        battery_thickness=battery_thickness,
        wall_thickness=wall_thickness,
        floor_thickness=floor_thickness,
        lid_thickness=lid_thickness,
        tray_thickness=tray_thickness,
        standoff_height=standoff_height,
        xiao_header_height=xiao_header_height,
        fit_clearance=fit_clearance,
        assembly_gap=assembly_gap,
        screw_pilot_diameter=screw_pilot_diameter,
    )
    return _build_base_from_dims(dims)


def build_pcb_tray(
    battery_length: float = 50.0,
    battery_width: float = 34.0,
    battery_thickness: float = 10.0,
    wall_thickness: float = 2.0,
    floor_thickness: float = 2.0,
    lid_thickness: float = 2.5,
    tray_thickness: float = 1.6,
    standoff_height: float = 3.5,
    xiao_header_height: float = 8.5,
    fit_clearance: float = 0.25,
    assembly_gap: float = 0.2,
    screw_pilot_diameter: float = 2.9,
) -> Part:
    """Build the removable separator tray with wire notch and M3 PCB standoffs/pins."""
    dims = _compute_dims(
        battery_length=battery_length,
        battery_width=battery_width,
        battery_thickness=battery_thickness,
        wall_thickness=wall_thickness,
        floor_thickness=floor_thickness,
        lid_thickness=lid_thickness,
        tray_thickness=tray_thickness,
        standoff_height=standoff_height,
        xiao_header_height=xiao_header_height,
        fit_clearance=fit_clearance,
        assembly_gap=assembly_gap,
        screw_pilot_diameter=screw_pilot_diameter,
    )
    return _build_pcb_tray_from_dims(dims)


def build_lid(
    battery_length: float = 50.0,
    battery_width: float = 34.0,
    battery_thickness: float = 10.0,
    wall_thickness: float = 2.0,
    floor_thickness: float = 2.0,
    lid_thickness: float = 2.5,
    tray_thickness: float = 1.6,
    standoff_height: float = 3.5,
    xiao_header_height: float = 8.5,
    fit_clearance: float = 0.25,
    assembly_gap: float = 0.2,
    screw_pilot_diameter: float = 2.9,
) -> Part:
    """Build the screw-on enclosure lid with alignment lip, clamping bosses, and LED peephole."""
    dims = _compute_dims(
        battery_length=battery_length,
        battery_width=battery_width,
        battery_thickness=battery_thickness,
        wall_thickness=wall_thickness,
        floor_thickness=floor_thickness,
        lid_thickness=lid_thickness,
        tray_thickness=tray_thickness,
        standoff_height=standoff_height,
        xiao_header_height=xiao_header_height,
        fit_clearance=fit_clearance,
        assembly_gap=assembly_gap,
        screw_pilot_diameter=screw_pilot_diameter,
    )
    return _build_lid_from_dims(dims)


def build(
    battery_length: float = 50.0,
    battery_width: float = 34.0,
    battery_thickness: float = 10.0,
    wall_thickness: float = 2.0,
    floor_thickness: float = 2.0,
    lid_thickness: float = 2.5,
    tray_thickness: float = 1.6,
    standoff_height: float = 3.5,
    xiao_header_height: float = 8.5,
    fit_clearance: float = 0.25,
    assembly_gap: float = 0.2,
    screw_pilot_diameter: float = 2.9,
    print_layout: bool = False,
) -> Compound:
    """Parametric 3-part enclosure for the zigbee-garland-controller PCB and LiPo battery."""
    dims = _compute_dims(
        battery_length=battery_length,
        battery_width=battery_width,
        battery_thickness=battery_thickness,
        wall_thickness=wall_thickness,
        floor_thickness=floor_thickness,
        lid_thickness=lid_thickness,
        tray_thickness=tray_thickness,
        standoff_height=standoff_height,
        xiao_header_height=xiao_header_height,
        fit_clearance=fit_clearance,
        assembly_gap=assembly_gap,
        screw_pilot_diameter=screw_pilot_diameter,
    )
    base = _build_base_from_dims(dims)
    tray = _build_pcb_tray_from_dims(dims)
    lid = _build_lid_from_dims(dims)

    if print_layout:
        offset = dims.outer_x + 10.0
        tray = Pos(offset, 0.0, -dims.z_shelf) * tray
        tray.label = "pcb_tray"
        tray.color = Color(TRAY_COLOR)
        lid_flipped = Rot(180, 0, 0) * lid
        lid_z_shift = -lid_flipped.bounding_box().min.Z
        lid = Pos(2 * offset, 0.0, lid_z_shift) * lid_flipped
        lid.label = "lid"
        lid.color = Color(LID_COLOR)
    elif assembly_gap != 0.0:
        tray = Pos(0.0, 0.0, assembly_gap) * tray
        tray.label = "pcb_tray"
        tray.color = Color(TRAY_COLOR)
        lid = Pos(0.0, 0.0, assembly_gap) * lid
        lid.label = "lid"
        lid.color = Color(LID_COLOR)

    return Compound(label="zigbee_garland_enclosure", children=[base, tray, lid])
