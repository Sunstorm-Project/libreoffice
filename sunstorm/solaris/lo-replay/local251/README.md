# Local SS2 development runner

Run from the local port checkout on the Mac. Keep Codex, the repository, APFS
package clones and native QEMU there. OrbStack keeps one Linux compiler worker, `sst-lo-worker251`. Builds
upload requests to that running container using `docker exec -i`. The Mac
checkout stays outside the container. No network or Mac directory mounts
are needed. The runner verifies the image, volume layout and running state
before sending the archive. It never creates or starts a container.
After a deliberate shutdown, start the same worker with
`docker start sst-lo-worker251` before requesting a build.

The container serializes full, placement, verification and incremental
requests with one nonblocking lock on the build cache. The lock covers
upload extraction through cleanup. A busy worker returns 75. A missing
or incompatible worker is an error. The two anonymous volumes at `/tmp`
and `/out` are dedicated to this worker. Their contents are cleared before
and after each build, including after a failed request. Never store user
data there. The immutable inputs, compiler cache and stage library survive.

For workstation recovery, preserve this container and its named volumes.
The worker uses the image and baseline digests checked in `worker-id.py`,
the label `sunstorm.lo=worker251-v1`, a read-only root, no network,
an init process and `sleep infinity`. The seed volume is mounted read-only
at `/seed` and its src and opt subdirectories at `/src` and `/opt`.
The SDK and supplemental inputs are read-only at `/sdk` and `/inputs`.
Mount the cache and stage volumes at `/build` and `/stage` respectively.
Use dedicated anonymous volumes with volume-nocopy for both scratch paths.
Reprovisioning is a separate operator decision outside the build commands.

```sh
cd ~/development/sunstorm/work/lo-solaris-dev/sunstorm/solaris/lo-replay
python3 -IB local251/run.py build
```

| Command argument | Work performed |
| --- | --- |
| `verify` | Read back the Linux baseline, including paths and symlinks. |
| `full` | Requires no edited native overlays. Rebuild startup, native plugin, shared desktop, Calc, editor and provider batches from the sealed kit and archived objects. Compare to the archived build and run the package audits. |
| `build` | Check the sealed kit, build the native plugin when needed and verify the package. |
| `media` | Also generate the control inventory and verify an install ISO, then remove the ISO. |
| `test` | Also install into a private 64 MiB SS2, audit the stopped UFS disk and run the existing Writer, Calc and Draw session groups. |
| `build --rebuild` | Repeat the link and package audits with the object cache enabled. |

Run `python3 -IB local251/check.py` for host-only harness checks.
A private command recorder exercises the four upload modes with a
running, missing, stopped, mismatched or busy worker. The check requires
inspection before any upload, reuse of the inspected ID, byte-preserving
transfer and propagation of lock contention. Any lifecycle command fails
the check. No Docker daemon is needed for this test.
Run `python3 -IB local251/check-session.py` on the Mac to simulate both
success and an editor failure with dummy monitors and disposable test files.
The private lab needs its original owner-only `private/ss2-root` input
beside `desklogin.py`. Keep both outside the source tree and package.
The runner checks the login input before creating any test media.
Before the first boot the runner copies the editor drivers and their
shared checks into the session's drivers directory. It records SHA-256
hashes and verifies them before each editor boot and the final coverage
join. Changes in the checkout during the run apply to the next session.
A failed case retires its guest. If cases remain, status 75 requests a
fresh overlay for the next unattempted case. The original failure stays in
session.jsonl and the editor status remains nonzero. Each replacement
must match the plan, inventory, receipt and verified backing disk.
Other editors use independent overlays. Before running a case on a newly
booted editor guest, the runner checks terminal readiness, pointer settings,
the read-only mount and executable access in order. Each step requires a
fresh serial acknowledgement. The per-guest setup log identifies the last
confirmed step without retaining the login stream. A failed mount stops
the run. Never repeat it on an uncertain guest.
The automatic Writer scrollbar and keyboard menu cases enable QEMU
input and Sun serial-controller traces only around their synthetic gestures.
Consult the corresponding editor log for the relative movement or translated
keys. Never enable input tracing at login or on interactive user desktops.
The overall result preserves the first editor failure. Installation,
provenance and cleanup errors stop the batch.

The private test media includes session251.sh alongside the large
document. Its checksum and mode are verified on the ISO and installed
UFS image. Each editor guest invokes the helper by its installed path
before mounting /mnt. Common document fixtures use short commands with
a fresh serial receipt for each launch. A missing receipt stops the
case without repeating the command. The editor must still paint and
return the expected document. The helper is absent from release packages.

The Writer session also exercises scrolling away and back, Return, delayed
typing and saving, then edits and reopens the 1,105-paragraph upstream
fixture. The document-only cases verify disk provenance and saved content
separately from button coverage. The edit adds one paragraph.

Writer and Calc exercise clipboard actions independently through toolbar and
Edit menu. Draw checks grid and shadow changes and restores the drawing before
saving. Each editor finishes on CDE workspace Three with a launch from the
Front Panel drawer, an unsaved edit, minimize and restore, then two rounds
of Open, Save and Save As with Cancel. The Save As split arrow and
the menu row have separate control IDs. The row must open a verified
chooser and cancelling must restore the same untitled content. This case
runs last because the edit stays open
in the disposable guest. Its launch evidence is separate from control results.

