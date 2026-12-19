from pathlib import Path
from struct import unpack_from
from sys import argv

data = Path(argv[1]).read_bytes()
assert data[:6] == b"\x7fELF\x01\x01"
assert unpack_from("<H", data, 18)[0] == 40
entry, ph = unpack_from("<II", data, 24)
size, count = unpack_from("<HH", data, 42)
for i in range(count):
    kind, offset, addr, _, length = unpack_from("<5I", data, ph + i * size)
    if kind == 1 and addr == 0x08000000:
        sp, reset = unpack_from("<II", data, offset)
        assert sp == 0x20018000 and reset == entry and entry & 1
        assert addr < entry < addr + length
        print(f"pass ARM ELF Thumb reset {entry:#010x} SP {sp:#010x} vector segment {length} bytes")
        break
else:
    raise ValueError("flash segment missing")
