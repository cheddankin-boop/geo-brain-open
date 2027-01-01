"""Build a deterministic, explicitly inventoried update ZIP from a reviewed build.
No network, no project data discovery, no executable launched by the packer.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import zipfile

from gb_launcher import ENTRY, MANIFEST
from gb_update_apply import safe_parts, sha256, version_key


def linked(path):
    return path.is_symlink() or (hasattr(path, 'is_junction') and path.is_junction())


def pack(source, output, version, inventory, *, max_bytes=1024**3, max_files=10000):
    version_key(version)
    source, output = Path(source), Path(output)
    if linked(source) or not source.is_dir():
        raise ValueError('Expected reviewed build directory')
    source, output = source.resolve(), output.absolute()
    if source == output.resolve() or source in output.resolve().parents:
        raise ValueError('Output must be outside build directory')
    if not isinstance(inventory, list) or not all(isinstance(n, str) for n in inventory):
        raise ValueError('Inventory must be a JSON list of paths')
    if ENTRY not in inventory or len(inventory) + 1 > max_files:
        raise ValueError('Missing entrypoint or excessive inventory')
    seen = {}
    entries = []
    for name in sorted(inventory):
        parts = safe_parts(name)
        if '/'.join(parts) != name or name.casefold() == MANIFEST.casefold():
            raise ValueError('Invalid inventory name')
        for i in range(1, len(parts)+1):
            exact = '/'.join(parts[:i]); key = exact.casefold()
            directory = i < len(parts)
            if key in seen and (seen[key] != (exact, directory) or not directory):
                raise ValueError('Conflicting inventory entries')
            seen[key] = (exact, directory)
        path = source
        for part in parts:
            path /= part
            if linked(path): raise ValueError('Linked inventory path')
        if not path.is_file(): raise ValueError('Missing build file: ' + name)
        entries.append((name,path))
    def info(name):
        z = zipfile.ZipInfo(name, (1980,1,1,0,0,0))
        z.compress_type = zipfile.ZIP_DEFLATED
        z.create_system = 3; z.external_attr = 0o100644 << 16
        return z
    digests, total = {}, 0
    # Build directory must be quiescent; compute digest from exact bytes archived.
    with tempfile.TemporaryDirectory(dir=output.parent, prefix='.pack-') as tmp:
        archive = Path(tmp)/'release.zip'
        with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for name,path in entries:
                h = hashlib.sha256()
                with path.open('rb') as f, z.open(info(name),'w') as dst:
                    while chunk := f.read(1024*1024):
                        total += len(chunk)
                        if total > max_bytes: raise ValueError('Archive exceeds size limit')
                        h.update(chunk); dst.write(chunk)
                digests[name] = h.hexdigest()
            manifest = json.dumps({'version':version,'entrypoint':ENTRY,'files':digests},sort_keys=True,separators=(',',':')).encode('utf-8')
            if total + len(manifest) > max_bytes: raise ValueError('Archive exceeds size limit')
            z.writestr(info(MANIFEST),manifest)
        digest = sha256(archive)
        # Same-filesystem atomic publication, never overwrites an existing ZIP.
        os.link(archive, output)
    return {'version':version,'sha256':digest,'size':output.stat().st_size,'files':len(entries)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path); p.add_argument('output',type=Path)
    p.add_argument('--version',required=True); p.add_argument('--inventory',type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(pack(a.source,a.output,a.version,json.loads(a.inventory.read_text(encoding='utf-8'))),sort_keys=True))

if __name__=='__main__': main()
