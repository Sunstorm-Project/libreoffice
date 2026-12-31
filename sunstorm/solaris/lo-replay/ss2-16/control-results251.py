# SPDX-License-Identifier: MPL-2.0
"""Join guest evidence to installed control occurrences for one package."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


def digest(path):
    with path.open('rb') as stream:
        return sha256_stream(stream)


def sha256_stream(stream):
    h = sha256()
    for chunk in iter(lambda:stream.read(1024*1024),b''):
        h.update(chunk)
    return h.hexdigest()


def rows(path):
    for line in path.read_text().splitlines():
        yield json.loads(line)


class Evidence:
    def __init__(self, folder, inventory, vm, app, receipt):
        self.folder = folder
        self.app = app
        self.inventory = digest(inventory)
        manifest, mapping, disk = [line.split('  ',1) for line in receipt.read_text().splitlines()]
        backing = json.loads(subprocess.check_output(
            ['qemu-img','info','-U','--output=json',vm/'root.qcow2']))['full-backing-filename']
        if Path(backing)!=Path(disk[1]) or disk[0]!=digest(Path(backing)):
            raise ValueError('guest does not use the verified installation')
        for expected,path in (manifest,mapping):
            if digest(Path(path))!=expected:
                raise ValueError(('changed receipt input',path))
        self.package = manifest[0]
        self.entries = list(rows(inventory))

    def resolve(self, source, command, detail=None):
        hits = [r for r in self.entries if r['app'] in (self.app, 'shared')
                and r['control'].rsplit('#', 1)[0] == source and r['command'] == command
                and (detail is None or r['detail'] == detail)]
        if len(hits) != 1:
            raise ValueError(('ambiguous or absent occurrence',source,command,detail))
        return hits[0]

    def record(self, entry, case, expected, observed, before, after, outcome, *, artifacts=()):
        event = dict(app=self.app, package=self.package, inventory=self.inventory,
                     control=entry['control'], command=entry['command'], case=case,
                     expected=expected, observed=observed, outcome=outcome,
                     frames={name:digest(self.folder/name) for name in (before,after)})
        if artifacts:
            event['artifacts']={name:digest(self.folder/name) for name in artifacts}
        with (self.folder/'observations.jsonl').open('a') as stream:
            print(json.dumps(event, sort_keys=True), file=stream, flush=True)


def report(inventory, manifest, logs, *, exclusions=None):
    entries = {}
    for row in rows(inventory):
        if row['control'] in entries:
            raise ValueError('duplicate inventory ID')
        entries[row['control']] = row
    package, catalogue = digest(manifest), digest(inventory)
    observations = defaultdict(list)
    seen = {}
    for log in logs:
        for event in rows(log):
            if event['package'] != package or event['inventory'] != catalogue:
                raise ValueError('different package or control inventory')
            item = entries[event['control']]
            if item['command'] != event['command'] or item['app'] not in ('shared',event['app']):
                raise ValueError('wrong application or command')
            if event['app'] not in ('writer','calc','draw') or not event['case']:
                raise ValueError('missing application fixture')
            if event['outcome'] not in ('effect','failed','blocked','disabled','cancelled','error'):
                raise ValueError('unknown outcome')
            if not event['expected'] or not event['observed'] or len(event['frames']) != 2:
                raise ValueError('missing effect evidence')
            for name, checksum in event['frames'].items():
                if (Path(name).name != name or not name.endswith('.png')
                        or (log.parent/name).is_symlink() or digest(log.parent/name)!=checksum):
                    raise ValueError(('invalid frame',name))
            for name,checksum in event.get('artifacts',{}).items():
                file=log.parent/name
                if Path(name).name!=name or file.is_symlink() or not file.is_file() or digest(file)!=checksum:
                    raise ValueError(('invalid supporting artifact',name))
            fingerprint = json.dumps(event, sort_keys=True)
            reason = None
            if event['outcome']=='effect' and len(set(event['frames'].values()))!=2:
                reason = 'no change in captured frames'
            elif fingerprint in seen:
                reason = 'duplicate observation'
            if reason:
                if exclusions is None:
                    raise ValueError(reason)
                # Preserve the raw observation, including its package, hashes
                # and original log. Exclusions never earn functional credit.
                print(json.dumps(dict(log=str(log), reason=reason, event=event,
                                      original=seen.get(fingerprint))), file=exclusions)
                continue
            seen[fingerprint] = str(log)
            observations[item['control']].append(event)
    counts = Counter()
    for key,item in entries.items():
        events = observations[key]
        # An effect covers only its own fixture. Never infer repeat coverage
        # from a duplicate command elsewhere, or hide a failure behind a retry.
        outcomes = sorted({event['outcome'] for event in events})
        counts[item['app'],item['area'],','.join(outcomes) or 'untested'] += 1
        print(json.dumps(dict(item, observations=events)))
    for group,count in sorted(counts.items()):
        print(*group,count,file=sys.stderr)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inventory',type=Path)
    parser.add_argument('manifest',type=Path)
    parser.add_argument('logs',nargs='*',type=Path)
    parser.add_argument('--exclusions',type=Path,
                        help='record identical events and unchanged effect frames separately')
    args = parser.parse_args()
    if args.exclusions:
        with args.exclusions.open('x') as stream:
            report(args.inventory,args.manifest,args.logs,exclusions=stream)
    else:
        report(args.inventory,args.manifest,args.logs)
