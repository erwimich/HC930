from pathlib import Path
from hashlib import sha256
from struct import unpack_from

downloads = Path.home() / "Downloads"

for path in sorted(downloads.glob("FWHC900A*.bin")):
    if not path.is_file():
        continue

    print(f"\n{path.name}")
    data = path.read_bytes()
    
    # print(data[:256].hex(" "))
    # print(data[0x80:0xD4].hex(" "))

    # count = int.from_bytes(data[0x18:0x1C], "little")
    # print("Number of partitions:", count)

    if len(data) < 32:
        print("Incomplete header")
        continue

    version, table, count, total = unpack_from("<4I", data, 0x10)

    if version != 0x16071515 or total != len(data):
        print("Unexpected format or file size")
        continue

    end = table + 12 * count

    if table != 0x80 or not count or end > total:
        print("Invalid partition table")
        continue

    print("ID  File offset        Bytes  SHA-256 prefix")

    for i in range(count):
        offset, size, pid = unpack_from("<3I", data, table + 12 * i)

        if offset < end or not size or offset + size > total:
            print(f"Invalid entry for partition {pid}")
            break

        end = offset + size
        digest = sha256(data[offset:end]).hexdigest()
        print(f"{pid:2}  0x{offset:08X}  {size:11,}  {digest[:12]}")