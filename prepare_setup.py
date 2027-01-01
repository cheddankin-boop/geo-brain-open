"""Assemble an explicit installer payload from the two reviewed development EXEs."""
import argparse
import json
from pathlib import Path
import shutil
from gb_launcher import ENTRY
from gb_release_pack import pack
from gb_setup import LAUNCHER
from gb_update_apply import sha256

def prepare(dist,payload,version):
    dist,payload=Path(dist),Path(payload)
    payload.mkdir()
    shutil.copyfile(dist/LAUNCHER,payload/LAUNCHER)
    meta=pack(dist,payload/'release.zip',version,[ENTRY])
    (payload/'setup.json').write_text(json.dumps({'version':version,'launcher_sha256':sha256(payload/LAUNCHER),'release_sha256':meta['sha256']},sort_keys=True),encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('dist');p.add_argument('payload');p.add_argument('version')
    a=p.parse_args();prepare(a.dist,a.payload,a.version)