The 53 groups include first-use and repeat Undo and Redo on each editor,
history lists, and Draw clipboard actions through both menu and toolbar.
The history cases verify the edited document again after saving and
reopening it. Preserve failures for inaccessible controls and missing
input events even when another route to the action succeeds.

The headings group uses the private launcher's numeric menu records to
match main menus and direct children against installed IDs. The per-editor
headings/menus.trace and headings/menus.json retain the observed rows,
enabled and disabled states, unknown or ambiguous rows, and commands never
observed. A populated row is not evidence of activation. Edit > Select All
is checked separately against text selection, sheet coverage or eight
rectangle handles. Calc Cut and Paste move a formula out and back using
both toolbar and menu routes. An extra populated cell fails the ODS check.

The cascades group hovers over direct submenus and checks their native
population, matching command and visible content. This earns no credit
for the individual commands inside the pane. The views group toggles
the status bar in all three editors, Writer boundaries and whitespace,
and Calc grid lines, headers and the formula bar. Check each change,
the restored display and the sequence of menu states in the same run.
The sheet and layer arrows are inactive in the initial fixture. The
Calc Add button must produce a second empty sheet, preserve the first
sheet's values and formula, and survive Save and reopen.

After the three sessions, `coverage.jsonl` joins every installed occurrence
to verified observations from that run. `coverage.log` groups the results
by editor, surface and outcome. `exclusions.jsonl` retains duplicate or
unchanged evidence without granting credit. A failed session still contributes
its recorded observations. Controls never reached stay untested. Check the
editor status files and session logs separately for document failures.

The popup case exercises the native toolbar controller in each editor.
It requires a page number field in Writer, a shifted formula after row
insertion in Calc and rectangle geometry in Draw. Check the archive
assertions independently using
`python3 -IB ss2-16/check-palette-effects251.py /path/to/controls.jsonl`.
The host fixture check alone gives no live control credit.

The session groups cover selected functional regressions. They do not exercise
every control, measure cold startup or qualify physical hardware.

## Current Motif integration sequence

Complete the native implementation across Writer, Calc, Draw and shared
Weld surfaces before running the next test batch. Keep the inventory,
fixture code and command mappings current during development. Individual
controls, dialogs and toolbar families are part of one coding pass.
Defer host tests, build verification and guest exercises until that pass
covers the outstanding native UI work. Then run the integrated checks
and repair defects against those results. Retain the package audits,
explicit failures and separate ledger entries for untested controls.

After the implementation pass, run the host fixtures together from
`lo-replay`. Supply the upstream source, unpacked LibreOffice directory
and the matching kit's generated icons directory explicitly.

```sh
python3 -IB local251/motif.py "$source" "$package" "$kit/icons" > "$report"
```

For the first integrated live-toolbar build, compare the transfer with
the archived 743 outputs using `python3 -IB local251/review-motif.py "$kit" "$destination"`.
The review requires exactly one additional menu-bar object and one updated
Weld object, unchanged editor engines, verified link placement and matching
native and executable entry points. Keep the prior sealed files intact.

The v4 toolbar changes require a full kit and placement review. Compare the
transfer to the pinned 746 archive with the same review command. The allowed
object changes are the new layout manager overlay, its menu window caller,
the Weld builder for interim toolbar popups and the Writer mail merge handler. The review checks the previous object
hashes, both Writer links, the executable and plugin pairing, and unchanged
provider helpers. A v3 executable cannot drive a v4 plugin.

Regenerate the catalog from the matching installed package and fixed icons
when changing toolbar definitions or palette data. The popup checks compare
each generated resource with the matching staged plugin. Run the full host
suite against the new package before starting guest qualification. An older
plugin cannot establish that newly added popup records are present.

```sh
python3 -IB ss2-16/toolbar-catalog251.py "$package" "$kit/icons" > media251/extra-tools251.hxx
```

The inventory separates hidden XML entries, fixed bars, popup links and
additional toolbar occurrences by installed visibility and context policy.
The host catalog check compares each compiled command in order including
duplicates. Neither an icon mapping nor a menu alias counts as a successful
toolbar interaction. Test View visibility changes, selection-driven changes,
multiple frames, close and reopen, and the actual command effects separately.

Every independent fixture runs even after an earlier failure. The command
exits nonzero for a failure or an unmet prerequisite. Its temporary directory
owns the generated adapters, temporary executables and inventory. The JSON
report includes the static review and control counts. A passing host run
earns no live control coverage. Retain the separate cross-build, package
audits and 64 MiB SS2 regression session.

## Writer clip diagnostics

Use `python3 -IB local251/run.py test --trace-clip` for a private campaign
that compares the ordinary Writer fixture with the Undo and Redo fixture.
The diagnostic flag changes the package receipt. Leave it off to return to
the ordinary plugin. The trace is a sequence of changes, so use the screen
captures for timing. See the private caret comparison in TESTING.md.

