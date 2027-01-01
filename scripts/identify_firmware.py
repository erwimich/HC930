from pathlib import Path
from hashlib import sha256

downloads = Path.home() / "Downloads"

known = {
    "91b5c0159457c3a600560b3dd22be06ce235c700203fa02298cf6cc34569dc63": "Original SMART",
    "6ec95058119c3d2fa598b8b178fa082c986eb260645976cee5770059f9bda8c3": "Original PRO",
    "032c0ecf6fad02c2c7c880f32e16f3f46ea709e35813968f3953ffc39ef87e32": "Patched PRO",
}

files = sorted(downloads.glob("FWHC900A*.bin"))

if not files:
    print("No matching firmware files found in", downloads)

for file in files:
    if file.is_file():
        digest = sha256(file.read_bytes()).hexdigest()
        # print(file.name)
        # print(file.stat().st_size)
        # print(digest)

        # if digest in known:
        #     print(known[digest])
        label = known.get(digest, "Unrecognized")
        print(file.name, label, digest[:12], sep="  |  ")