# Local SS2 development runner

Run from the local port checkout on the Mac. Keep Codex, the repository, APFS
package clones and native QEMU there. OrbStack runs a short-lived Linux worker.
No Mac directory is mounted in the worker. The retired compiler is needed only
for the one-time migration.

```sh
cd ~/development/sunstorm/work/lo-solaris-dev/sunstorm/solaris/lo-replay
python3 -IB local251/run.py test
```

| Command argument | Work performed |
| --- | --- |
| `verify` | Read back the Linux baseline, including paths and symlinks. |
| `build` | Check the sealed kit, build the native plugin when needed and verify the package. |
| `media` | Also generate the control inventory and verify an install ISO, then remove the ISO. |
| `test` | Also install into a private 64 MiB SS2, audit the stopped UFS disk and run the existing Writer, Calc and Draw session groups. |
| `build --rebuild` | Repeat the link and package audits with the object cache enabled. |

Run `python3 -IB local251/check.py` for host-only harness checks.
Run `python3 -IB local251/check-session.py` on the Mac to simulate both
success and an editor failure with dummy monitors and disposable test files.
The session groups cover selected functional regressions. They do not exercise
every control, measure cold startup or qualify physical hardware.

## Build boundary

This is the diagnostic 743 build, based on the sealed kit138 and its reviewed
transfer and provider bundle. The compiler uses the original cross toolchain
and historical absolute names inside a read-only volume. The one-time
`seed.sh` requires the original paused compiler and image, access to all its
inputs and an absent target volume. It refuses to overwrite an existing
baseline. Keep the old environment until the full cross-build path is migrated.
A missing input or different digest requires review.

The incremental path accepts tracked changes to the native panel files listed
in `run.py`. Untracked files are excluded. No changed core is built by this
command. Other tracked product changes require the existing full suite and
provider build and review of a new set of pins. The original kit and returned
archive remain immutable. The package receipt records the overlay separately.

A worker receives the sealed media recipes, icons and selected overlay through
stdin. The compiler cache keys each of six objects on the baseline, command,
working directory and preprocessed source. The worker returns only the plugin
and checksum. All four package variants must match 742 outside the native
plugin. A repeat invocation validates the package contents before reuse.
A mismatch stops the run. Use `--rebuild` to regenerate damaged local output
after diagnosing the cause.

## Local storage and recovery

* `work/lo-assembly` contains kit138, inputs508 and its checksum, the SDK
  toolchain, suite742 and the pinned tdf120731.odt fixture.
* Keep `work/lo-runs/assembly/{build508,plain508}`, `work/lo-runs/prngd-trial`,
  `work/lo-runs/motif743/{transfer.tar,bundle}`, the full UI source in
  `repos/libreoffice` and the private QEMU lab in `work/ss2-lab`.
  The login helper and firmware stay outside Git.
* Docker keeps the baseline, SDK, one object cache and a staging volume.
  Only the last two are writable during compilation.
* `work/lo-runs/local251` holds the lock, current package, receipt, stage log
  and last two test reports. One guest runs at a time. Each editor reuses
  one boot across its cases. Setup and child overlays are removed after
  shutdown. The runner never prunes unrelated guests, images or volumes.
* A forced host shutdown can bypass cleanup. Check the lock, guest process
  and backing chain before removing abandoned assembly or session directories.
  A guest's `owner251` file names its originating session. Never delete a
  backing image while any child overlay is in use.
