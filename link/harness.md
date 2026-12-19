# 10 m harness for isolated bench testing

**Use the 500 kHz default for routine work.** The 1 MHz range build is an output-inhibited experiment with a hard 1 µs minimum period. Acceptance requires an actual harness, a qualified clock and a scope test of both receive paths. The design is for fixed bench use. It has no vehicle vibration, insulation, flex, ESD or safety qualification.

## Cable and termination

Select [SAMM C6A-SFTP-SLD-BU-DCA-500M](https://telecom.samm.com/Data/EditorFiles/Datasheets/9-copper-network-products/Category-6A-SFTP-23AWG-500MHz-LSZH-Data-Cable-Dca.pdf), 23 AWG solid Cat6A S/FTP. The ordering code identifies a 500 m reel. Source a traceable cut length. Use one intact pair for IP and IM. Label both ends and verify J3.1 → J101.1 and J3.2 → J101.2 electrically. The master end is unkeyed.

| Element | 2 m regression | 10 m range |
|---|---:|---:|
| Main cable maximum | 1.80 m | 9.80 m |
| Stranded 24 AWG twisted tail at each end | 0.10 m | 0.10 m |
| Total maximum tip-to-tip | 2.00 m | 10.00 m |
| Main conductor loop resistance ceiling at 0.15 Ω/m | 0.270 Ω | 1.470 Ω |
| Combined loop ceiling including tails and transitions | 0.470 Ω | 1.670 Ω |
| Nominal main pair capacitance, 42 pF/m | 75.6 pF | 411.6 pF |
| Main cable maximum one-way delay at 4.30 ns/m | 7.74 ns | 42.14 ns |
| Assembled one-way delay acceptance limit | 10.82 ns | 45.22 ns |
| Main 100 MHz maximum insertion loss | 0.344 dB | 1.872 dB |
| Assembled 100 MHz loss target | 0.544 dB | 2.072 dB |

Use the two distinct receptacles below. Do not force a 2.50 mm XH housing onto the 2.54 mm master header or crimp solid installation wire directly into small stranded-wire contacts.

- Master J3 uses a Samtec TSW-102-07-G-S header. A candidate socket for its 0.64 mm square pins is [Harwin M20-1060200](https://www.harwin.com/products/M20-1060200) with two [M20-1180042](https://www.harwin.com/products/M20-1180042) contacts. Check insertion depth, retention and mating plating on the actual assembly.
- Monitor J101 uses B2B-XH-A. Use [JST XHP-2 with SXH-001T-P0.6](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf). Select stranded wire and insulation diameter within the contact drawing. Use the manufacturer's crimp process and pull test.
- Use two insulated, strain-relieved, impedance-controlled transitions qualified for 23 AWG solid to 24 AWG stranded. Include adapters, exposed pair and all tails in the length and delay budget. Keep twists close to contacts. Provide strain relief independent of both headers. A candidate is [IDC 894162](https://uk-store.netceed.com/amfile/file/download/file/15509/product/64516/) for 22–26 AWG solid or stranded conductors. Confirm actual retention, strain relief, continuity and RF performance before accepting it. Keep unused pairs individually insulated. Prevent the shield or drain from bridging stack and logic returns. Establish a chassis bonding scheme during EMC qualification.
- Maintain at least 59.2 mm bend radius during installation and 29.6 mm during stationary operation. The cable data sheet specifies installation from 0 to 50 °C and service from −20 to 60 °C. Those limits do not qualify either board.

## Acceptance tests

1. Before mating, check pin order, continuity, shorts and insulation from shield and unused conductors. Measure the end-to-end loop with a four-wire instrument and fixture resistance removed.
2. Use calibrated differential TDR or a 100 Ω differential fixture with VNA de-embedding. Include both adapter transitions. Check the pair at 95–105 Ω at 100 MHz. Check actual insertion loss against 0.059, 0.150 and 0.191 dB/m at 10, 62.5 and 100 MHz respectively, multiplied by trunk length plus 0.20 dB total transition allowance. Record discontinuities, group delay and reflections across the pulse spectrum. Reject excess loss, incorrect polarity or any measured one-way delay over the assembled limit including uncertainty.
3. The data sheet bounds propagation at 430 ns/100 m, conductor resistance at 75 Ω/km each and impedance at 100 ±5 Ω at 100 MHz. The capacitance is nominal only. Check deviations using the impedance and flight-time measurements. Tail propagation of 5.4 ns/m, 1 ns delay per transition, combined 0.20 Ω extra loop resistance and 0.20 dB extra loss are design allocations. They require actual assembly measurements.
4. With isolated signal fixtures and no energized traction hardware, confirm the shortest SCK period exceeds or equals 1000 ns including measurement uncertainty, jitter and drift. Measure CS lead and hold, MISO rise and setup, and receiver crossings in both directions. Check 40 ns and 120 ns half-pulse stresses against 35 ns and 110 ns screens. Exercise wake, repeated commands, PEC error handling, disconnection and both cable lengths. Capture traces and failure counts before claiming hardware operation.
5. A 1 MHz nominal request cannot tolerate positive frequency error at this device limit. A qualified source capped below the limit or a slower profile is required. A conservative end-to-end threshold proxy still requires 1014.40 ns at 10 m. The 500 kHz default clears both checks. Reserve 1 MHz for characterization with the specified clock controls. Do not infer an operating guarantee from the cable-only margin.
