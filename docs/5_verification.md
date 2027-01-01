# Did anything actually change?

That was my first thought when I saw the patched file. It was exactly the same size as the original PRO 4G firmware, down to the last byte. Even the version number was still `4G ProA_20230221`.

A byte-by-byte comparison showed 1,227 differences. There were 601 in partition 3, another 601 in partition 9 and just 25 in partition 7, where I changed the Linux display settings.

The funny thing is, you can still find both original PRO display tables in the patched file. I left them where they were.

In partitions 3 and 9, I found enough unused space at offset `0x700` to fit a copy of the SMART table. That is why the file stayed the same size. What mattered was where the firmware looked for the commands to start the display.
