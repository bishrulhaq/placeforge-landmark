"""python3 tools_white.py P: visitors to the temple wear white. Repaints the clothes in P's own copies of the CC0 people."""
import glob, json, os, struct, sys
os.chdir(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)))
SET = {'Shirt': (0.80, 0.80, 0.77), 'Pants': (0.72, 0.72, 0.70), 'Dress': (0.82, 0.81, 0.78), 'Socks': (0.35, 0.2, 0.12),
       'Skin': (0.22, 0.12, 0.062), 'Hair': (0.012, 0.009, 0.008), 'HairBase': (0.012, 0.009, 0.008), 'Shoes': (0.05, 0.035, 0.028)}
for f in glob.glob('assets/models/person*.glb'):
    b = open(f, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+n]); rest = b[20+n:]
    for m in j['materials']:
        if m.get('name') in SET: m.setdefault('pbrMetallicRoughness', {})['baseColorFactor'] = list(SET[m['name']]) + [1.0]
    s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
    open(f, 'wb').write(b[:8] + struct.pack('<I', 20+len(s)+len(rest)) + struct.pack('<I', len(s)) + b'JSON' + s + rest)
