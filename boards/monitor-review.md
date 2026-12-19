# Monitor integration review

**Hold fabrication and energization.** This review covers one 16S module at 4.2 V maximum per cell. The preliminary [parts estimate](monitor-bom.csv) covers placed references only. USD extensions use the cited per-piece prices and break quantities, then round the grand total once. They exclude harnesses, PCB, assembly, minimum order constraints, tax and freight. Distributor pages change. Qualification for vehicle use remains open.

## Net and package checks

- A programmatic check of monitor.json covered all 16 repeated LT8584 pin lists, transformer winding assignments, rectifier and snubber polarities, clamp RC pairs, differential sense capacitors and all 17 tap resistors. It checks design intent only. Confirm physical pad numbers and copper against the schematic and actual component orientation.
- [ADI LTC6813-1](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc6813-1.pdf), pp. 3, 85, 88. U17 uses V+ on 1, C18/C17/C16 on 2/4/6 sharing CELL16_SENSE, S18/S17 open on 3/5, C0 on 38, V− on 59/60/65 and isoSPI mode on 55. Pairs 61/62 and 63/64 are IM/IP in that order. Firmware must mask channels 17–18 and retain open-wire detection on the 16 installed cells. Check the 5.74 mm square exposed-pad recommendation and paste apertures.
- [ADI LT8584](https://www.analog.com/media/en/technical-documentation/data-sheets/8584fb.pdf), pp. 9, 14, 20–23, 34. Local return includes exposed pad 17. DIN on 7 is active low. OUT on 8 requires compensation and reports temperature in simple mode. Confirm the 2.94 × 3.58 mm exposed-pad recommendation and underside keepout. Place the input ceramic at the primary switching loop. Verify effective capacitance after DC bias and provide separate VIN bypass if the bulk ceramic is remote.
- [Coilcraft drawing 1075](https://www.coilcraft.com/getmedia/41cf370b-ca0e-45a1-85d9-79ab5fb1ad0e/na5743.pdf). Parallel 1/2 to cell positive and 3/4 to SW. Dotted secondary 8 returns to B0 and 5 drives the output diode anode. Pins 6/7 have no winding connection. Verify the custom land pattern, dot, courtyard and assembly model.

## Component stress

The rectifier sees approximately 67.2 + 4 × 4.2 = 84 V in normal reverse operation. ADI p. 21 calls for reverse rating above 4 × (50 + 4.2) = **216.8 V** for overvoltage protection events. Use the 400 V ES1G for D1–D16. The 200 V ES1D is a candidate only for the primary clamp. Check recovery, pulse current and heating with actual vendor models. The [simulation](../spice/README.md) uses generic diodes and a stiff stack. Its 1 µF output case remains a reference simulation.

Each channel now has two nominal 1 µF 250 V output ceramics. Check capacitance at bias against the 0.694 µF isolated-case estimate at 48 V. Re-run the converter with the fitted parts, harness and an open stack return. Verify the clamp resistor under pulsed loads. The earlier sweep reached 0.792 W.

## Integration

The V+ input network, DRIVE pass stage, VREG bypass, references, bias, watchdog, isoSPI magnetics and probe inputs are placed and routed. J1 runs from tap 8 down to 0 and J2 from 16 down to 9. Keep these sense leads independent of the J11 through J26 donor leads to the cell terminals. J3 returns secondary current to the stack. Source fuses are external. Verify tap insertion order, fault currents, protection leakage, shutdown and transformer polarity before any physical use.
