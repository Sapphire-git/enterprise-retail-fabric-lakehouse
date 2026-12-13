import argparse
import json
from pathlib import Path
from . import ingest

parser = argparse.ArgumentParser(description='Validate and publish an offline Bronze batch')
parser.add_argument('--batch', required=True, type=Path)
parser.add_argument('--root', required=True, type=Path)
parser.add_argument('--contracts', default=Path('contracts'), type=Path)
args = parser.parse_args()
print(json.dumps(ingest(args.batch, args.root, args.contracts), indent=2))
