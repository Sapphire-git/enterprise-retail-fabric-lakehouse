import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from retail_bronze import ingest


class BronzeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.batch, self.contracts, self.root = [base / n for n in ('batch','contracts','bronze')]
        self.batch.mkdir()
        self.contracts.mkdir()
        spec = {'schema_version': 1, 'sources': {'lines': {'columns': [
            {'name':'id','type':'string','nullable':False},
            {'name':'quantity','type':'integer','nullable':False}]}}}
        (self.contracts / 'retail-v1.json').write_text(json.dumps(spec))
        self.data = b'id,quantity\na,2\nb,-1\n,3\nc,wrong\nd,2,extra\n'
        self.write(self.data, 5)

    def write(self, data, count):
        (self.batch / 'lines.csv').write_bytes(data)
        manifest = {'files': {'lines.csv': {'source':'lines','version':1,'rows':count,
                    'sha256':hashlib.sha256(data).hexdigest()}}}
        (self.batch / 'manifest.json').write_text(json.dumps(manifest))

    def run_batch(self):
        return ingest(self.batch, self.root, self.contracts)

    def test_partition_and_replay(self):
        result = self.run_batch()
        self.assertEqual(result['files']['lines.csv'], dict(received=5,accepted=1,rejected=4))
        path = self.root / result['batch_id']
        self.assertEqual((path/'raw'/'lines.csv').read_bytes(), self.data)
        self.assertTrue(self.run_batch()['replay'])
        self.assertEqual(len(list(self.root.iterdir())), 1)
        reasons = [json.loads(s)['reasons'] for s in (path/'quarantine'/'lines.csv.jsonl').read_text().splitlines()]
        self.assertEqual(reasons, [['RANGE:quantity'],['REQUIRED:id'],['TYPE:quantity'],['ROW_WIDTH']])

    def test_digest_rejected(self):
        (self.batch/'lines.csv').write_bytes(b'bad')
        with self.assertRaisesRegex(ValueError, 'Checksum'):
            self.run_batch()
        self.assertFalse(self.root.exists())

    def test_row_count_failure_is_atomic(self):
        self.write(self.data, 99)
        with self.assertRaisesRegex(ValueError, 'Row count'):
            self.run_batch()
        self.assertEqual(list(self.root.iterdir()), [])
        self.write(self.data, 5)
        self.assertFalse(self.run_batch()['replay'])

    def test_incremental_and_corruption_detection(self):
        first = self.run_batch()
        self.write(b'id,quantity\na,1\n', 1)
        second = self.run_batch()
        self.assertNotEqual(first['batch_id'], second['batch_id'])
        (self.root/second['batch_id']/'raw'/'lines.csv').write_bytes(b'corrupt')
        with self.assertRaisesRegex(ValueError, 'Stored raw'):
            self.run_batch()

    def test_header_mismatch(self):
        self.write(b'quantity,id\n1,a\n', 1)
        with self.assertRaisesRegex(ValueError, 'Header mismatch'):
            self.run_batch()
        self.assertEqual(list(self.root.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
