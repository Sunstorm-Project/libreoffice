# Sunstorm LibreOffice for Solaris SPARC

This development branch keeps the port under `sunstorm/solaris` so the source
transformations can be reviewed separately from the upstream tree. The base is
`bed95d99799e0a4b443f92f450857bdbc593b28c`. The application scope is Writer,
Calc and Draw. Some shared libraries also contain code from other modules.

## Engineering goal

Keep a minimal graphical editor resident for one document application at a
time. Writer, Calc and Draw must each support responsive editing on a Solaris
SPARC system with at most 16 MiB of total RAM, 8-bit X and BlueSCSI-class
storage. This remains an engineering target. See [TESTING.md](TESTING.md)
for measured results and limitations.

Prioritize whole subsystems over isolated allocation changes. Separate
optional code from the executable, reduce repeated UNO discovery and service
construction, and make installed configuration directly accessible while
preserving user overrides. Use native X and CDE facilities for screen
rendering and fonts where they preserve document fidelity. Reduce loader
work across the executable and its clients together.

Keep shared primitives independent of optional providers. Load a provider
when an operation or a trusted document requires it, or on explicit preload.
Avoid speculative idle loading. Release temporary import, export, preview
and print resources when their last user finishes. Never unload code while
objects, callbacks or worker threads can still reference it. Preserve
feature availability, trust checks and missing-provider errors.

Use a 64 MiB SS2 guest for development, debugging and functional checks.
Work across the architecture in large integrated batches. Start with
the link between the main executable and optional UNO providers. Trace
their incoming references, keep shared helpers available and move whole
providers behind first-use boundaries. Aim for a reduction measured in
MiB of active working set. A smaller file or fewer modeled page misses
alone cannot demonstrate that reduction.

Reserve the 16 MiB guest for qualification after substantial architectural
work across these areas. Avoid rerunning the pressure workload for
individual optimizations. Evaluate the integrated changes together
against the same workload and retain the original acceptance checks. Measure
time to editable display, first and repeated edits, scrolling, save and
reopen, rendering accuracy, CPU, resident memory, rereads and swap.
Compare unused, first-use and repeat-use paths and measure what remains
after closing the operation. Record QEMU and physical results separately.
Keep the port reproducible through the Solaris overlays as upstream evolves.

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

For the integrated 743 Solaris 2.5.1 build, use the [isolated SS2 runner](lo-replay/local251/README.md).
The command below rebuilds the integrated suite from the pinned kit and its
archived SPARC objects, then verifies the complete installed file set on the Mac.

    python3 -IB lo-replay/local251/run.py full

### Solaris 7 source bootstrap

Work in a disposable copy of this directory. Place the gbuild archive and
three external tarballs listed in `lo-full/recipe-baseline.sha256` under
`lo-first` using their listed paths. Supply local Git repositories containing
the pinned LibreOffice and sst-build-pipeline commits. Both repository paths
are resolved from the calling directory. The preparation step verifies the
recipe and baseline, exports the X11 overlay and verifies the downloads.
It fetches missing downloads and exits before starting a container.

    bash lo-replay/replay.sh --prepare-only "$libreoffice" "$pipeline"

For the Solaris 7 desktop build, use the local Docker image
`sst-lo-host:tools1215`, SDK volume `sst-lo-1215-sdk-bccdc4` and a fresh
container name. The build repeats input verification. A local copy of the
verified X11 overlay tar may be supplied in place of the pipeline checkout.
Use `--source-only` to stop after the patched source and toolchain preparation.
The offline worker receives input archives over stdin. It writes to private
Linux storage and returns the desktop archive, its checksum and manifest,
and the probe directory to the disposable copy. Existing output is refused.
The worker is removed on exit.

    LO_CONTAINER=lo-fresh bash lo-replay/replay.sh "$libreoffice" "$pipeline"

For upstream updates, run `lo-replay/apply-source.sh` with Bash against a
disposable source export as described in [testing notes](TESTING.md).
This isolates the application edits from SDK setup and linking. The full
clean build and integration of the Solaris 2.5.1 stages remain in progress.

The later 2.5.1 experiments use an already populated SPARC cross-build tree
with /src, /tmp/check, /tmp/lo-sdk251 and /out/media251. They depend on
previous link lists, generated resources and staged libraries. Some earlier
entry points there are `native-gen251.sh`, `stock251.sh` and the optional
`preview-demand251.sh`. The host script `weld-iso251.sh` requires a prepared
office staging directory. Solaris SDKs, guest images, firmware, credentials,
local lab login helpers, generated binaries and test media are excluded.

For the SS2 desktop, section 367 of the testing notes describes how to
rebuild the profiled objects from the configured Solaris build and a
local archive of source overlays and link inputs. Section 365 covers the
relocatable link, Solaris SDK and generated service registry. The archive
still requires matching laboratory build products.
Use `class-runtime251.sh` for the desktop. Run `stream-init251.py`
on both editor visibility variants before placement as described in
section 438. Keep the original linker maps for these checks.

For the SS2 desktop data order, use `desktop-tables251.py arrange`
with the archived word trace and its matching map as described in
section 454. Keep the original control and trial links. Relink from
the new portable order and run `desktop-tables251.py verify` against
both pairs before refreshing the lookup profile and staging the package.

For the integrated SS2 package, use `media251/stage-integrated251.py ss2`
from lo-replay with the compiled inputs and Solaris SDK paths described in
the testing notes. This stage assembles an existing build.

See [testing notes](TESTING.md) for the evidence and current limitations.
