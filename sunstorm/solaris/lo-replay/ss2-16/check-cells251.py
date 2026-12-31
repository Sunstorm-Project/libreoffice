# SPDX-License-Identifier: MPL-2.0
"""Verify the two numeric cells in historical and maximized SS2 Calc frames."""
from hashlib import sha256
from pathlib import Path
import sys

from PIL import Image


# Select the expected palette from the installed package, never from pixels.
# The pressure curve checks all three receipt entries against the original
# manifest, UFS extent map and backing disk before accepting a measurement.
indexed_manifests = {
    'd326aaf7f2f68a9bd225ce3046c36b901dcf3cc26a13c671c5ee9110e836aa6c',  # 720 CDE WM hints and page teardown
    '92f32b990cfea7a5656b88f48aba739f2b05b8e0f96b99fc34ee7c132b4c0b65',  # 718 native images and nested panels
    '6a2797eb8a5d3d5ade98d31a7e42f047475dd0d93f4fd7cb6217d12d516a4aa6',  # 715 tree models and editor focus
    '6744b24acd0768bdb4df71dd949852640a75d418f72063f133e8f9624947fafd',  # 713 notebook and canvas input
    'fe1361e40d030cb39059eef19754da54edbef7e3a17412cc396a975304144e78',  # 711 Motif input and CDE actions
    '0555dfd63d151d910172a0856b6a0a868e01b52e8b5b6d3c50569047ad7a1aed',  # 708 XML and file demand diagnostic
    '9fa95bcfd66ff9eb03039e430f2a43f9494890e93bf683a5329cc6d2f098d2cf',  # 700 isolated service survey
    '7ee9e8fc09fa6e5f7c64b387bfe071c3d6a84c986fbe9ed873c0a44c0e8bdfc8',  # 697 integrated input and XML diagnostic
    '3e9428fe9f7341d0b7425c8820dae5af746d0b45c479d6666a89bb052ec5d47b',  # 685 locale lifetime diagnostic
    'dd9ff7461c88e128903764f7fb751d1bed99fee3f8392a993ce8de174ffb712a',  # 681 integrated locale and provider diagnostic
    'f228677ae291435a72b4f5f9fa80979ede033b12343a378ac2ba7e870c7677c3',  # 665 deferred document UI diagnostic
    '33ff83d814e36754fc71c1861ce3683808e82c91c6a8ea386f9953c038a5077f',  # 661 service diagnostic
    'f09ab67b05c1b940e7cd034edca70c04a71b35e6ee5cb8fcb37e7c77dc5656a1',  # 657
    '0787d4304059c7e4c56a0c73684155ba80ab1b2d0bcef70f8088b750ae768315',  # 512
    'c51b8206a8d80b3681613661a6a0e9aaf4c1f10f0c933dde687fd15cfc012e01',  # 523
    '9ee0a9bc8dcf9430c60a9af34b129768bbeb61e046fab338de3d6671da35ca05',  # 528
    'd4d80b57ae6f2230cc55a6f364f957b3e1c3a6cc9a9c916994ad581f8c683d19',  # 537
    'eda85a5f678eb6b6cd876f2d9b2a4b9dd98ba5b8b4a3a3e5c6736d65bd690100',  # 545
    '621070bd3528e7e3088309fcba150486164c0d4d4eba1d2e185e36d8bc500d09',  # 547
    'be91c19615a1bf5aef1b65553fe74803740b0e5fab98cf79ffebb6c1dc4a487d',  # 554
    '67ca090e17a33d1ed0e98a6fa2d59d93fbf6f126e8eec2011989a6b1d410659a',  # 560
    'a0e5ca4c5a15c308b8480a2be0167e6bacfe2a6a41a66f853fa7b78e822293b8',  # 566
    'bd7a4b2be01829ccdadb7cf2f723c68cae848a201d1529351e7253ef87cb7107',  # 573
    '146331f9a8148e9f168687f25e98d90a5e8aa430fdef5370904c4bb5f228bf38',  # 589
    '44c6320ed76490a98c62d3ef5ad35f64af2e6393d7cef87781d67e781fc1c7fa',  # 589 private names
    'fea7f12830d311e0a8cb7a3e3f45686d08fbf04b010a3c6fd719136c7f339bfc',  # 597
    '698b62adef0915d278fc26fdab1cb0abcac87da51d530d6a2ac4a6061b9e82ef',  # 604
    'c9a5abc2b837f6cb8bc6f95a2e2f1023cbd01fba2edf5f5cb09f5bce4505ce40',  # 608
    'ebd51a3fba0655131ebb64c01db98cdd9d0e4cbab36da065c4518a74b65f3f00',  # 611
    'bbdb19e57a9a6a0bcc8258e560f4c322b5729757cd4e4c83e26cb05b5fb843ba',  # 616
    '2ba1ca112ef007660963f2902a36851006777ae5e920bd46100e02b2b7862842',  # 619
    '694ff68f25d7707f3d3a19512c5582f0f51070349d35e848bc26a6e19e928a91',  # 626
    '61bea5f6d103a04406ec01831f291b127eb13facb23aff0bd195e65870ac5606',  # 632
    '93e4074212fd6e08ac05f999b31a45adc5cf06ba06d90aab4ff13e23f1277af6',  # 643
    'de613ab2bb99711036aa16a3a4583beabcd3b8e4dbc28935e1e90ef2c3dab4f5',  # 643 + page observer
    'ec7c0bbf9b50073719231c1acbe403f6d94d1b183c6e4300aa5a573264706bb3',  # 648
    'bb927f559003cc32bf5b2c614bb6c16dae91af0b0189aaa7a853654c6afd7f33',  # 648 + inode observer
}
indexed_cells = '2770d18beb17da1885404815e1aef521eb418154e791e98307b9f2f173e1f8f8'


