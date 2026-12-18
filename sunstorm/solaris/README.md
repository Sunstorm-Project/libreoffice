# Sunstorm LibreOffice for Solaris SPARC

This development branch keeps the port under `sunstorm/solaris` so the source
transformations can be reviewed separately from the upstream tree. The base is
`bed95d99799e0a4b443f92f450857bdbc593b28c`. The application scope is Writer,
Calc and Draw. Some shared libraries also contain code from other modules.

## What is here

* `lo-first` contains the Solaris 7 starting patch and cross-build inputs.
* `lo-replay` contains the pinned desktop recipe, local UNO restrictions,
  font and indexed display work, dependency checks and packaging scripts.
* `lo-replay/media251` contains the Solaris 2.5.1 compatibility work, SPARC
  linking experiments, selective service and configuration loading, X11
  rendering, native CDE/Motif controls, Weld generators and profiling tools.
* `lo-replay/stages`, `abi251` and the SS2 directories hold measurement and
  test helpers. Some scripts are historical experiments with different
  prerequisites. Do not run the whole directory in sequence.

## Checking the source

From this directory run `python3 verify-source.py` with Python 3.11 or newer
and Bash. This checks the archived build inputs and parses scripts. It does
not compile or qualify the suite.

## Build environment

This is a source checkpoint of a working laboratory build. A standalone
clean-room rebuild from this branch has not been verified. Copy the source
directories into a fresh Sunstorm assessment directory alongside the
workspace's repos directory. The relative path from lo-replay to repos must
be `../../repos`. Keep the upstream base commit available locally.
The base recipe requires the local Docker image `sst-lo-host:tools1215`,
the SDK volume named in `lo-replay/start.sh`, and the external inputs in
`lo-full/recipe-baseline.sha256` including the gbuild archive and tarballs.
Verify those checksums from lo-first before running `LO_CONTAINER=<unused-name>
bash replay.sh` from lo-replay. The Solaris 7 recipe alone does not build
the 2.5.1 variant.

The later 2.5.1 experiments use an already populated SPARC cross-build tree
with /src, /tmp/check, /tmp/lo-sdk251 and /out/media251. They depend on
previous link lists, generated resources and staged libraries. The latest
entry points there are `native-gen251.sh`, `stock251.sh` and the optional
`preview-demand251.sh`. The host script `weld-iso251.sh` requires a prepared
office staging directory. Solaris SDKs, guest images, firmware, credentials,
local lab login helpers, generated binaries and test media are excluded.

See [testing notes](TESTING.md) for the evidence and current limitations.
