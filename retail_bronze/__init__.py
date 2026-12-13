"""Offline Bronze ingestion, with atomic local batch publication."""
import json
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from .manifest import verify, digest
from .validation import partition


def _write(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + '\n', encoding='utf-8')


def ingest(batch, root, contracts=Path('contracts')):
    batch, root, contracts = map(Path, (batch, root, contracts))
    batch_id, manifest, inputs = verify(batch, contracts)
    root.mkdir(parents=True, exist_ok=True)
    target = root / batch_id
    lock = root / (batch_id + '.lock')
    lock.mkdir()  # exclusive; never remove another writer's lock
    stage = None
    try:
        if target.exists():
            if (target / 'raw' / 'manifest.json').read_bytes() != manifest:
                raise ValueError('Stored manifest differs')
            for name, _, _, data in inputs:
                if digest((target / 'raw' / name).read_bytes()) != digest(data):
                    raise ValueError('Stored raw bytes differ')
            return dict(json.loads((target / 'audit.json').read_text()), replay=True)
        stage = Path(tempfile.mkdtemp(prefix='.stage-', dir=root))
        for folder in ('raw', 'accepted', 'quarantine'):
            (stage / folder).mkdir()
        (stage / 'raw' / 'manifest.json').write_bytes(manifest)
        stamp = datetime.now(timezone.utc).isoformat()
        counts = {}
        for name, info, spec, data in inputs:
            (stage / 'raw' / name).write_bytes(data)
            good, bad = partition(data, spec, info['rows'])
            for folder, items in [('accepted', good), ('quarantine', bad)]:
                records = [dict(item, batch_id=batch_id, ingested_at=stamp,
                                source=info['source'], version=info['version'], file=name) for item in items]
                # JSON lines preserve raw string values and metadata.
                with (stage / folder / (name + '.jsonl')).open('w', encoding='utf-8') as f:
                    for record in records:
                        f.write(json.dumps(record, sort_keys=True) + '\n')
            counts[name] = dict(received=info['rows'], accepted=len(good), rejected=len(bad))
        audit = dict(batch_id=batch_id, ingested_at=stamp, status='published', files=counts)
        _write(stage / 'audit.json', audit)
        stage.rename(target)  # same filesystem, one atomic batch boundary
        return dict(audit, replay=False)
    finally:
        if stage is not None and stage.exists():
            shutil.rmtree(stage)
        lock.rmdir()
