#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
set -euo pipefail
kit=${1:?absolute directory of kit138}
work=${2:?fresh absolute path outside kit138}
[[ $kit == /* && $work == /* && ! -e $work && ! -L $work ]]
sha256sum --check --strict <<'INPUTS'
f008a48f8bd6fd047711eda6b4dcdd44747c56d8da96ffdea1536ff7cd6dc60f  /tmp/glyph283.VzzvDYNR/libsofficeapp.so
e5a0629fec02b86a5bf3a0b682a422ad5933deda6c2d778b26768cfac87982c0  /tmp/modules57/commands
c54aa12eadb67f5fb0b70c948a94160adf97ebe573c52576d44f6394b9af6a79  /tmp/modules57/split/sc/source/core/tool/addincol.o
b5ef1a1968bca719b9fc199f29f05dbb45b5e634ff5df80ed0222693e19a69a8  /tmp/modules57/split/sd/source/core/drawdoc4.o
11909d43242c072a692c19603dfd8b71c3851d88debffcc038a7279a9d9b4ed8  /tmp/details256.wraGL03o/fixed/funcdesc.o
c05c2c2387549cb72a1c89b651a37495e0988a0ca1e0fdd7a20ed84e91601919  /tmp/details256.wraGL03o/fixed/funcdesc.cxx
423bda305808149990efa744cbd020a783837232154669758a247733dbfa7330  /tmp/details256.wraGL03o/fixed/cellsh1.o
c16b4ee0ffbebffd146efa72a0e6afc4e283930eface0019001bfa1ae1793819  /tmp/details256.wraGL03o/fixed/cellsh1.cxx
8357f6cd92b10b1a00352a63f186e8a9cb253dc4eda845fcec1f81a3d97de900  /tmp/live228.jhhFoqX6/input.o
7712fa01f29d30e5ddd949411ace5c9e340637d74ab1fc9b4c92a76bace4ce62  /tmp/live228.jhhFoqX6/compile.sh
e65e8c1ff928ccb114b0dd5441d64f3cf873c930e1702917f6b8d8d2096d2ba7  /tmp/live228.jhhFoqX6/formula-demand251.hxx
e6911e4e469481883edb54e5db59054609081e78a9df1403e95ce106128bb5ff  /tmp/live228.jhhFoqX6/formula-inputhdl251.cxx
2877169b85f81dbca04286f3ff0467c17f2c5832a8bfef58f5bc43e6186f30a9  /tmp/live228.jhhFoqX6/formula-global251.cxx
INPUTS
echo "$KIT_SHA256  $kit/SHA256SUMS" | sha256sum --check --strict
exec python3 -IB "$kit/current/media251/suite-batch251.py" build "$work" /tmp/glyph283.VzzvDYNR/libsofficeapp.so /tmp/modules57 /tmp/details256.wraGL03o/fixed /tmp/live228.jhhFoqX6
