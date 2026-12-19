"""Compare the rich-cell fixture at each position against a reviewed control."""
from pathlib import Path
from PIL import Image, ImageChops
import argparse

def viewport(folder, phase):
    with Image.open(folder/(phase+'.png')) as im:
        if im.size != (1152,900):
            raise ValueError('unexpected frame size')
        return im.convert('RGB').crop((40,173,287,856))

def difference(a,b):
    r,g,b = ImageChops.difference(a,b).split()
    return r.width*r.height-ImageChops.lighter(r,ImageChops.lighter(g,b)).histogram()[0]

def check(folder, reference):
    frames = {k:viewport(folder,k) for k in ('open','down','back')}
    delta = difference(frames['open'],frames['back'])
    print('open to return changed pixels',delta)
    if difference(frames['open'],frames['down']) < 1000:
        raise ValueError('scroll capture unchanged or too similar')
    if reference:
        if reference.samefile(folder):
            raise ValueError('control must be a separate run')
        failed = []
        for phase,frame in frames.items():
            pixels = difference(frame,viewport(reference,phase))
            print(phase,'changed pixels against control',pixels)
            if pixels:
                failed.append(phase)
        if failed:
            raise ValueError(('paint differs from control',failed))
    elif delta:
        raise ValueError('first page did not return intact')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('--reference',type=Path)
    args=parser.parse_args()
    check(args.folder,args.reference)
