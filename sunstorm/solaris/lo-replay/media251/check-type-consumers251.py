# SPDX-License-Identifier: MPL-2.0
"""Compare independent query page sets for the original and reordered providers."""
from pathlib import Path
import runpy
import sys

api = runpy.run_path(str(Path(__file__).with_name('check-type-pages251.py')))


def compare(profile, old, new):
    names = {key:int(n) for n,key in (r.split() for r in profile.read_text().splitlines())}
    if len(names)!=326 or set(names.values())!={2,3,4}:
        raise ValueError('review editor reference inventory')
    a,b = map(api['read'],(old,new))
    if a.keys()!=b.keys() or any(('B',k) not in a for k in names):
        raise ValueError('different lookup coverage')
    for kind in ('B','F'):
        for threshold in (4,3,2,0):
            def measure(rows):
                return api['metrics']({k:v for k,v in rows.items()
                                       if names.get(k[1],0)>=threshold},kind)
            before,after = measure(a),measure(b)
            print(kind,threshold,before,after,flush=True)
            # Bound the tradeoff against the already ordered package.
            # The separate page test still requires improvement over
            # the canonical providers for both query classes.
            if (after[3]>before[3] or after[2]*100>before[2]*101 or
                    (after[1]>=before[1] if threshold else after[1]>before[1])):
                raise ValueError(('review placement',kind,threshold))


if __name__=='__main__':
    compare(*map(Path,sys.argv[1:]))
