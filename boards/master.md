# Master board review

120 × 90 mm, four copper layers. See [DRC](master.rpt), [ERC](master.erc) and [signal lengths](master_lengths.csv).

![KiCad render](master.png)

## Interfaces

- U1 [STM32G474RET6](https://www.st.com/en/microcontrollers-microprocessors/stm32g474re.html) assigns PA11/PA12 to FDCAN RX/TX, PA4 through PA7 to SPI1 with GPIO CS, PA0 and PA1 to shunt outputs, PC0 through PC2 to coil commands and PC3 to interlock feedback. SWD uses PA13/PA14. Confirm clock budget, alternate functions and sampling skew before firmware integration.
- U2 [TCAN1042HGV-Q1](https://www.ti.com/product/TCAN1042HGV-Q1) has separate 5 V and 3.3 V supplies. Fit R1 only at a terminated end. Verify resistor pulse and fault ratings, measure connector clamp response, and resolve cable shielding and ground offset.
- U3 [LTC6820](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc6820.pdf) is strapped for SPI master-side operation, mode 0. The nominal 2 kΩ bias chain uses a 787 Ω lower leg. MSTR now uses the 5 V VDD rail. VDDS remains 3.3 V. J3 is on the cable side of T1. D4 now uses the lower-capacitance CDSOD323-T05LC. Validate the transformer, impedance, polarity, termination and common-mode transient immunity together.
- U4 [AMC1300B](https://www.ti.com/product/AMC1300) accepts an external isolated rail plus a Kelvin shunt pair at J4. J4 pins 2 and 3 are Kelvin sense. Pin 4 is the isolated supply return. The 10 Ω legs and 1 nF differential capacitor give a nominal 7.96 MHz pole. This is a radio-frequency input filter. Specify ADC anti-alias filtering separately. For a hypothetical external 1 mΩ shunt at 20 A, the input is 20 mV and dissipation 0.4 W. Confirm package lands, shunt rating, offset, isolation and gain over temperature.
- U5 [ULN2003A](https://www.ti.com/product/ULN2003A) reserves three low-side channels at J5 for negative, precharge and positive coils. COM returns to the coil rail. Verify actual pull-in and release currents, logic drive margin at 3.3 V, flyback release time, thermal limits and fault protection. High-current contacts and precharge resistor are off board. J8 takes externally isolated, scaled bus and pack measurements only. Never apply pack voltage. J9 takes auxiliary feedback. Validate feedback polarity and thresholds.
- J6 is a simple current-limited loopback with a pull-down. Shorts to supply can falsely indicate continuity. Independent shutdown, watchdog, monitored dual-channel interlock and diagnostics remain open. J1 assumes external protected and regulated supplies. Pin headers are mechanical placeholders.

