# SPDX-License-Identifier: MPL-2.0
"""Check the permanent compiler worker before sending build inputs."""
import json
import re
import sys

def validate(worker):
    host = worker['HostConfig']
    config = worker['Config']
    if (worker['Name'] != '/sst-lo-worker251' or
            worker['Image'] != 'sha256:02fd3bb9a8600e4facc87eea6bec977c92912b63e5645e6d0da055df160874ea' or
            (config.get('Labels') or {}).get('sunstorm.lo') != 'worker251-v1' or
            'BASELINE=87b40a7a9305d777d1b776909c8dd3f1cf8ad6272905bcc86ac3b7ebf042cc60' not in config['Env'] or
            host['NetworkMode'] != 'none' or not host['ReadonlyRootfs'] or host['Privileged'] or
            host['AutoRemove'] or not re.fullmatch('[0-9a-f]{64}',worker['Id'])):
        raise ValueError('unexpected LibreOffice worker configuration')
    if worker['State']['Status'] != 'running':
        raise ValueError('sst-lo-worker251 must already be running')
    expected = {
        '/src': ('sst-lo-baseline-743',False), '/opt': ('sst-lo-baseline-743',False),
        '/seed': ('sst-lo-baseline-743',False), '/inputs': ('sst-lo-inputs-743',False),
        '/sdk': ('sst-lo-1215-sdk-bccdc4',False), '/build': ('sst-lo-cache-743',True),
        '/stage': ('sst-lo-stage-743',True),
    }
    mounts = worker['Mounts']
    scratch = set()
    for m in mounts:
        target = m['Destination']
        if m['Type'] != 'volume':
            raise ValueError('unexpected non-volume mount')
        if target in ('/tmp','/out'):
            if not m['RW'] or not re.fullmatch('[0-9a-f]{64}',m['Name']):
                raise ValueError('expected private scratch volume')
            scratch.add(m['Name'])
        elif expected.pop(target,None) != (m['Name'],m['RW']):
            raise ValueError(('unexpected worker volume',target))
    options = {m['Target']:m['VolumeOptions'] for m in host['Mounts']}
    if (expected or len(scratch)!=2 or len(mounts)!=9 or
            any(options[p].get('Subpath')!=p[1:] for p in ('/src','/opt')) or
            any(not options[p].get('NoCopy') for p in ('/tmp','/out'))):
        raise ValueError('incomplete or incompatible worker mounts')
    return worker['Id']


if __name__ == '__main__':
    workers = json.load(sys.stdin)
    if len(workers)!=1:
        sys.exit('The permanent sst-lo-worker251 container is required.')
    print(validate(workers[0]))