def indexed_palette(vm):
    receipt = vm / 'provenance305.txt'
    if not receipt.exists():
        return False
    return receipt.read_text().splitlines()[0].split('  ', 1)[0] in indexed_manifests


def maximized(image):
    # The active dtwm frame reaches all four corners of the GX screen.
    if image.size != (1152, 900):
        raise ValueError(('unexpected framebuffer size', image.size))
    return all(image.getpixel(point) == (178, 77, 122) for point in
               ((2, 2), (1149, 2), (2, 897), (1149, 897), (160, 2),
                (2, 350), (1149, 350), (150, 897), (800, 897)))


def bitmap(path):
    # Ignore palette noise while retaining the entire digit shapes.
    with Image.open(path) as image:
        return image.convert('L').point(lambda v: 255 if v >= 150 else 0)


def positions(saved, reopened):
    with Image.open(saved) as a, Image.open(reopened) as b:
        frames = (a.convert('RGB'), b.convert('RGB'))
    if any(map(maximized, frames)):
        expected = 'e3019623d7c4a75a5b431d66585618801f14b77bec8faae304d83abb631cb59c'
        if indexed_palette(Path(saved).parent.parent):
            expected = indexed_cells
        for image in frames:
            patch = image.crop((96, 151, 116, 179))
            if not maximized(image) or sha256(patch.tobytes()).hexdigest() != expected:
                raise ValueError('unexpected maximized Calc frame or cell contents')
        return (96, 151), (96, 151)
    expected = bitmap(saved).crop((100, 174, 120, 202))
    if any(part.histogram()[0] <= 10 for part in
           (expected.crop((0, 0, 20, 13)), expected.crop((0, 16, 20, 28)))):
        raise ValueError('missing cell glyphs')
    actual = bitmap(reopened)
    for x, y in [(100, 174), (105, 151)]:
        if actual.crop((x, y, x+20, y+28)).tobytes() == expected.tobytes():
            return (100, 174), (x, y)
    raise ValueError('cell glyphs differ')


def verify(saved, reopened):
    return positions(saved, reopened)[1]


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == '--check-reference':
        reference, candidate = map(Path,sys.argv[2:])
        if indexed_palette(reference) and not indexed_palette(candidate):
            raise SystemExit('Indexed SS2 reference requires a reviewed package digest in check-cells251.py')
    else:
        print('matched cells', verify(*sys.argv[1:]))
