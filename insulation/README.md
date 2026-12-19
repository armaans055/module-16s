# Routed insulation review

The shortest measured separation across the three main isolation interfaces is **6.860 mm on the master isoSPI front copper**. All 236 monitor near-pair checks exceed their electrical-spacing screens. The smallest nominal margin is **0.010 mm** at C101 and C102. Obtain fabrication tolerances and review component-level insulation before releasing hardware.

![Shortest front-face copper paths, measured from KiCad polygons](barriers.png)

| Interface | Front copper / planar path | Back copper / planar path | Front lands | All-layer XY projection |
|---|---:|---:|---:|---:|
| Monitor cable ↔ module | 7.110 mm | 20.587 mm | 7.110 mm | 5.555 mm |
| Master cable ↔ logic | 6.860 mm | 15.112 mm | 6.860 mm | 6.080 mm |
| Master shunt ↔ logic | 8.475 mm | 14.049 mm | 8.850 mm | 8.050 mm |
| Master cable ↔ shunt | 35.330 mm | 50.412 mm | 35.330 mm | 35.330 mm |

[Barrier endpoints](barriers.csv) include X and Y in KiCad board coordinates. For each exterior face the tool checks whether the shortest copper-to-copper segment stays inside the board profile including declared non-plated cutouts. All eight segments lie on the planar substrate. With no credit for mask, no fitted parts and a flat insulating surface, these straight paths estimate both same-face clearance through air and creepage over the board. The projection collapses all copper layers into one plane to expose buried encroachment. Its result is a separate layout diagnostic.

## Voltage and geometry assumptions

The calculation uses [IPC-2221B §6.3, Table 6-1](https://studylib.net/doc/27041705/ipc-2221b-generic-standard-on-printed-board-design-2nd) as an electrical-spacing screen at elevations up to 3050 m. It assigns a provisional 100 V differential to isolation interfaces. This covers a single 67.2 V module under the stated screen. A complete vehicle pack may require much greater insulation. Verify the applicable controlled standard and assembled system voltage.

| Differential band | Internal B1 | External B2 design floor | Uncoated assembly lands A6 |
|---|---:|---:|---:|
| Above 30 through 50 V | 0.10 mm | 0.64 mm | 0.40 mm |
| Above 50 through 100 V | 0.10 mm | 0.64 mm | 0.50 mm |
| Above 100 through 150 V | 0.20 mm | 0.64 mm | 0.80 mm |

The script applies the B2 screen to all outer copper, including pads. It also tests pad pairs separately against A6. It treats gaps within 0.002 mm of each target as borderline. This numerical allowance covers polygon approximation only. No fabrication margin is embedded.

For the monitor, 16 cells at 4.2 V define the tap voltages. SW spans local negative through local negative plus 29.5 V from the [snubber simulation](../spice/na5743.log). The rectifier anode spans −16.8 to +68.5 V using a 1:4 transformer and a 1.3 V forward-drop allowance. Local support nets use 0–6 V. Four equal 220 Ω collector resistors drop 0 or 7.7 V each in the run envelope and 16.8 V each with the collector capacitor initially discharged. The screen assumes V+ already at stack potential. This bounds a specific charging condition and omits other hot-plug sequences.

[Monitor near pairs](monitor-pairs.csv) records the closest approach per net pair, layer and subset for differences above 30 V within 0.802 mm. All 236 checks exceeded their thresholds. The [collector pour gaps](collector.csv) measure 0.79948 to 0.80050 mm after applying the new 0.8 mm rule, within polygon resolution. Pairs farther away exceed the largest threshold in these bands. C101 and C102 each have a 0.650 mm gap to stack ground. ISOSPI_A_P approaches VPLUS_FILTERED at 0.6525 mm. Confirm etch, solder and registration allowances at these sites. Earlier iterations flagged the collector-feed region and the ISO trace beside U17. The [current input hashes](inputs.json) identify the spreader revision.

## Boundaries and open decisions

The master shunt group contains +5V_ISO, GND_ISO, SHUNT_P, SHUNT_N, IN_P and IN_N. Cable groups include the two connector nets and the cable-side transformer center tap. All other copper belongs to the local board domain. The master assumes external isolation and scaling of the voltage-sense inputs. The monitor pair sweep excludes unconnected pads with unknown potential and the isolated cable, which is assessed separately. Floating metal can shorten effective paths. The [Bourns transformer](https://bourns.com/docs/product-datasheets/sm91502ala.pdf) has functional insulation. Assess its package and the [shunt amplifier](https://www.ti.com/product/AMC1300) independently.

A final safety review needs pollution degree, material tracking index, altitude, overvoltage category, working and impulse voltages and the required insulation class. Include fitted leads, solder fillets, connector contacts, hardware, board edges, drilled barrels, enclosures, contamination, coating qualification and laminate dielectric withstand. The analysis excludes through-thickness breakdown, three-dimensional paths, single faults, dynamic common-mode stress, fast overshoot and an open flyback output. It cannot establish safety certification.

## Reproduce

Use KiCad 10 Python with pcbnew for extraction and a host Python environment with Shapely 2.1.2 and Matplotlib. Refill zones before measuring. From this directory run the following with the KiCad interpreter path substituted.

```powershell
python check.py "C:\path\to\KiCad\bin\python.exe"
python -B plot.py "C:\path\to\KiCad\bin\python.exe"
```

The extractor polygonizes pads, tracks and vias with 1 µm outward error settings. It reads the saved zone fills on every copper layer, repairs KiCad's linked polygon outlines, and computes nearest boundary points using GEOS through Shapely. The metadata stores each PCB file's SHA-256 and polygon entry count. Recheck the measurements after any board revision.

