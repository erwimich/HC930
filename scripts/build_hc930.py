"""Rebuild the HC930 PRO firmware with the SMART LS23P02T display settings.
Put the two originals in Downloads.
The result goes in Downloads/HC930-built/FWHC900A.bin.
The offsets below apply only to the two builds identified by the hashes (visit identify_firmware.py for that or something).
"""

import argparse
import os
import tempfile
from hashlib import sha256
from pathlib import Path
from struct import pack_into, unpack_from
from zlib import crc32

SMART_SHA = "91b5c0159457c3a600560b3dd22be06ce235c700203fa02298cf6cc34569dc63"
PRO_SHA = "6ec95058119c3d2fa598b8b178fa082c986eb260645976cee5770059f9bda8c3"
BUILT_SHA = "032c0ecf6fad02c2c7c880f32e16f3f46ea709e35813968f3953ffc39ef87e32"

# Partition: load address, SMART descriptor, PRO descriptor, PRO MIPS code.
LCD = {
    3: (0x02700000, 0x16A554, 0x16A578, 0x169FBC),
    9: (0x00400000, 0x807758, 0x827420, 0x76522C),
}
TABLE_OFFSET = 0x700


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_original(path, expected):
    data = path.read_bytes()
    require(sha256(data).hexdigest() == expected,
            f"Wrong firmware or damaged input: {path}")
    return data


def partitions(image):
    """Return views so edits to a PRO partition go straight into copy."""
    view = memoryview(image)
    table, count, size = unpack_from("<3I", view, 0x14)
    require((table, count, size) == (0x80, 7, len(image)), "Unexpected header")
    parts = {}
    for i in range(count):
        start, length, pid = unpack_from("<3I", view, table + 12 * i)
        require(start + length <= size, f"Bad partition {pid}")
        parts[pid] = view[start:start + length]
    return parts


def update_checksum(data, field):
    """Novatek's 16-bit sum includes each little-endian word's index."""
    require(len(data) % 2 == 0, "Odd checksum region length")
    pack_into("<H", data, field, 0)
    words = len(data) // 2
    word_sum = sum(data[::2]) + 256 * sum(data[1::2])
    index_sum = words * (words - 1) // 2
    pack_into("<H", data, field, -(word_sum + index_sum) & 0xFFFF)


def lcd_table(part, base, descriptor):
    # The descriptor points to the first entry, just after the 8 marker.
    first, count = unpack_from("<II", part, descriptor)
    start = first - base - 8
    end = first - base + 8 * count
    require(0 <= start < end and end + 0xDC == descriptor, "Bad LCD table range")
    require(unpack_from("<II", part, start) == (0x40000000, 1), "Bad LCD marker")
    # The panel settings follow the table. The differing field is 8 bytes in.
    return start, count, part[start:end], end + 8


def address_instructions(address):
    # MIPS lui v0, high / addiu v0, v0, low. The low immediate is signed.
    high = ((address + 0x8000) >> 16) & 0xFFFF
    return 0x3C020000 | high, 0x24420000 | (address & 0xFFFF)


def patch_lcd(smart, pro, base, smart_desc, pro_desc, code):
    _, count, table, smart_field = lcd_table(smart, base, smart_desc)
    old_start, _, _, pro_field = lcd_table(pro, base, pro_desc)
    require(count == 73 and len(table) == 592, "Unexpected SMART table")
    require(unpack_from("<II", pro, code) == address_instructions(base + old_start),
            "Unexpected PRO table reference")

    # Put the SMART table in existing padding. Leave the old PRO table intact hopefully.
    slot = pro[TABLE_OFFSET:TABLE_OFFSET + len(table)]
    require(slot == b"\xff" * len(table), "LCD slot is occupied")
    slot[:] = table
    address = base + TABLE_OFFSET
    pack_into("<II", pro, code, *address_instructions(address))
    pack_into("<II", pro, pro_desc, address + 8, count)

    # Copy the one differing panel field. Its precise meaning remains totally unknown to me.
    value, = unpack_from("<I", smart, smart_field)
    require(value == 0x6D6 and unpack_from("<I", pro, pro_field)[0] == 0x6B4,
            "Unexpected panel settings")
    pack_into("<I", pro, pro_field, value)
    update_checksum(pro, 0x6E)


def patch_linux(part):
    """Change the LCD setting in block 0 of /etc/profile_prjcfg in partition 7."""
    node_at = 0xAA6F78
    length, = unpack_from("<I", part, node_at + 16)
    node = part[node_at:node_at + length]
    require(node[:4] == b"\x31\x18\x10\x06" and length == 1788, "Unexpected UBIFS node")
    require(unpack_from("<II", node, 24) == (532, 0x20000000), "Wrong profile block")
    require(unpack_from("<I", node, 4)[0] == (~crc32(node[8:]) & 0xFFFFFFFF),
            "Invalid profile CRC")

    """This is the exact 20-byte LZO segment from the original profile edit.
    It changes ALT020ESLN_J2C to LS23P02T, with whitespace after the quote.
    Equal encoded lengths keep the UBIFS node and index in place.
    These bytes apply only to the verified PRO image, so no LZO DLL is required."""

    before = bytes.fromhex("58 01 4a ac 4c 54 48 99 05 45 53 4c 4e 5f 4a 32 43 27 aa 00")
    after = bytes.fromhex("59 01 31 00 01 07 53 32 33 50 30 32 54 22 20 09 60 00 ea 05")
    segment = node[0x2B9:0x2B9 + len(before)]
    require(segment == before, "Unexpected LCD profile data")
    segment[:] = after
    pack_into("<I", node, 4, ~crc32(node[8:]) & 0xFFFFFFFF)
    update_checksum(part, 0x0C)


def build(folder):
    smart = partitions(read_original(folder / "FWHC900A(1).bin", SMART_SHA))
    image = bytearray(read_original(folder / "FWHC900A(2).bin", PRO_SHA))
    pro = partitions(image)

    for pid, layout in LCD.items():
        patch_lcd(smart[pid], pro[pid], *layout)
        print(f"Partition {pid}: copied the SMART LCD table and updated its references.")
    patch_linux(pro[7])
    print("Partition 7: selected the LS23P02T panel.")
    update_checksum(image, 0x24)
    require(sha256(image).hexdigest() == BUILT_SHA, "Unexpected build result. Nothing written.")
    return image


def save(image, target):
    """Verify the new file before giving it the BIN extension."""
    target.parent.mkdir(exist_ok=True)
    if target.exists():
        require(target.is_file() and target.read_bytes() == image,
                f"Different file already exists at {target}. Left untouched.")
        print("An identical build already exists.")
        return

    f = tempfile.NamedTemporaryFile(dir=target.parent, suffix=".tmp", delete=False)
    temp = Path(f.name)
    try:
        with f:
            f.write(image)
            f.flush()
            os.fsync(f.fileno())
        require(temp.read_bytes() == image, "Disk copy did not match the build")
        if os.name == "nt":
            temp.rename(target)  # On Windows this fails if the target already exists you dumb fuck.
        else:
            os.link(temp, target)  # Exclusive creation on POSIX.
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=Path.home() / "Downloads",
                        help="Directory holding the two original firmware images")
    folder = parser.parse_args().folder
    target = folder / "HC930-built" / "FWHC900A.bin"
    try:
        image = build(folder)
        save(image, target)
    except (OSError, ValueError) as error:
        raise SystemExit(f"Build stopped: {error}")
    print(f"Output: {target}")
    print(f"Size: {len(image):,} bytes")
    print(f"SHA-256: {sha256(image).hexdigest()}")


if __name__ == "__main__":
    main()