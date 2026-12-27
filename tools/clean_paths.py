"""Folder names of the computer are wiped from the Blender scene before it is published. usage: clean_paths.py file.blend ; exit 1 if any are left"""
import re, sys, zlib, subprocess
p = sys.argv[1]; b = open(p, 'rb').read(); pack = b[:4] == b'\x28\xb5\x2f\xfd'
if pack: b = subprocess.run(['zstd', '-dcq', p], capture_output=True, check=True).stdout
b2, n = re.subn(rb'/(?:Users|home|mnt)/[^\x00]*', lambda m: b'x'*len(m[0]), b); left = re.search(rb'/(?:Users|home|mnt)/', b2)
assert len(b2) == len(b) and b2[:7] == b'BLENDER'
if n: open(p, 'wb').write(b2)
print(p, 'wiped', n); sys.exit(bool(left))
