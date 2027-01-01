"""Local transactional release staging for GEO BRAIN (no network or installer).
Trust the expected SHA-256 only when obtained through a trusted release channel.
Application binaries and user projects must reside in distinct directories.
"""
import hashlib
import json
import os
import re
import shutil
import stat
import tempfile
import zipfile
from contextlib import contextmanager
from pathlib import Path


_VERSION = re.compile(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)', re.ASCII)
_RESERVED = {'CON', 'PRN', 'AUX', 'NUL', *(f'COM{i}' for i in range(1,10)), *(f'LPT{i}' for i in range(1,10))}


def version_key(value):
    if not isinstance(value, str) or not _VERSION.fullmatch(value):
        raise ValueError('Expected stable major.minor.patch version')
    return tuple(map(int, value.split('.')))


def safe_parts(name):
    if '\\' in name or name.startswith('/'):
        raise ValueError('Unsafe archive path')
    parts = name.rstrip('/').split('/')
    for p in parts:
        if (not p or p in {'.','..'} or p.endswith(('.', ' ')) or
            any(ord(c)<32 or c in '<>:"|?*' for c in p) or
            p.split('.')[0].upper() in _RESERVED):
            raise ValueError('Unsafe Windows archive path')
    return parts


def sha256(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


class ReleaseStore:
    def __init__(self, root):
        self.root = Path(root)
        self.versions = self.root / 'versions'
        self.state = self.root / 'active.json'
        self.versions.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def lock(self):
        path = self.root / '.update.lock'
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        try:
            yield
        finally:
            path.unlink()

    def read(self):
        if not self.state.exists():
            return {'active': None, 'previous': None}
        data = json.loads(self.state.read_text(encoding='utf-8'))
        if set(data) != {'active','previous'} or not data['active']:
            raise ValueError('Invalid release state')
        for v in data.values():
            if v is not None:
                version_key(v)
                if not (self.versions / v).is_dir():
                    raise ValueError('Missing release directory')
        return data

    def _write(self, data):
        fd, tmp = tempfile.mkstemp(dir=self.root, prefix='.state-')
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump(data, f, sort_keys=True)
                f.flush(); os.fsync(f.fileno())
            os.replace(tmp, self.state)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)

    def apply(self, archive, version, expected_sha256, health_check, *, max_bytes=1024**3, max_files=10000):
        """Verify a local ZIP, stage, run caller's preactivation check, switch pointer.
        Never runs downloaded executable automatically. Health callback is required.
        """
        version_key(version)
        if not re.fullmatch('[0-9a-fA-F]{64}', expected_sha256):
            raise ValueError('Invalid SHA-256')
        with self.lock():
            old = self.read()
            if old['active'] and version_key(version) <= version_key(old['active']):
                raise ValueError('Update must be newer than active version')
            target = self.versions / version
            if target.exists():
                raise FileExistsError(target)
            with tempfile.TemporaryDirectory(dir=self.versions, prefix='.stage-') as tmp:
                staging = Path(tmp)
                # Verify a private copy, then extract that exact copy.
                snapshot = staging / 'payload.zip'
                shutil.copyfile(archive, snapshot)
                if sha256(snapshot) != expected_sha256.lower():
                    raise ValueError('Archive SHA-256 mismatch')
                payload = staging / 'app'; payload.mkdir()
                with zipfile.ZipFile(snapshot) as z:
                    infos = z.infolist()
                    if len(infos)>max_files or sum(i.file_size for i in infos)>max_bytes:
                        raise ValueError('Archive exceeds extraction limits')
                    seen = {}
                    for i in infos:
                        parts = safe_parts(i.filename)
                        mode = stat.S_IFMT(i.external_attr >> 16)
                        if mode not in (0, stat.S_IFREG, stat.S_IFDIR):
                            raise ValueError('Unsupported archive entry')
                        for n in range(1,len(parts)+1):
                            exact = '/'.join(parts[:n]); key = exact.casefold()
                            directory = n<len(parts) or i.is_dir()
                            if key in seen and (seen[key] != (exact, directory) or not directory):
                                raise ValueError('Conflicting archive entries')
                            seen[key] = (exact, directory)
                        dest = payload.joinpath(*parts)
                        if i.is_dir(): dest.mkdir(parents=True, exist_ok=True)
                        else:
                            dest.parent.mkdir(parents=True, exist_ok=True)
                            with z.open(i) as src, dest.open('xb') as out:
                                shutil.copyfileobj(src,out)
                if not health_check(payload):
                    raise ValueError('Staged release failed health check')
                os.replace(payload,target)
                try:
                    self._write({'active':version,'previous':old['active']})
                except Exception:
                    shutil.rmtree(target)
                    raise
            return self.read()

    def rollback(self):
        """Explicitly restore previous active pointer; preserve both versions."""
        with self.lock():
            old = self.read()
            if old['previous'] is None:
                raise ValueError('No previous version to restore')
            self._write({'active':old['previous'],'previous':None})
            return self.read()
