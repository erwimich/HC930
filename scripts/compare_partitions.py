from pathlib import Path
from struct import unpack_from

downloads = Path.home() / "Downloads"

original = (downloads / "FWHC900A(2).bin").read_bytes()
patched = (downloads / "FWHC900A.bin").read_bytes()

def partitions(data):
    if len(data) < 32:
        raise ValueError("Incomplete header")

    version, table, count, total = unpack_from("<4I", data, 0x10)
    if version != 0x16071515 or total != len(data):
        raise ValueError("Unexpected firmware format or size")

    end = table + 12 * count
    if table != 0x80 or not count or end > total:
        raise ValueError("Invalid partition table")

    rows = []
    for i in range(count):
        start, size, pid = unpack_from("<3I", data, table + 12 * i)
        if start < end or not size or start + size > total:
            raise ValueError(f"Invalid partition {pid}")
        end = start + size
        rows.append((pid, start, end))
    return rows


def count_changes(start, end):
    before = original[start:end]
    after = patched[start:end]
    return sum(a != b for a, b in zip(before, after))


layout = partitions(original)
if len(original) != len(patched) or layout != partitions(patched):
    raise ValueError("These files have different layouts")

previous_end = 0
outside = 0
total = 0

for pid, start, end in layout:
    outside += count_changes(previous_end, start)
    changed = count_changes(start, end)
    # Check what actually changed at 0x700
    # if pid in (3, 9):
    #     pos = start + 0x700
    #     print(original[pos:pos + 32].hex(" "))
    #     print(patched[pos:pos + 32].hex(" "))
    print(f"Partition {pid}    {changed:>6,} changed bytes")
    total += changed
    previous_end = end

outside += count_changes(previous_end, len(original))
print(f"Outside partitions: {outside:,}")
print(f"Total changed bytes: {total + outside:,}")

# Quick comparison without parsing the partition table
# changes = 0
# for a, b in zip(original, patched):
#     if a != b:
#         changes += 1
# print(changes)