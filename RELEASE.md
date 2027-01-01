# HC930 LCD Firmware Builder

## Required firmware

- [SMART 4G - 20240729](https://ftp.evolveo.com/digital_camera/strongvision/strongvision-PRO-smart/FW/2022-12%20-RO%20Vodafone%20Update/)
- [PRO 4G - 20230221](https://ftp.evolveo.com/digital_camera/strongvision/strongvision-PRO/FW/2021-11/)

Save the SMART image as FWHC900A(1).bin and the PRO image as FWHC900A(2).bin in Downloads.

## Building the firmware

Run:

    py scripts/build_hc930.py

The modified firmware will appear in Downloads/HC930-built/FWHC900A.bin.

## Expected result

- File size: 30,910,652 bytes
- Modified bytes: 1,227
- SHA-256: 032c0ecf6fad02c2c7c880f32e16f3f46ea709e35813968f3953ffc39ef87e32

Tested on my HC930 SMART camera with the LS23P02T display.

Compatibility with other hardware revisions has not been tested.
