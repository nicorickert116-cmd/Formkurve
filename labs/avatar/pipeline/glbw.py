"""Minimal glTF 2.0 binary writer."""
import json, struct, numpy as np
CT = {np.float32: 5126, np.uint16: 5123, np.uint32: 5125, np.uint8: 5121, np.int8: 5120, np.int16: 5122}
TY = {1: 'SCALAR', 2: 'VEC2', 3: 'VEC3', 4: 'VEC4', 16: 'MAT4'}
class GLB:
    def __init__(self):
        self.j = dict(asset=dict(version='2.0', generator='formkurve-avatar-lab'), buffers=[], bufferViews=[], accessors=[],
                      meshes=[], nodes=[], scenes=[dict(nodes=[])], scene=0)
        self.bin = bytearray()
    def view(self, data, target=None):
        while len(self.bin) % 4: self.bin += b'\0'
        off = len(self.bin); b = data.tobytes(); self.bin += b
        bv = dict(buffer=0, byteOffset=off, byteLength=len(b))
        if target: bv['target'] = target
        self.j['bufferViews'].append(bv); return len(self.j['bufferViews']) - 1
    def acc(self, arr, target=None, normalized=False, minmax=False):
        arr = np.ascontiguousarray(arr)
        comp = arr.shape[1] if arr.ndim > 1 else 1
        if arr.ndim == 3: comp = 16; arr = arr.reshape(len(arr), 16)
        a = dict(bufferView=self.view(arr, target), componentType=CT[arr.dtype.type], count=len(arr), type=TY[comp])
        if normalized: a['normalized'] = True
        if minmax: a['min'] = arr.min(0).tolist() if arr.ndim > 1 else [arr.min().item()]; a['max'] = arr.max(0).tolist() if arr.ndim > 1 else [arr.max().item()]
        self.j['accessors'].append(a); return len(self.j['accessors']) - 1
    def write(self, path):
        while len(self.bin) % 4: self.bin += b'\0'
        self.j['buffers'] = [dict(byteLength=len(self.bin))]
        js = json.dumps(self.j, separators=(',', ':')).encode()
        while len(js) % 4: js += b' '
        total = 12 + 8 + len(js) + 8 + len(self.bin)
        with open(path, 'wb') as f:
            f.write(struct.pack('<III', 0x46546C67, 2, total))
            f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
            f.write(struct.pack('<II', len(self.bin), 0x004E4942)); f.write(self.bin)
