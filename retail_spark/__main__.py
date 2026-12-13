import argparse
from .session import session
from .silver import ingest_batch, views
from .gold import build_gold

p=argparse.ArgumentParser()
p.add_argument("--bronze",required=True,help="Bronze batch directory containing audit.json")
p.add_argument("--silver",required=True)
p.add_argument("--gold",required=True)
a=p.parse_args()
s=session()
try:
    ingest_batch(s,a.bronze,a.silver)
    views(s,a.silver)
    build_gold(s,a.gold)
finally:
    s.stop()
