"""Resolve source contracts and verify immutable batch inputs."""
import hashlib
import json
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def resolve(contracts, source, version):
    if version == 1:
        name = 'retail-v1.json'
    elif version == 2 and source == 'products':
        name = 'products-v2.json'
    else:
        raise ValueError(f'Unsupported schema: {source} v{version}')
    spec = json.loads((contracts / name).read_text(encoding='utf-8'))
    if spec['schema_version'] != version or source not in spec['sources']:
        raise ValueError('Contract mismatch')
    return spec['sources'][source]


def verify(batch, contracts):
    raw_manifest = (batch / 'manifest.json').read_bytes()
    manifest = json.loads(raw_manifest)
    files = manifest['files']
    if not isinstance(files, dict) or not files:
        raise ValueError('Empty manifest')
    if set(files) != {p.name for p in batch.glob('*.csv')}:
        raise ValueError('Manifest/file set mismatch')
    inputs = []
    for name, info in sorted(files.items()):
        if Path(name).name != name or not name.endswith('.csv'):
            raise ValueError('Unsafe file name')
        path = batch / name
        if path.is_symlink() or not path.is_file():
            raise ValueError('Invalid input file')
        data = path.read_bytes()
        if digest(data) != info['sha256']:
            raise ValueError(f'Checksum mismatch: {name}')
        if type(info['rows']) is not int or info['rows'] < 0:
            raise ValueError('Invalid row count')
        spec = resolve(contracts, info['source'], info['version'])
        inputs.append((name, info, spec, data))
    return digest(raw_manifest), raw_manifest, inputs