## Suite replay and new source revisions

This is the diagnostic 771 build, based on the sealed kit166 and its reviewed
transfer and provider bundle. The compiler uses the original cross toolchain
and historical absolute names inside a read-only volume. The full replay uses
private writable copies for generated makefiles, library staging, links and
scratch files. Its object lists still depend on the archived build products.
The reviewed 771 transfer is the replay reference. The 746 transfer remains
the reference for the independent UI change review. The newly returned files
and provider bundle supply the full package assembly. Comparison covers paths,
contents and owner execute bits of suite outputs except top-level diagnostic
logs, plus the provider manifest and the native font probe. All four package layouts must match the reviewed checksums outside
the separately verified native plugin. The comparison with 742 also checks
that the file inventory and library interfaces remain unchanged. For 747 through 771
the Writer engine must match the reviewed raw link's code in all four
layouts. All other library code outside the plugin must remain identical.

The explicit `--sealed-types` option verifies the kit138 manifest and the
reviewed shared interface list. Omit it to regenerate that same list from
the four original build508 executables when the full archive is available.

For an edited core, commit the recipe and create a **new** kit with the
existing suite-batch command. Use absolute paths and the digest printed
by each preparation. The draft and final kit must use the same source revision.
The placement worker verifies the desktop and returns only the four link and
string ordering records. Use new destinations outside the kits.

```sh
python3 -IB media251/suite-batch251.py prepare "$baseline" "$draft" --placement "$placement" --trace-services --sealed-types
python3 -IB local251/core.py "$draft" "$draft_digest" "$proofs" --placement-only
python3 -IB media251/suite-batch251.py prepare "$baseline" "$kit" --placement "$proofs" --trace-services --sealed-types
python3 -IB local251/core.py "$kit" "$digest" "$destination"
```

This separate cross-build exports `work/transfer.tar`, `providers/bundle` and
`font-check` for independent review. A new kit requires review of the
placement, object receipts and provider pairing before staging. It cannot
replace the pinned 743 package automatically. The older Solaris 7 source
bootstrap is described in [the port instructions](../../README.md).

The incremental path accepts tracked changes to the native panel files listed
in `run.py`. Untracked files are excluded. The `build` command only compiles
the selected plugin units. Other tracked product changes require the full suite and
provider build and review of a new set of pins. The original kit and returned
archive remain immutable. The package receipt records the overlay separately.

The incremental worker receives the sealed media recipes, icons and selected overlay through
stdin. The compiler cache keys each of six objects on the baseline, command,
working directory and preprocessed source. The worker returns only the plugin
and checksum. All four package variants must match their approved 771 manifests outside
the native plugin. A repeat invocation validates the package contents before reuse.
A mismatch stops the run. Use `--rebuild` to regenerate damaged local output
after diagnosing the cause.

## Local storage and recovery

* `work/lo-assembly` contains kit138, inputs508 and its checksum, the SDK
  toolchain, suite742 and the pinned tdf120731.odt fixture.
* The separate Solaris 7 bootstrap uses `work/lo-assembly/clean7`. In a
  disposable copy of the Solaris directory, copy its `lo-first` contents
  into `lo-first/` and its `downloads` directory into `lo-replay/`. Supply
  its `overlay.tar` as the second argument to `lo-replay/replay.sh`.
  All these inputs remain local and outside Git.
* Keep `work/lo-runs/assembly/{build508,plain508}`, `work/lo-runs/prngd-trial`,
  `work/lo-runs/motif743/{transfer.tar,bundle}`, the reviewed 746, 747, 748, 749, 750, 752, 754, 756, 757, 760, 767 and 771
  transfers, provider bundles and font probes, the 747, 748, 750 and 766 placement inputs
  and kits 151, 153, 154, 156, 157, 159, 161, 162, 163, 165 and 166 under `work/lo-assembly`, the full UI source in
  `repos/libreoffice` and the private QEMU lab in `work/ss2-lab`.
  The login helper and firmware stay outside Git.
* Docker keeps the baseline, SDK, one object cache and a staging volume.
  Incremental uploads reuse the object and staging caches. Full builds
  use private scratch space in the same container. The full replay
  command checks for 24 GiB of free space.
  Protect `sst-lo-baseline-743`, `sst-lo-inputs-743` and
  `sst-lo-1215-sdk-bccdc4` from pruning. The supplemental volume holds 1,462
  inputs including dereferenced UNO controls and the preview hint. Each
  full build checks its manifest before use. The old `seed.sh` describes
  the original baseline migration only and needs the retired compiler.
  Copy the three named volumes and the pinned image when moving hosts.
* `work/lo-runs/local251` holds the lock, current package, receipt, stage log
  and last two test reports. One guest runs at a time. Each editor reuses
  one boot across its cases. Setup and child overlays are removed after
  shutdown. The runner never prunes unrelated guests, images or volumes.
* A forced host shutdown can bypass cleanup. Check the lock, guest process
  and backing chain before removing abandoned assembly or session directories.
  A guest's `owner251` file names its originating session. Never delete a
  backing image while any child overlay is in use.
