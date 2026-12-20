"""Replay navigation against an independently validated run, using saved hashes."""
import argparse
from pathlib import Path
import runpy

nav = runpy.run_path(str(Path(__file__).with_name('visual-nav251.py')))


def replay(root, reference, app, phase, alternate):
    folder = Path(nav['folders'][app])
    target = folder / f'{app}-{phase}.png'
    trace = (root / target).with_suffix('.visual')
    baseline = nav['viewport'](reference / target)
    settled = nav['viewport'](root / target)
    diff = nav['distance'](baseline, settled)
    if diff:
        box = nav['ImageChops'].difference(baseline, settled).getbbox()
        x, y, right, bottom = box
        if app != 'writer' or right-x > 2 or bottom-y > 16:
            raise ValueError(f'{target} differs outside caret tolerance')
    if not nav['observed'](trace, root / target):
        raise ValueError(f'{target} final frame did not recur')
    # Only exact known pixels can be recovered from the saved frame hashes.
    # Other frames might have satisfied the live 64-pixel gate even earlier.
    accepted = {nav['sha256'](im.tobytes()).hexdigest() for im in (baseline, settled)}
    if alternate and app == 'writer':
        caret = nav['viewport'](alternate / target)
        for image in (baseline, settled):
            box = nav['ImageChops'].difference(image, caret).getbbox()
            if box and (box[2]-box[0] > 2 or box[3]-box[1] > 16):
                raise ValueError(f'{target} inconsistent alternate caret')
        accepted.add(nav['sha256'](caret.tobytes()).hexdigest())
    rows = trace.read_text().splitlines()[1:]
    hashes = trace.with_suffix('.frames').read_text().splitlines()
    previous = None
    first = None
    for row, digest in zip(rows, hashes):
        _, end, changed, _, volume = row.split()
        if digest not in accepted or int(changed) < 1000:
            previous = None
            continue
        if previous is not None:
            if first is None:
                first = previous
            if float(end) >= 2.5:
                return (trace.stem, diff, *first, float(end), float(rows[-1].split()[1]))
        previous = (float(end), int(volume))
    raise ValueError(f'{target} no confirmed pair after minimum capture time')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('reference', type=Path)
    parser.add_argument('--alternate-caret', type=Path)
    args = parser.parse_args()
    if args.root.samefile(args.reference):
        parser.error('use a separate validated reference run')
    results = [replay(args.root, args.reference, app, phase, args.alternate_caret)
               for app in nav['folders'] for phase in ('down', 'back')]
    print('phase differing_pixels first_frame_end_s reads_B gate_end_s trace_end_s')
    for row in results:
        print(*row)
