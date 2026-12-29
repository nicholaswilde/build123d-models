# :bulb: Zigbee Garland Enclosure

Parametric 3-part enclosure (base shell, removable PCB separator tray, and screw-on lid) for the `zigbee-garland-controller` PCB (`45mm × 35mm × 1.6mm`) from [`nicholaswilde/tscircuit-boards`](https://github.com/nicholaswilde/tscircuit-boards) with a stacked `103450` LiPo battery bay.

## :clipboard: Specifications

| Property | Value |
| :--- | :--- |
| Outer Dimensions (closed) | `60.5mm × 51.2mm × 43.2mm` (includes `0.2mm` assembly seam) |
| Target PCB | `zigbee-garland-controller` (`45mm × 35mm × 1.6mm`, 4× M3 at `(±19, ±14)`) |
| Default Battery Bay | `103450` 2000mAh LiPo pouch (`50mm × 34mm × 10mm`, stacked beneath PCB) |
| Parts | `base`, `pcb_tray`, `lid` (all support-free with `print_layout=True`) |
| Wall / Floor / Lid | `2.0mm` / `2.0mm` / `2.5mm` (`1.6mm` separator tray) |
| Fasteners | 4× M3 screws (corner `Ø2.9mm` blind pilot holes, `Ø3.4mm` lid clearance) |
| Cutouts | `J_LED` (`+X`), `SW2` (`-Y` with recess), XIAO USB-C (`+Y`), `LED_CHG` peephole (`+Z` lid) |
| Primary Export | STEP (`.step`) |

## :wrench: Hardware & Assembly Notes

- **Battery bay:** All four PCB mounting holes sit inside the `50mm × 34mm` pouch footprint, so the battery drops into the lower bay (`Z = 2.0–12.0mm`) and the `pcb_tray` rests above it on four 45° corner shelf gussets (`Z = 14.0mm`). Route the JST-PH battery lead up through the `-X` tray notch directly to `J_BAT`.
- **PCB mounting:** Seat the controller PCB onto the four `Ø5.8mm` tray standoffs and `Ø2.9mm` alignment pins; downward clamping bosses on the lid mate with the pins when closed.
- **Closure:** Fasten the lid with four M3 self-tapping/machine screws into the outer corner bosses.
- **Parametric options:** Override `battery_length`, `battery_width`, `battery_thickness` (e.g., `6.0` for a `603450` cell), `screw_pilot_diameter` (e.g., `4.0` for heat-set inserts), or `print_layout=True` for flat support-free printing.

## :eyes: Previews

=== "Isometric"

    ![Zigbee Garland Enclosure isometric view](../assets/models/zigbee_garland_enclosure/iso.svg){ .model-diagram }

=== "Top"

    ![Zigbee Garland Enclosure top view](../assets/models/zigbee_garland_enclosure/top.svg){ .model-diagram }

=== "Front"

    ![Zigbee Garland Enclosure front view](../assets/models/zigbee_garland_enclosure/front.svg){ .model-diagram }

=== "Interactive 3D"

    <div class="model-viewer-frame">
      <div class="model-viewer-actions">
        <button type="button" class="md-button" data-model-viewer-fullscreen aria-pressed="false">Full page</button>
        <a class="md-button" href="../viewer/zigbee_garland_enclosure.html" target="_blank" rel="noopener noreferrer">Open in new tab</a>
      </div>
      <iframe class="model-viewer" src="../viewer/zigbee_garland_enclosure.html" title="Zigbee Garland Enclosure interactive 3D viewer" loading="lazy" allowfullscreen></iframe>
    </div>

## :inbox_tray: Downloads

- [STEP (`zigbee_garland_enclosure.step`)](../assets/models/zigbee_garland_enclosure/zigbee_garland_enclosure.step) — primary format for 3D printing prototype services
- [3MF (`zigbee_garland_enclosure.3mf`)](../assets/models/zigbee_garland_enclosure/zigbee_garland_enclosure.3mf) — mesh format for local slicers
- [STL (`zigbee_garland_enclosure.stl`)](../assets/models/zigbee_garland_enclosure/zigbee_garland_enclosure.stl) — high-resolution mesh export

## :package: Source Files

- [model.py](https://github.com/nicholaswilde/build123d-models/blob/main/models/zigbee_garland_enclosure/model.py)
- [test_model.py](https://github.com/nicholaswilde/build123d-models/blob/main/models/zigbee_garland_enclosure/test_model.py)
- [zigbee-garland-controller PCB](https://github.com/nicholaswilde/tscircuit-boards/blob/main/boards/zigbee-garland-controller/index.circuit.tsx)
