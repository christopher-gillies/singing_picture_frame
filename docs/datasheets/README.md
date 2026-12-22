# Datasheets

Copies of the makers' documents, so they stay available. Each belongs to its maker
and is not covered by this repository's license. The links are where each came from.

| File | Part | Used for |
|---|---|---|
| [ATmega328P.pdf](ATmega328P.pdf) ([source](https://ww1.microchip.com/downloads/en/DeviceDoc/Atmel-7810-Automotive-Microcontrollers-ATmega328P_Datasheet.pdf)) | The Nano's microcontroller | The section numbers cited in [`v2_bare/`](../../v2_bare/README.md) are from this copy. It is the automotive edition, which covers only this chip; the [family datasheet](https://ww1.microchip.com/downloads/aemDocuments/documents/MCU08/ProductDocuments/DataSheets/ATmega48A-PA-88A-PA-168A-PA-328-P-DS-DS40002061B.pdf) (33 MB, so only linked) has the same registers under other section numbers |
| [DFPlayer-Mini.pdf](DFPlayer-Mini.pdf) ([source](https://image.dfrobot.com/image/data/DFR0299/DFPlayer%20Mini%20Manul.pdf)) | DFPlayer Mini MP3 module | Pins (2.2), serial messages (3.1–3.4), wiring with the 1 kΩ resistor (4.1) |
| [DFPlayer-Mini-dimensions.jpg](DFPlayer-Mini-dimensions.jpg) ([source](https://dfimg.dfrobot.com/wiki/20532/DFR0299_mp3-player-module_dimension_v1.1.jpg)) | DFPlayer Mini | PCB socket spacing |
| [Arduino-Nano.pdf](Arduino-Nano.pdf) ([source](https://docs.arduino.cc/resources/datasheets/A000005-datasheet.pdf)) | Arduino Nano | Size and pins |
| [Arduino-Nano-schematic.pdf](Arduino-Nano-schematic.pdf) ([source](https://www.arduino.cc/en/uploads/Main/ArduinoNano30Schematic.pdf)) | Arduino Nano 3.0 | Which chip pin each Nano pin goes to |
| [CH340.pdf](CH340.pdf) ([source](https://cdn.sparkfun.com/assets/5/0/a/8/5/CH340DS1.PDF)) | USB chip on Nano clones | USB serial port |
| [AO3401A.pdf](AO3401A.pdf) ([source](https://www.aosmd.com/pdfs/datasheet/AO3401A.pdf)) | Q1 on the PCB | Power switch |
| [SS8550.pdf](SS8550.pdf) ([source](https://www.onsemi.com/pdf/datasheet/ss8550-d.pdf)) | Q1 on the breadboard | Power switch. This is onsemi's SS8550; S8550s from other makers can differ, so check yours |
| [2N3904-MMBT3904.pdf](2N3904-MMBT3904.pdf) ([source](https://www.onsemi.com/pdf/datasheet/pzt3904-d.pdf)) | Q2, breadboard and PCB | Holds the power on |
| [1N4148.pdf](1N4148.pdf) ([source](https://www.vishay.com/docs/81857/1n4148.pdf)) | D1, D2 on the breadboard | Keep the button's two jobs apart |
| [1N4148W.pdf](1N4148W.pdf) ([source](https://www.diodes.com/assets/Datasheets/ds30086.pdf)) | D1, D2 on the PCB | The same |
| [B3F-button.pdf](B3F-button.pdf) ([source](https://omronfs.omron.com/en_US/ecb/products/pdf/en-b3f.pdf)) | SW1 on the PCB (B3F-4055) | Push button |

Parts JLCPCB fits may come from another maker than the datasheet here.

**Not included**, because no PDF could be downloaded. These are the shop pages for the
exact parts on the PCB:
[C1 capacitor](https://www.lcsc.com/product-detail/C2858857.html),
[J6 screw terminal](https://www.lcsc.com/product-detail/C474881.html),
[J8 speaker socket](https://www.lcsc.com/product-detail/C131337.html),
[J1/J2](https://www.lcsc.com/product-detail/C22373901.html),
[J3/J4](https://www.lcsc.com/product-detail/C22373894.html) and
[J5/J7](https://www.lcsc.com/product-detail/C32713268.html) pin headers.
The speaker and the 3 × AA holder are generic parts with no known datasheet.
