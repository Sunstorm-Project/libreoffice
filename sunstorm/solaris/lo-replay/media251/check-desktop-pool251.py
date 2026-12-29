# SPDX-License-Identifier: MPL-2.0
"""Exercise a sealed order against its seed and deliberately damaged inputs."""
import json
from pathlib import Path
import runpy
import sys

ops = runpy.run_path(str(Path(__file__).with_name('desktop-pool251.py')))
seed,plan,selected = map(Path,sys.argv[1:])
source = seed.read_bytes()
receipt = json.loads(plan.read_text())
rebuild = ops['rebuild']
assert rebuild(source,receipt)==selected.read_bytes()


def reject(blob, **updates):
    try:
        rebuild(blob,{**receipt,**updates})
    except ValueError:
        return
    raise AssertionError('accepted bad string order')


ids = receipt['order']
reject(source[:-1])
reject(source,order=ids[:-1])
reject(source,order=ids[:-1]+[ids[0]])
reject(source,order=ids[1:]+ids[:1])
reject(source,order=[False]+ids[1:])
reject(source,order=[ids[1],ids[0]]+ids[2:])
reject(source,selected=receipt['seed'])
print('Seed replay and seven rejection cases passed')
