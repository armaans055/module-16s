# Mechanical and thermal study

![Exploded FreeCAD solids rendered with VTK](exploded.png)

## Assembly

FreeCAD 26.3 imports the two KiCad STEP exports directly, using the Open Cascade geometry kernel. The 106 top-level objects include two PCB compounds, 17 JST VH header envelopes (7.1 × 7.86 × 10.9 mm, [JST drawing](https://www.jst-mfg.com/product/pdf/eng/eVH.pdf)), 16 gold transformer envelopes (15.24 × 12.7 × 11.43 mm), 16 ideal Ø21 × 70 mm cylinders at 26 mm pitch, two 6 mm holder plates with Ø21.6 mm bores, 15 links alternating faces along a serpentine path, a 3 mm wall tray and cover. Overall closed envelope is 220 × 160 × 163 mm. Minimum heights of the two imported compounds above the base datum are 91 and 119 mm. The script checks each object for positive volume and valid geometry. Candidate pairs selected by bounding box are intersected and rejected above 0.000001 mm³ of common volume. The check passed for the modeled geometry. It does not test interference within imported PCB compounds.

![Core and top links](core.png)
![Monitor with transformer placeholders](monitor.png)

The assembly is a packaging study. Retention, tray supports, standoffs, fasteners, cell insulation and terminal profiles, weld tabs, fusing, harness, exit penetrations, vent paths, expansion, cooling and shock loads remain open. The transformer boxes represent assumed body envelopes. The CAD omits components absent from the board STEP exports. Do not fabricate from this assembly.

## Thermal finite elements

![Link temperature](temperature.png)

Elmer 26.2 solves steady conduction in a 36 × 10 × 0.5 mm rectangular copper link with constant assumed resistivity 17.2 nΩ m and conductivity 390 W/(m K). A 20 A scenario gives uniform current density 4 A/mm². The resulting 275,200 W/m³ heat source dissipates 49.536 mW. Both complete end faces are held at 25 °C. All other faces are adiabatic. Linear eight-node hexahedral meshes of 360 and 2,880 elements both predict 25.114314 °C peak, matching the one-dimensional analytical rise qL²/(8k). The imposed ideal sinks and uniform current exclude contact resistance, current crowding, cell heat and cooling uncertainty. This benchmark cannot set a safe current rating. The CSV records surface samples.

![One-channel comparison](comparison.png)

The second Elmer case models a 200 × 140 × 1.6 mm homogeneous board with assumed effective isotropic conductivity 10 W/(m K), 25 °C ambient, convection of 8 W/(m² K) on each broad face and adiabatic edges. A 10 × 10 mm full-thickness patch at (75, 67) mm from the upper left dissipates 1 W. White crosses mark channel centers. Only this one patch runs continuously. The 7,000 and 28,000 element meshes give 23.2691 and 23.5147 K/W peak rise per watt. Integrated convection recovers 1 W to within 0.0001 W. The CSV has rows y=0…140 and columns x=0…200 on a 1 mm grid.

Constant material properties make scaling the unit solution linear. At 3.7 V, passive heat equals VI and active heat equals VI times the assumed 20% conversion loss.

| Case | Power | Peak board temperature |
|---|---:|---:|
| Active 100 mA | 74 mW | 26.74 °C |
| Passive 100 mA | 370 mW | 33.70 °C |
| Active 1 A | 740 mW | 42.40 °C |

At matched current the modeled active circuit produces a fifth of the temperature rise. The tenfold current increase doubles the rise versus 100 mA passive. This is an idealized comparative study with equal heat footprints. It excludes converter junctions, individual copper layers, actual duty cycles, enclosure airflow and neighboring heat sources. It is independent of the dynamic pack simulation.

## Finned cover

The 220 × 160 mm lid has 14 integral ribs. Each is 200 mm long, 2 mm wide and 15 mm high. They run parallel to the x axis and leave 9 mm clear between ribs. Rib pitch is 11 mm. The cover spans z = 145–163 mm. Keep the 15 mm rib space and air passages clear. The CAD script checks that the lid is one solid of 189,600 mm³. At an assumed aluminum density of 2,700 kg/m³ this is 512 g, 227 g above the original flat plate. Confirm extrusion or machining tolerances, orientation, debris ingress, lid stiffness and mounting loads before fabrication.

## Cover heat paths

The 106 modeled objects include twelve stepped dielectric posts, twelve compliant pads and twelve lid bond layers. The aluminum cover uses a 3 mm base and integral straight fins. The posts are aluminum nitride with 8 × 5.5 mm shafts at Q101 and 5.5 × 8 mm shafts at R31–34 and 6 × 6 mm shafts at R102 and R104 and smaller rectangular contact tips. All contact stacks include a 0.4 mm compressed insulating pad and a 0.1 mm bond layer. The table lists package centers in the tray frame and dimensions of each individual tip in millimeters.

Q101 and R31–34 each receive two separate pad, post and bond paths. At Q101, A and B tips sit 1.55 mm on either side of center along y, A toward positive y. At each clamp the tips are offset ±1.45 mm along x, A toward negative x. The corresponding shafts are offset ±3.10 mm along the same axes. Shaft faces have a 0.70 mm gap. Pad gaps are 0.50 mm at Q101 and 0.40 mm at each clamp. R102 and R104 each retain a single central path. The pairs share the component surface and lid. Lid deflection or package damage can disable both paths at once. The model treats each ceramic post as an individual solid with its own bond.

| Contact | Center x, y | Package top z | Tip width × depth × height | Shaft height |
|---|---:|---:|---:|---:|
| Q101 | 1, −58 | 96.1 | 3 × 2.6 × 4.5 | 43.9 |
| R31 | −79, 64 | 95.0 | 2.5 × 2.5 × 13 | 36.5 |
| R32 | −29, 64 | 95.0 | 2.5 × 2.5 × 13 | 36.5 |
| R33 | 21, 64 | 95.0 | 2.5 × 2.5 × 13 | 36.5 |
| R34 | 71, 64 | 95.0 | 2.5 × 2.5 × 13 | 36.5 |
| R102 | 11, −52.5 | 95.0 | 4 × 1.8 × 4.5 | 45.0 |
| R104 | 11, −59.8 | 95.0 | 4 × 1.8 × 4.5 | 45.0 |

The interface candidate is [Henkel BERGQUIST GAP PAD TGP 7000ULM](https://next.henkel-adhesives.com/us/en/products/thermal-management-materials/central-pdp.html/bergquist-gap-pad-tgp-7000ulm/114384IB.html), a nominal 0.020 inch sheet with 7 W/(m K) published conductivity. Compression from 0.508 to 0.400 mm corresponds to 21.3%. This target requires controlled stack tolerances and force verification. The CAD represents installed thickness. The thin pad alone cannot establish reinforced insulation.

The eight taller clamp tips clear their adjacent transformer envelopes. All shafts remain outside the upper PCB footprint and terminate at the cover underside through adhesive. The clearance check tests actual overlapping volume of the imported solids against the added parts. Verify tolerances, insulating path lengths, material certificates, stack pressure, adhesive retention and connector access separately. The drawing does not provide a clamping or fastening design.

![Thermal posts with cover and tray hidden](bridge.png)

See the [coupled thermal model](../thermal/README.md) for the lid boundary, interface assumptions, loss-of-contact cases and temperature maps.

## Reproduce

Run from this folder with both board STEP files in ../boards. Set MESH_CACHE to an empty writable scratch directory. Run assembly.py with FreeCAD 26.3 bundled Python. The fallback without STEP files uses plain board envelopes. Run render.py with Python 3.10 and VTK 9.3.1. The images use tessellated CAD solids with component colors and display offsets. The saved STEP and FCStd retain assembled positions.

For the thermal scripts set ELMER_HOME to the Elmer 26.2 installation and add its bin directory to PATH. Use Python 3.10, NumPy 2.2.6, VTK 9.3.1 and Matplotlib 3.10.9. Run thermal.py and board.py separately. They construct structured meshes in temporary directories, invoke ElmerSolver with the adjacent SIF files, read nodal temperatures, test numerical checks and export CSV and PNG results. The SIF heat source is specific power in W/kg.

### Contact fit and tolerance limits

The centered footprints fit inside the minimum published package outlines. The [FZT653 SOT223 drawing](https://www.diodes.com/datasheet/download/FZT653.pdf#page=6) distinguishes the molded body from the wider leads. The resistor dimensions use the [TE CRGH2512 drawing](https://www.ic-components.ru/files/97/CRGH2512F107R.pdf#page=1) and [Yageo RC2010 dimensions](https://robu-prod-media.s3.ap-south-1.amazonaws.com/uploads/2024/07/C87044.pdf#page=4). Confirm the exact delivered package revisions.

| Package | Minimum outline x × y, mm | Combined tip envelope, mm | Centered edge margin x / y, mm |
|---|---:|---:|---:|
| Q101 | 3.30 × 6.30 | 3.00 × 5.70 | 0.150 / 0.300 |
| R31–34 | 6.25 × 3.05 | 5.40 × 2.50 | 0.425 / 0.275 |
| R102 and R104 | 4.90 × 2.35 | 4.00 × 1.80 | 0.450 / 0.275 |

Run `python contact_fit.py` for the translation sensitivity in contact_fit.csv. A 0.10 mm displacement on each axis retains only 0.05 mm at Q101's narrow edge. At 0.20 mm, Q101 overhangs by 0.05 mm. Those offsets illustrate sensitivity and do not represent measured manufacturing tolerances. Centered fit does not guarantee full flat area. The resistor tips can cross the metallized end regions, and molded tapers, edge radii, height variations and surface markings may reduce contact. Check supplier drawings, solder lift, positional registration, pad die-cut tolerance and installed compression on actual samples.

The nominal pad compression stroke is just 0.108 mm. The representative resistor body height tolerance alone can approach ±0.10 mm before lid deflection, adhesive thickness or package placement effects. The STEP shapes do not establish contact pressure, adhesion, lateral pad expansion or maintained separation after compression. The 0.40 and 0.50 mm tip gaps are mechanical gaps between dielectric parts. They are not electrical clearance ratings. Independent pads and bonds reduce sensitivity to one detached post while common lid motion can unload multiple contacts. Validate pressure distribution and insulation under compression and cycling before any physical use.
