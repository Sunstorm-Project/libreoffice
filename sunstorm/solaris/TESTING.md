# Development checkpoint

Target one usable graphical application at a time with 16 MiB total RAM,
8-bit X and BlueSCSI-class disk performance. The current build has not
qualified at that limit. No physical hardware results are claimed here.

## Solaris 2.5.1 SS2 QEMU development runs

The 64 MiB Writer build with embedded Motif scrollbars opened a blank ODT,
accepted text, scrolled by keyboard, saved, exited and displayed the saved
text after restarting. The archived document passed ZIP integrity and
content checks. Peak sampled process RSS was 44,704 KiB and peak brk extent
was 17,152 KiB. The last sample reported 28,624 ms user CPU, 5,084 ms
system CPU and 9,780 major faults. These samples include shared mappings,
and brk extent is not live heap usage. The disk was uncapped. The initial
Writer invocation missed two optional tracing and linguistic demand flags.
Do not compare its timing directly with a controlled low-memory run.

The same build rejected svt/ui/tabbuttons.ui in Calc and Draw. This
checkpoint includes the subsequent embedded icon button group. It passed
the SPARC cross-build and library comparison checks. Guest confirmation
is pending. A clean generated method inventory cannot establish that
every UI file or interaction is supported.

## Preview experiment

The lean profile disables saved thumbnails and recent document thumbnails.
Draw still generates page previews. The preview-demand build preserves
explicit requests and can skip offscreen requests on full cache refresh.
Compare SST251_PREVIEW_VISIBLE=0 and 1 with SST251_PREVIEW_TRACE=1 using
the same 24-page drawing from preview-fixture251.py. Verify newly visible
pages, stale page updates and clipboard requests. Measure CPU, paging and
process memory separately from cumulative rendered bytes. No preview
savings are assumed.

## Still required

Retest all three modules at 64 MiB before final 16 MiB tests. Compare
startup, edits, scrolling, saving, reopening, rendering and page faults
on private overlays. Keep storage settings and profile inputs fixed.
Exercise the system clipboard in both directions and test native
navigation controls with mouse and keyboard. Record physical results
separately from emulation.

## Embedded navigation retest

On the 64 MiB Solaris 2.5.1 SS2 guest, the navigation group in aeb570f97
cleared the tabbuttons.ui failure for both applications. Calc then rejected
modules/scalc/ui/inputbar.ui. Draw painted its full page, rulers, toolbar
and page thumbnail. One traced visible preview was 95 by 123 pixels,
46,740 bytes, with supersampling off. This sample is not a cache total.
Use preview-report251.py on individual application logs for comparisons.

The Draw edit and normal exit checks were inconclusive. The emulated mouse
did not move in response to monitor commands, and the window remained
after the keyboard quit attempt. The main thread sampled in select inside
Application::Yield. The private guest was closed. No successful save or
reopen of the Draw document is claimed.

The next change adds native embedding of Calc's application-managed editing
surface and up/down buttons. Verify expansion, scrolling, focus, edits,
resize and teardown in a guest before treating the formula bar as working.

### Solaris 2.5.1 SS2 QEMU, 64 MiB, 8-bit CDE, 8bbdff431

The following process samples come from separate runs in one guest using
ISO media. They do not establish minimum RAM or BlueSCSI performance.
Guest CPU times include work through the last sample.

| Run | Peak RSS KiB | Peak brk KiB | User ms | System ms | Major faults |
| --- | ---: | ---: | ---: | ---: | ---: |
| Calc edit and save | 43600 | 16656 | 23143 | 4074 | 9553 |
| Calc reopen | 42508 | 15232 | 16621 | 3255 | 6805 |
| Draw edit and save | 45492 | 14248 | 25575 | 3579 | 7374 |

Calc displayed 21 and 42, scrolled to row 44 and returned. The ODS
contained the expected numeric cells and formula of:=[.A1]*2. Both
cell images matched on reopen. Moving A2 to A1 to B1 left stale formula
glyphs. Retest those transitions after clearing the damaged backing area.

Draw opened a writable copy of pages.odg with SST251_PREVIEW_VISIBLE=1.
Tab and F2 entered object editing. Select all, replace with Sunstorm SS2,
escape twice and save. Page Down showed page 2 and Page Up restored the
edit. Quit returned to the shell. The transferred ODG passed ZIP and XML
checks with 24 pages. Seven preview renders had offscreen=0, including
a repeat of the first page. These counts do not measure retained RAM.

Draw reopened with Sunstorm SS2 visible on page one and exited normally.
The reopen run peaked at 43716 KiB RSS and 13536 KiB brk, with 5535 major
faults, 16715 ms user CPU and 3033 ms system CPU.

### Draw disk preview experiment

Build with preview-demand251.sh and stage with PREVIEW251=1. Use a writable
copy of pages.odg and SST251_PREVIEW_TRACE=1. Compare SST251_PREVIEW_VISIBLE=1
alone with SST251_PREVIEW_DISK=1, starting a new process for each run.
Scroll from the start into the middle, to the end, then back. Resize the
pane and edit a page. Save, close, and reopen. Keep each full log separate
and run preview-report251.py on each.

The disk mode requests the visible range plus the immediately preceding
and following pages when present. Check range251 (zero-based indices)
against preview251 (internal Draw page numbers). Verify disk251 reads
on return, fresh writes after editing, no compactor-init in disk mode,
and correct images after resizing. Cache byte counters include marked
copies and exclude transient buffers, allocator overhead and file pages.
Check RSS, CPU, faults and scroll latency independently. Test an unavailable
store and full disk for a usable document and correct re-rendering.
The temporary store uses /var/tmp, unlinks at creation, and limits the
shared file to 4096 blocks of 16 KiB. Check the filesystem backing /var/tmp
before treating guest results as disk-backed. A new process starts cold.

### SS2 Draw disk round trip, 64 MiB, Solaris 2.5.1 CDE, 8-bit QEMU

With the 24-page fixture, page down from 1 to 24, then page up to 1.
Capture pages 1, 8, 16, 24, 16, 8 and 1. Page steps had 650 ms waits plus
monitor overhead and six-second capture pauses. The guest reported UFS for
/var/tmp. Installation media were on an uncapped virtual CD. This test
does not qualify BlueSCSI timing, physical SPARC or the 16 MiB target.

At 84b7174fc the disk option failed every write (41 attempts, 24 pages).
WriteDIBBitmapEx returns false for opaque bitmaps in this upstream build.
Using the ordinary DIB writer and reader for opaque previews gave 24
successful writes, 17 reads of 35478 bytes each, zero write failures and
zero compactor initializations. No page required a second render.
All seven main canvases matched the visible-only run. The entire frame
matched at initial open and all three return stops. The three other
outbound captures differed within the thumbnail strip.

| Mode | Bitmap peak bytes | RSS KiB | brk KiB | User ms | System ms | Minor faults | Major faults |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Visible requests, retain visited | 1121760 | 43332 | 14672 | 54944 | 4483 | 53662 | 5470 |
| Disk, one neighbor per side | 397290 | 42320 | 13808 | 53140 | 5268 | 51218 | 5968 |

These are individual sampled runs. The visible-only run used a warm guest
and waited longer before navigation. Disk mode used a fresh overlay. The
cache trace measures a 724470 byte reduction. Do not attribute the whole
RSS difference to previews or infer a speedup. Edit invalidation, resize,
alpha, store failures and constrained-memory behavior remain open.

### SS2 Cairo source and destination mapping experiment

Use bands251.sh in the replay container with paint-bands251.inc alongside
bands251.py. Use SST251_PAINT_BANDS=1 for integer-aligned Xlib paints on
distinct 8-bit drawables. The default remains the control. With
SST251_PAINT_TRACE=1 and large251.so preloaded only on soffice.bin, copy
lines beginning with paint251 or large from each application log to the
serial stream before the exercise251.sh vmstat transfer. Run
paint-report251.py with the capture and the workload names in order.
The trace threshold is 131072 bytes. libc and its caller may report the
same allocation, so byte totals from these records are misleading.

Use pages.odg with disk previews, strip-writer.odt and strip-calc.ods.
Open each separately, Page Down, then Page Up for Draw or Ctrl+Home for
the editors. Capture after each step. The first attempt remapped converted
pixels back onto the source drawable. The control comparison showed 167
changed pixels along Draw's right edge. Marking the private read-only copy
unchanged before unmapping eliminated those differences in all three
Draw captures. Writer matched on open and return, with a blinking caret
in the Page Down comparison (31 pixels). Compared area [10,1138) x [30,889).

Solaris 2.5.1 SS2 QEMU, 64 MiB, 8-bit CDE. Each row gives sampled process
maxima for a single run. The baseline and corrected builds used separate
private overlays with uncapped ISO media. Guest CPU includes tracing.
This is a heap experiment, not a minimum-RAM or speed qualification.

| Workload | Heap KiB | RSS KiB | Largest request B | User ms | System ms | Major faults |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Draw control | 13536 | 43096 | 2568192 | 19457 | 3578 | 5965 |
| Draw paired | 8640 | 42744 | 432024 | 20995 | 3660 | 5273 |
| Writer control | 14440 | 43336 | 3919500 | 19256 | 3743 | 6289 |
| Writer paired | 7440 | 41888 | 496736 | 19769 | 3534 | 5482 |
| Calc control | 17232 | 44868 | 3919500 | 30972 | 4761 | 7056 |
| Calc paired | 9448 | 43364 | 292352 | 25819 | 4248 | 6621 |

The Calc rows use a repeat control in the corrected guest with the same
application-title readiness check as the paired run. All three Calc frames
matched across the whole screen. The first control used an ambiguous
terminal text match and captured a transient grid state. Its heap peak
was also 17232 KiB (RSS 43896 KiB, CPU 22242 user and 3859 system ms).
The run order was Draw paired then control, Writer control then paired
and Calc control then paired in the initial guest. The corrected guest ran
Draw, Writer and Calc paired then Calc control. CPU and RSS should be
repeated without diagnostic interposition before claiming speed or
steady-state memory benefits. The change is opt-in pending those tests.

### Paired Cairo and disk previews at 16 MiB

The untraced image combines libsdlo.so e0defb1d44e7b3f39f21ba954f489146dd36a49c8b2269b2d923ad7d8fe82a48
and libcairo-lo.so.2 b56718c77c43a6978898211d2f716f435973b947402c77969509812ef01055a7.
Use the exercise and office-run scripts without the large allocation
interposer. Copy the staged CD contents into a new /export/home/lo37 in
the staging guest. Verify with diff -r, sync, halt and exit the emulator.
Use that disk as SS2_UFS_BASE with SS2_TEST_RAM=16 and SS2_DISK_CAP=4
in boot.sh, with a fresh overlay per application and no CD.

Run paired-ufs251.sh VM APP OUTPUT from ss2-16 with a focused CDE terminal.
APP is writer, calc or draw. OUTPUT must be a new directory. The driver
expects the neighboring media251 metrics251.py and verify-saved.py on
the helper path. Use paired-io251.py on the resulting APP-io.tsv.
Each action includes a four-interval disk settling check. Intervals
include test waits. Disk counters are whole guest, including swap.
The three QEMU SS2 guests ran concurrently with Solaris 2.5.1, 8-bit GX
and CDE. Each disk had a combined 4194304 byte/s throughput cap. This does
not reproduce physical SPARC timing or BlueSCSI latency.

| Initial run | Reads to open MiB | Save reads MiB | CPU through exit s | Major faults | Peak brk KiB | Peak RSS KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Writer | 418.53 | 111.05 | 108.141 | 116962 | 9880 | 9636 |
| Calc | 443.11 | 94.17 | 96.917 | 117248 | 8992 | 9820 |
| Draw | 501.01 | 84.83 | 109.725 | 116426 | 9472 | 9620 |

All three produced valid archives. Writer saved two paragraphs on
separate pages. Calc saved numeric 21, numeric 42 and of:=[.A1]*2.
Draw saved the edited first text box and retained all 24 pages.
The observed disk pressure is excessive even when operations finish.

Each application exited normally, reopened the saved document in a new
process with a fresh profile, then exited again. Writer displayed the
saved paragraphs on the first and second pages. Calc's two digit images
matched at the alternate grid offset (105,151). Draw showed Sunstorm SS2
on page one and the status bar showed 24 pages.

| Reopen | Reads to display MiB | CPU through exit s | Major faults | Peak brk KiB | Peak RSS KiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Writer | 455.62 | 70.102 | 78209 | 7456 | 9688 |
| Calc | 490.01 | 78.048 | 83589 | 9368 | 9656 |
| Draw | 501.05 | 65.438 | 84226 | 8712 | 9568 |

Read totals run to the settled checkpoint. Process counter maxima come
from watch251 samples and can miss short peaks. In particular RSS on a
constrained guest reflects page eviction. It cannot establish that the
working set fits in RAM. No hardware or responsiveness claim follows.

### Calc startup read attribution on the paired 16 MiB image

For the separate SS2 trace run use the same immutable UFS base and stage
as above. Export SST251_UFS_PREFIX=/export/home/lo37/ for both mapping
and reporting. The default remains /export/home/lo251/ for earlier disks.
Run these from ss2-16, with RAW a flattened copy of the halted base disk,
STAGE the directory containing libreoffice, and TRACE containing the
QEMU blk_co_preadv reads.trace and driver symbol-io.tsv.

    python3 ufs-map251.py "$RAW" "$STAGE" >ufs37.tsv
    python3 faults251.py "$TRACE" ufs37.tsv "$STAGE"
    python3 read-reuse251.py "$TRACE" ufs37.tsv "$STAGE"

The map used for this run had the lo37 prefix set directly. The sample
ends at the last calc-open counter before entering data. Reads went from
51859968 to 505772544 bytes over 68761 requests, excluding guest boot.
The Calc menu was visible. This is one QEMU run with disk settling waits.

| Guest read source | MiB | Distinct package MiB | Repeated package MiB |
| --- | ---: | ---: | ---: |
| Code | 138.687 | 29.999 | 108.688 |
| Link metadata | 117.814 | 14.767 | 103.047 |
| Other package bytes | 43.232 | 14.889 | 28.343 |
| Swap | 77.44 | | |
| Solaris /usr | 30.68 | | |
| Remaining disk reads | 25.04 | | |

Distinct ranges are unioned by immutable file path and byte offset within
each phase. They include filesystem read-ahead. These counts cannot
establish resident memory or predict the savings from removing a library.
The shared libsofficeapp.so accounted for 130.22 MiB across all sections.
libepoxy.so accounted for 3.82 MiB. Both are included in the package rows.

Entering 21 and pressing Return added 92.21 MiB of guest reads, including
18.39 MiB from swap and 64.76 MiB from package files. Run read-reuse251.py
again with SST251_CUMULATIVE=1 on the paired trace to compare unions from
launch through each checkpoint. Distinct package bytes increased from
59.655 to 66.928 MiB. Thus only about 7.27 MiB of package reads during
this edit were first touches since launch, including any read-ahead.

### Shared configuration experiment

The branch test is an incremental private build on the keys-demand objects.
Use the staged registry from the paired 16 MiB build. Keep the original
immutable. In media251 run the following with REG an unmodified copy of
that registry and NEW a fresh directory name.

    python3 -B test-registry251.py "$REG"
    cp -R "$REG" "$NEW"
    python3 -B branches251.py stage "$NEW"
    python3 -B verify-branches251.py "$REG" "$NEW"

In the cross-build container copy branches251.py and branches251.sh to
/out/media251 and run bash branches251.sh. Use the resulting
/tmp/branches251/libconfigmgrlo.so together with the new registry. A
mismatched package will lose defaults. This is an experimental pairing.
The library SHA256 for this run was
9287d5b437ee0c471ba42575c6adabf1d93a23f17a0aca2b348a88a92b7d9c15.
The staged main.xcd SHA256 was
fd2615b56409ae9d8fa64ed1cff96ac968188b832a2c9d6d82eae1f3b0168018.

The existing loader handles six additional component trees plus independent
popup, toolbar, status bar, default fonts and font substitution sets. The
set loader detaches pending work before parsing, including when a later
override needs the set. The explicit eager diagnostic switches are
SST251_EAGER_KEYS and SST251_EAGER_UI. Inspect both keys251 and ui251 in
the application log. The original exercise driver only exports ui251 and
pending251 for these paths, so collect keys251 separately.

Host verification reconstructed all eight components and compared the
other 132 registry entries. main.xcd fell from 669904 to 394904 bytes.
Those bytes still ship separately. No RSS saving follows from this count.

A separate package-only experiment runs python3 formats251.py on a
disposable copy of the fully assembled registry. Do this only for a fixed
installation without independently removable format packages. The test
compared every default, remaining XML nodes, language files and optional
overlays. It rejected conflicting replacements and verified idempotence.
The stage had 428 unique type and filter defaults and 79 byte-identical
extra copies across 44 keys. Removing copies saved 41796 XML bytes.
This change does not defer format discovery. It is excluded from the
branch test guest to keep the comparison attributable.

### Shared configuration first Calc pass and trace attribution

The first split test used a new SS2 QEMU 16 MiB overlay with the paired
disk cap and a fresh profile. Seven frames (open, first, formula, home,
down, back and save) matched the previous paired Calc captures exactly.
The archive retained 21, 42 and of:=[.A1]*2. Through initial exit the
measured process reached 8672 KiB heap span, 9584 KiB RSS, 116259 major
faults and 118.172 CPU seconds. Opening read 444.67 MiB and launching
through exit read 870.85 MiB across the guest. A single comparison
does not establish a speedup. The first test still loaded FormWizard
and GenericCategories. Both had empty en-US overlays. Subsequent staging
skips empty resource components in the six additional trees, preserving
actual overrides. This last change has host tests only.

To attribute the previous lo37 Calc trace, first compare the stripped
library with the staged libsofficeapp.so. Both had SHA256
4658470791cdd56f78cdc907bf5a897a1c40de19af75ca491a9b93e04792b971.
Use the matching stock251/layout.map, never an instrumented library map.
In ss2-16 with SST251_UFS_PREFIX exported as above run

    python3 text-layout251.py "$MAP" > layout.tsv
    python3 text-reads251.py "$TRACE" ufs37.tsv "$STAGE" layout.tsv >objects.tsv

The 21407 ranges partition all 47778088 bytes of .text in this build.
Startup read 71780636 bytes from this section including VCL 17719956,
SFX 7753180, framework 6287800 and HarfBuzz 4893468. Across the complete
trace basic and connectivity paths in this section account for 70108 and
12976 bytes respectively. Read-ahead and shared pages prevent interpreting
these byte counts as calls or memory savings. Other libraries and other
sections are outside this object breakdown.

In media251 the private events251.sh cross-build requires the stock251
object set and the existing uno251.sh build inputs. Run in a scratch
cross-build container. The instrumented scheduler and service manager
were compiled and linked with unchanged dynamic dependencies, sonames
and defined dynamic symbol names and types. Guest validation pending.
Enable SST251_EVENTS=1 in a diagnostic run only and pass the application
log to event-report251.py. It matches overlapping requests and nested
tasks on the same thread. A request outside a scheduler task may originate
in direct event handling or a worker. No parent is inferred across threads.
The trace bounds each library to 4096 records. The reader rejects limit
markers and incomplete pairs. Do not use diagnostic runs for speed claims.

### Short label shaping experiment

Run short251.sh in /out/media251 in the private stock251 cross-build
environment. Only the shared CommonSalLayout object changes. The resulting
/tmp/shape39/libsofficeapp.so had SHA256
a9360879116873cc7b425114909564f2ab67814d2a1dd14c30f9756e67e4ff0d.
The defined symbol and dependency checks matched the stock build.
Set SST251_SHORT_SHAPE=1 only in a separate test profile. Leave it unset
for control runs. The 16 MiB configuration test runs without this change.

With a host C++20 compiler and HarfBuzz development files run in media251

    g++ -std=c++20 -O2 short-test251.cxx $(pkg-config --cflags --libs harfbuzz) -o /tmp/short-test251
    g++ -std=c++20 -O2 short-bench251.cxx $(pkg-config --cflags --libs harfbuzz) -o /tmp/short-bench251
    for font in /usr/share/fonts/truetype/dejavu/*.ttf; do /tmp/short-test251 "$font" || exit 1; done
    /tmp/short-bench251 /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf

HarfBuzz 10.2.0 in the Linux build container passed 3456 comparisons for
eight fonts including changes of scale and language. The checks include
glyph ID, cluster, flags, positions, bucket release and capacity. The
test observed 208 hits per font file in the repeated input fixture.
Four results per font and eight live buckets use at most 11584 bytes of
bucket payload on this host. The feature bypasses 128 eligible requests
after 16 consecutive misses. It retains no reference to the font.
In three host runs 60000 repetitions cycling four labels used 8.98 to
9.50 ms with reuse and 30.50 to 31.34 ms without. Cycling 32 labels used
34.98 to 36.31 ms with reuse and 31.56 to 32.20 ms without. The slowdown
on misses is a reason to keep this disabled pending real application tests.
No Solaris speedup or RAM reduction has been established.

### Private ICU export experiments

These are fixed-package diagnostics. Neither reduced ABI is a replacement
for system ICU or a supported extension interface. C++ callers outside the
inventory, symbols found by name at runtime, interposition and dynamic
loading require separate testing. Do not enable these variants by default.

Run in media251 on the exact staged program directory, including optional
providers. Transfer the resulting file and the three build and audit scripts
to the private cross container. The build uses the existing icu251 objects
and prints its new temporary output directory.

    python3 icu-inventory251.py "$STAGE/libreoffice/program" >imports.tsv
    bash /out/media251/icu-private251.sh /tmp/icu39/imports.tsv

Before any runtime comparison require both stripped control files to
match the staged originals byte for byte. For lo37 the control matched
libicuuc.so.78 8da58d4867b1510945ab25ba1a97c6d242d71a4674c335e9f9104cd2a50d39f8
and libicui18n.so.78 05285f54e246217ed285a67a998e297c22c36d004774cb664f307ffbe16d0547.
All builds emitted the existing warning about the unspecified type and
size of icudt78_dat. The ICU data file was unchanged.

The publicC variant preserves all non-C++ exports, package imports and
overlapping definitions. The private variant only requires imports and
overlapping definitions. The build checks for missing required symbols,
changed dependencies and retained symbol types, binding, visibility and
object sizes. The following totals cover both shared objects.

| Variant | Stripped bytes | Dynamic metadata bytes | SPARC relocations |
| --- | ---: | ---: | ---: |
| control | 5423008 | 1315691 | 20470 |
| publicC | 4137824 | 347780 | 14790 |
| private | 3723656 | 266840 | 13860 |

Metadata includes .hash, .dynsym, .dynstr, .rela.dyn, .rela.plt and
.dynamic. The earlier lo37 Calc run read 22.59 MiB of those sections
across these two libraries by initial idle. This includes rereads. Neither
installed size nor the metadata reduction predicts the runtime benefit.

### X11 selection shutdown and 16 MiB startup

On a Solaris 2.5.1 SS2 QEMU guest with 16 MiB, 8-bit CDE and a 4 MiB/s
UFS limit, run Calc through save, exit, reopen and exit. In the same
session run the Writer two-paragraph test. Require the saved content,
process exit, metrics and successful reopen. A disappearing window alone
does not demonstrate exit.

The original Writer saved both paragraphs but stayed alive for over ten
host minutes after the save checkpoint. The guest stack showed a one-byte
write and plugin offset 0x35020. A byte-identical control relink placed
that call in SelectionManager::notifyTermination. The worker polls the
shutdown pipe without consuming its data. The old shutdown loop could
fill the pipe while the worker closed it. The gen251 preparation now
creates the pipe before resuming the worker, sends one wakeup with EINTR
retry and keeps both ends open until join. Test both termination and
destruction, including clipboard exchange, before qualifying the change.

The first Calc opening with this plugin matched the prior screenshot.
The device counter delta was 436.43 MiB, including 79.05 MiB of swap reads.
The UFS trace accounted for 140.55 MiB of package text and 119.21 MiB of
link metadata. The respective distinct byte ranges were only 30.37 MiB
and 14.77 MiB. These measurements include read-ahead and do not measure
live heap size. No speedup is attributed to the shutdown change.

### Private graphics dispatch experiment

Use the same complete package inventory as the ICU experiment. In the
cross container run the following with the staged libepoxy.so digest.

    python3 /out/media251/epoxy-private251.py /tmp/icu39/imports.tsv \
        750fea9c931a0ab0ad0995e99ccf5aca5b68277a3873b9f715f75546a22ffffe

The script requires a matching control, rebuilds the two generated
dispatch objects with separate function and data sections, and limits
the exported GL dispatch entries before garbage collection at link time.
It checks the retained symbol contracts, dependencies and new imports.
The lo37 package referenced 51 distinct names. The stripped control had
847972 bytes and 6838 SPARC relocations. The trial had 127632 bytes and
146 relocations. It is private to this inventory. Runtime lookups by name
and unlisted extensions are outside the audit. Keep it out of default
packages pending runtime testing. This is a size experiment, with no
measured RAM or startup savings yet.

### Demand paging for binary UNO type registries

Run `bash /out/media251/registry-demand251.sh` in the Solaris cross
container after uno251.sh. This changes only the mapping request in
unoidlprovider.cxx. SAL implements RandomAccess by touching each page.
Passing zero retains the shared mapping and header checks while leaving
page population to the OS. The source IDL parser and other SAL callers
are unchanged. This does not defer provider registration.

The script relinks the original object set, rebuilds a control from
source and requires the two stripped libraries to match. It compares
dynamic symbols, object sizes, SONAME and dependencies with the trial.
On the lo37 package all three libunoidllo.so files were 434336 bytes.
Both controls matched the staged SHA256
6d95b2c1acb66b9d6726d09779257cd2fc55501e228a531bf9bde8bb67ce8100.
The demand variant was
6545ed630caa0940e92d28e255416d73958b43e939c71ad64c8c223c1b7c729a.
SPARC disassembly confirmed a zero flag argument at osl_mapFile.

The original three binary registries span 269 pages of 4096 bytes.
On the selection-fix Calc opening, reads 10563 through 10573 inclusive
covered all 356352 allocated bytes of oovbaapi.rdb, including UFS tail
padding. No later opening reads touched this file. Compare the same
UFS extents on the trial, including the first edit, save, reopen and
explicit type lookup. Report whole-guest reads and paging separately.
The forced touch count is not a measure of resident memory saved.

### Calc formatter preparation trial

The selection-fix SS2 run completed both Calc exits. Seven initial PNGs
matched the prior configuration run pixel for pixel. The saved ODS passed
ZIP validation and retained 21, 42 and of:=[.A1]*2. check-cells251.py
matched the reopened digits at (105,151). These measurements precede
the formatter, type reader and graphics dispatch experiments.

| 16 MiB QEMU process | Peak RSS KiB | Peak heap span KiB | CPU seconds | Major faults |
| --- | ---: | ---: | ---: | ---: |
| Calc open through edit, scroll, save and exit | 9676 | 8672 | 95.930 | 117952 |
| Calc reopen through exit | 9780 | 9080 | 68.222 | 83038 |

The whole guest read 436.43 MiB to open, 92.05 on first entry, 66.60 on
formula entry, 15.27 on Home, 22.51 on Page Down, 23.43 on return,
97.60 on save and 128.49 during exit. Reopening read 488.24 MiB with
125.27 MiB of repeated package text and 113.71 MiB of repeated linker
metadata. The second exit read 126.71 MiB. Intervals include the guest
desktop, read-ahead, swap, sampling and the driver's settling period.

First entry touched the Spanish, European and other locale libraries
for 5062656 bytes in total. A candidate trigger is PrepForRoMode, which
initializes the global currency table. The trial skips the read-only
formatter view for ordinary edits. Actual threaded groups set their flag
before constructing the threaded context pool and submitting tasks.
The ordinary number parser can still request currencies independently.

Run in the cross container after header251 with the original Calc build.

    bash /out/media251/formatter-demand251.sh
    FORMATTER_SIZE251=1 bash /out/media251/formatter-demand251.sh

The default control matched the staged libsclo.so byte for byte. Its
trial was 80 bytes larger. The size-optimized pair each measured 18326936
bytes and fits the fixed UFS extents. Compare like compiler settings.
Both pairs passed module-advice251.py's dynamic definition and dependency
checks. Guest validation remains open. Check plain numeric entry, explicit
currency formats, locale changes, grouped formula calculation and reopen
before considering adoption. Measure the locale reads on each path.

### Shared package rereads by file

Use a trace ending at a completed checkpoint, with its UFS block map and
the exact staged libraries. For the lo37 UFS layout run in ss2-16

    SST251_UFS_PREFIX=/export/home/lo37/ SST251_BY_FILE=1 SST251_OPEN_ONLY=1 \
        python3 read-reuse251.py "$TRACE" "$MATCHING_MAP" "$STAGE" >by-file.tsv

The TSV reports exact bytes by guest path and category. Each interval
counts repeated reads as total bytes minus the union of file ranges.
The optional cumulative mode resets at each application's open-start.
The gap between applications is omitted. The aggregate mode reproduced
the original single-app Calc report byte for byte. A two-application
fixture checked duplicate basenames, cross-phase reuse and counter reset.

In the selection-fix run, opening Calc read 436.43 MiB across the guest.
Writer opened after Calc exited twice and read 390.57 MiB. The rows below
are repeated package reads within each opening, in MiB, including
read-ahead. Totals include sections other than text and link metadata.

| File | Calc text | Calc link | Calc total | Writer text | Writer link | Writer total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| libsofficeapp.so | 55.62 | 38.17 | 106.71 | 48.35 | 34.58 | 93.57 |
| libicui18n.so.78 | 0.31 | 16.16 | 16.57 | 0.54 | 13.86 | 14.53 |
| libstdc++.so.6 | 2.14 | 10.84 | 14.19 | 1.48 | 9.61 | 11.84 |
| libuno_cppuhelpergcc3.so.3 | 6.67 | 1.50 | 8.97 | 6.48 | 1.18 | 8.44 |
| libicuuc.so.78 | 0.83 | 5.37 | 7.48 | 0.73 | 4.60 | 6.34 |

These figures identify repeated I/O. They do not identify the calling
service or establish how much can be avoided by changing a library.

Regenerate the block map after replacing the registry or its loader.
The original lo37 map predates the configuration split. Checking the
selection-fix baseline with the updated map increased the attributed
repeated code reads by 3852936 bytes for Calc and 3282184 for Writer,
all in libconfigmgrlo.so. The device totals and five rows above did not
change. Use the installed 488528-byte configuration library in this stage.

### Shared code size trial

The selection-fix openings read 3876 distinct 4 KiB pages intersecting
libsofficeapp.so text in Calc and 3690 in Writer, with 3424 in common.
These are file pages across each opening, including read-ahead. They need
not be resident simultaneously. The shared-size251.sh experiment selects
27 upstream objects with repeated page reads in both applications.

After stock251 in the private cross container, run
`bash /out/media251/shared-size251.sh`. It extracts gbuild's commands,
compiles the selected objects for size, retains link order, and compares
the stripped control with stock251.so. The intermediate trial exposed five
new weak definitions. Use only the limited result after checking that
imports, exported names and types, object sizes and dependencies match.

| Variant | Stripped bytes | SPARC relocations |
| --- | ---: | ---: |
| Control | 66931072 | 406801 |
| Limited | 66480216 | 406775 |

Both had 23403 dynamic definitions and 1527 imports. The limited SHA256
was 6b158a7a04a582c9690218934ee1605b089a03d9de567c61e729b61e08edbdc0.
The private combined replay pairs this library with publicC ICU, the
limited graphics library, the demand-paged type reader and the size
optimized demand formatter. The refreshed package inventory found no
new unresolved imports. Compare the combined result against the selection
fix alone. It cannot isolate the effect of individual changes.

### Writer shutdown and deferred thesaurus discovery

On the 16 MiB SS2 QEMU selection-fix baseline, Writer exited after
saving and again after reopening. The ODT contained both paragraphs
("Sunstorm SS2" and "Second page"). Final and reopened views matched
the earlier paired replay except for the blinking caret. The first
open and reopen sampled peak RSS of 9784 and 9908 KiB respectively.
The guest still recorded 113707 and 78563 major faults in these phases.

The next language trial is separate from the six-library comparison.
With SST251_LINGU_DEMAND set, leave grammar discovery active because
Writer checks HasGrammarChecker before requesting the iterator. Defer
thesaurus discovery until a query or configuration operation needs it.
The isolated SPARC link was 66931584 stripped bytes. Combining with
the limited size build produced 66480848 bytes and 406775 relocations,
with the same 23403 dynamic definitions and 1527 imports as control.

Runtime validation remains pending. With SST251_LINGU_TRACE enabled,
check unused startup, edit and save, first and repeated synonym queries,
and a missing provider. Change one of two configured locales before
first use and verify both after discovery. Repeat with a disabled
provider and an extension change. Confirm grammar still runs. Compare
CPU, paging, RAM and first-use latency with the earlier language mask.

### Solaris symbol lookup locality

For the 16 MiB SS2 QEMU selection-fix control, use the matching UFS map
and installed ELF files. SST251_BY_SECTION=1 enables detailed output
grouped by ELF section, including read-ahead. Run from lo-replay.

    SST251_UFS_PREFIX=/export/home/lo37/ SST251_OPEN_ONLY=1 SST251_BY_SECTION=1 \
        python3 ss2-16/read-reuse251.py "$trace" "$map" "$stage"
    python3 media251/symbol-layout251.py --by-bucket "$combined/libreoffice/program" "$newdir"

Repeated reads within startup for libsofficeapp.so, in bytes

| App | .dynstr | .dynsym | .hash | .text |
| --- | ---: | ---: | ---: | ---: |
| Calc | 26654860 | 9640128 | 3116216 | 58318308 |
| Writer | 24020692 | 8601260 | 3057976 | 50696748 |

The trial places names in the same SysV hash chain near one another.
It preserves lookup order, symbol indices and names, pinned strings and
all bytes outside symbol name offsets and the dynamic string table.
For each nonempty chain, count distinct 4 KiB string pages touched by
visiting all its names, then sum across chains. The second model sums
the same count over every nonempty prefix of each chain.

| Combined build | Full chains before / after | Prefixes before / after |
| --- | ---: | ---: |
| Shared core | 25206 / 13182 | 44432 / 25596 |
| Writer | 20104 / 11806 | 32308 / 20335 |
| Calc | 14371 / 6959 | 26951 / 14652 |
| Draw | 8383 / 5287 | 12688 / 8488 |

These counts weight each lookup equally and ignore cache residency.
Compare actual reads, paging, CPU and rendering against the unchanged
combined build before adopting this placement. Guest validation pending.

### Private application exports

Use the exact combined package before symbol layout changes. The inventory
requires all shipped modules and providers. Rebuild the plan after every
package change. From lo-replay/media251 on the host, then in the existing
cross container with the same plan mounted, then back on the host, run

    python3 module-private251.py inventory "$stage" "$plan"
    python3 module-private251.py link "$plan" "$formatter/demand"
    python3 module-private251.py verify "$stage" "$trial/private"

The link step prints the scratch trial path. It needs the info and
preview-demand builds plus the matching Calc formatter objects. Each
stripped control must reproduce the staged SHA256. The trial localizes
only strong C++ functions with default visibility unique to one ELF.
It checks the dynamic interface delta, object sizes, SONAME and dependency
order. The host verification rescans the other staged images for references.

| Library | Localized names | Control bytes | Trial bytes |
| --- | ---: | ---: | ---: |
| Writer | 8899 | 19763288 | 19092128 |
| Calc | 4913 | 18326936 | 17960432 |
| Draw | 1643 | 8715944 | 8568888 |

Fresh program directory scans found 22156 distinct imported names on
both sides and identical sets of 793 names undefined within the directory.
The existing private-data251.py inventory still emitted the same 5745
type names. This trial does not establish compatibility with additional
plugins or runtime string lookups. Check startup, editing, scrolling,
save, reopen, optional provider activation and first and repeated dialog
use in the guest before adoption. RAM and I/O effects remain unmeasured.

### Shared code reads while scrolling

For the sequential SS2 QEMU replay with the selection shutdown fix,
16 MiB RAM and 4 MiB/s UFS, run from lo-replay/ss2-16

    python3 phase-cost251.py "$vm" --apps calc writer draw --modes open
    SST251_UFS_PREFIX=/export/home/lo37/ SST251_SCROLL_PAGES=1 \
        python3 read-reuse251.py "$vm" "$map" "$stage"

The process sampler and the host checkpoints use different clocks.
Estimate process boundaries from successive periods without major faults
and with CPU below 20 ms per guest second. Require the same boundaries at
15 and 18 seconds and one per expected action. This cannot rule out a
coincidental match. Quiet CPU is reported separately. Each first session's
active plus quiet CPU, summed major faults and peak sampled RSS reproduced
the original process totals. Device reads include the entire guest.
The action intervals include driver waits and do not measure input latency.

| App and action | Estimated active CPU ms | Estimated major faults | Guest reads MiB |
| --- | ---: | ---: | ---: |
| Calc open | 50609 | 56189 | 436.43 |
| Calc Page Down | 4001 | 2803 | 22.51 |
| Calc save | 8992 | 14089 | 97.60 |
| Writer open | 55746 | 51401 | 390.57 |
| Writer Page Down | 7184 | 2154 | 16.14 |
| Writer save | 13037 | 16333 | 114.39 |
| Draw open existing drawing | 46225 | 62173 | 468.32 |
| Draw Page Down | 1952 | 2383 | 19.65 |
| Draw save | 8069 | 12270 | 83.38 |

Count distinct 4 KiB file pages intersecting libsofficeapp.so .text
in each direction. These include filesystem read-ahead. A read does
not prove execution of a particular function.

| App | Page Down | Return | Read in both |
| --- | ---: | ---: | ---: |
| Calc | 1057 | 1064 | 963 |
| Writer | 777 | 777 | 706 |
| Draw | 1144 | 1049 | 1007 |

All six intervals read the same 451 pages in common. Repeated reads of
linker metadata within each Page Down were at most 0.21 MiB per app.
Evaluate scrolling separately from startup when changing symbol layout.
Draw's first session peaked at 9960 KiB RSS with 93107 ms CPU and
112760 major faults. The saved 7450-byte ODG passed ZIP and XML checks
with 24 paragraphs including Sunstorm SS2. Opening, editing, both scroll
views and save matched the earlier paired screenshots. Selection differed
in a 2 by 17 pixel caret rectangle.

### HarfBuzz compiler size trial

The SS2 control completed Draw reopening and exited. The reopened
screenshot matched the paired reference pixel for pixel. Peak sampled
RSS was 9620 KiB, with 75848 ms of process CPU and 82790 major faults
through exit. The page and CPU phase estimates reconciled to all six
sample logs for the three applications.

Meson placed -O3 after the toolchain's -Os. The private SPARC archive
trial appends -Os to each original compile command except hb-draw.cc,
where doing so introduced a new sqrtf import. Recompiling that unit at
its original setting reproduced the original object byte for byte.
No shaping features were disabled. In the cross container run

    cd /out/media251
    python3 hb-size251.py
    python3 hb-size251.py --subset
    SST251_HB="$shape_dir/libharfbuzz.a" \
    SST251_HB_SUBSET="$subset_dir/libharfbuzz-subset.a" bash shared-size251.sh

Use the absolute directories printed by the first two commands. The
archive membership and order checks cover 57 shaping and 22 subsetting
objects. The trial reused the previously compiled 27 size-optimized
objects and ran the control, trial and limited links. Compare against
the limited build with the original archives to isolate this change.

| SPARC artifact | Original bytes | Trial bytes |
| --- | ---: | ---: |
| Shaping archive | 2920264 | 2626142 |
| Subsetting archive | 4800518 | 4291398 |
| Stripped shared core | 66480216 | 64818896 |
| Shared core .text | 47309940 | 45653104 |

The limited trial retained 23403 definitions, 1527 imports, object sizes
and dependencies. SPARC relocations increased from 406775 to 406818.
The stripped SHA256 was
483840669ce20723aae8342a644d9772b4999bfc9964d66039da1b5f72c1610a.
The verified overlay is a separate test against the six-library build.
Measure paging and CPU, compare all rendered views, and check complex
text shaping and PDF font subsetting before adoption. No measured
runtime saving is attributed to this build yet.

### Expanded shared code size trial

Use SST251_EDIT_SIZE=1 with both HarfBuzz paths in the archive trial
above. The extra list comes from text-reads251.py on the selection-fix
control with the matching .text map. Rank the remaining C++ objects in
the existing shared-size251.sh library targets by total code bytes read
outside start, open, reopen and exit checkpoints, including read-ahead.
The first 85 accounted for 49381180 bytes. Keep upstream compilation
settings for 14 objects that changed the dynamic interface. Keeping
salvtables and vclxwindows at their original settings also removed
2505 of the extra 2914 relocations. The list contains the remaining 69.
The private build reused the original 27 size objects, confirmed that
all 96 replacements reached the link, and passed the limited ABI check.

| SPARC core | File bytes | .text bytes | Relocations |
| --- | ---: | ---: | ---: |
| HarfBuzz trial | 64818896 | 45653104 | 406818 |
| Additional 71 | 64027840 | 44788608 | 409732 |
| Additional 69 | 64179608 | 44985292 | 407227 |

The final stripped SHA256 was
1a5be1df548e511e3a2f8b79a84e4e9e3c5d0eb56298a4549d01e45b1f8f0ed4.
Compare the 69-object overlay with the HarfBuzz trial in the guest.
No RAM or performance result is established for this build.

### Six-library replay against the selection-fix control

In 16 MiB SS2 QEMU the first Calc opening read 382.95 MiB versus
436.43 MiB in the control. The trace matched the disk counters. Reads
from the two ICU files fell by 19.77 MiB combined, shared core reads
by 9.66 MiB and swap reads by 7.39 MiB. The VBA type registry accounted
for 16384 bytes versus 356352. The fresh profile copied the sample
bibliography presets on both runs. Upstream userinstall.cxx recursively
copies presets during profile creation. This does not identify a loaded
database service.

First numeric entry read 67.18 MiB versus 92.05 MiB. The Spanish,
European and other locale files accounted for zero bytes in this step
versus 5062656 in the control. The first two screenshots matched pixel
for pixel. The driver's opening interval increased from 233.9 to
261.8 seconds including waits. Do not infer a speedup or assign the
whole reduction to one change.

Formula entry read 56.69 MiB versus 66.60 MiB. Its screenshot also
matched and none of those three locale libraries was read in that
interval. These observations cover a simple numeric formula only.

### Combined Calc first session and execution probe

The six-library SS2 run completed the first Calc save and exit. The ODS
passed ZIP checks, A1 and A2 retained 21 and 42, and A2 retained
of:=[.A1]*2. All seven screenshots matched the selection-fix run pixel
for pixel. Zero observed locale file reads does not establish an absent
mapping. Neither run directly captured per-library mappings.

| From Calc launch through exit | Control | Six libraries |
| --- | ---: | ---: |
| Guest reads MiB | 882.39 | 766.45 |
| Page Down reads MiB | 22.51 | 21.18 |
| Return reads MiB | 23.43 | 21.31 |
| Save reads MiB | 97.60 | 90.20 |
| Sampled process major faults | 117952 | 102305 |
| Peak process break span KiB | 8672 | 8248 |
| Peak sampled RSS KiB | 9676 | 9732 |
| Process CPU ms | 95930 | 96902 |

These single runs show lower read volume and fewer major faults. The
break span is not live heap allocation, and these samples show no
improvement in peak RSS or total CPU. The control and candidate
were sampled through exit, before the separate reopen process.

For a separate execution diagnostic, compile against the matching
SS2 QEMU plugin header on the Mac host. Use a fresh private overlay
and working directory. From ss2-16 run

    clang -Wall -Wextra -Werror -O2 -bundle -undefined dynamic_lookup \
        -I"$QEMU_SRC/include/plugins" $(pkg-config --cflags glib-2.0) \
        executed251.c -o "$lab/executed251.dylib"

Add the following option to the single-vCPU system emulator launched
in the private guest directory. Set SST251_EXECUTED=1 in the host
environment of paired-ufs251.sh only for that guest.

    -plugin "$lab/executed251.dylib,out=blocks52,phase=phase52"

The marker file is shared with the plugin. The 31 nonzero bits in
tags52 label intervals *after* their named checkpoint. For example,
the Home bit covers the subsequent Page Down. Zero is reserved for boot
and gaps between processes. Quit QEMU normally to flush results, then run

    python3 executed251.py "$vm/blocks52" "$stage/libreoffice/program/libsofficeapp.so"

The host table is bounded at 2^21 slots. Reject traces with dropped
entries or incomplete trailers. Require at least eight supporting pages
for a candidate load address and verify full contiguous byte fingerprints
at each candidate offset. This is system-wide and lacks process IDs.
Short matching blocks can be ambiguous. A block entry does not establish
execution of every instruction or ownership of a page. Use the results
to guide code layout, never as a timing run.

The plugin loaded on the SS2 emulator. A synthetic host callback test
using the actual SPARC core matched 672 blocks with two entries each
and the expected phase bits. Separate fixtures rejected a nonmatching
block, truncated output and nonzero dropped counts. Guest attribution
remains pending.

### Calc reopen and function placement experiment

The combined Calc reopen image matched the control and the checker
recognized both cells. Reopen alone read 431.87 MiB versus 488.24 MiB.
Including the second exit, reads fell from 614.95 MiB to 547.55 MiB
and major faults from 83038 to 72801. Peak sampled RSS was 9680 KiB
versus 9780 KiB and peak break span 8624 KiB versus 9080 KiB.

CPU time including exit increased from 68.222 to 112.062 seconds.
User time increased from 33.726 to 59.059 seconds and system time
from 34.496 to 53.003 seconds. The second guest and cross compilation
overlapped this run. Repeat under isolated host load before drawing
performance conclusions. These numbers are from the uninstrumented
16 MiB QEMU guest. The execution diagnostic is a separate guest.

For a placement control, use the 96-object build described above with
SST251_FUNCTION_SECTIONS=1. For a matched profile, capture the stdout
of executed251.py in a file and pass its absolute path as
SST251_MATCHED_BLOCKS. Set SST251_REFERENCE_ELF to the unstripped
core for the traced image. Use the same HarfBuzz inputs in both builds.
The matcher checks .text hash, file offset and size before resolving
entry offsets to unique function names. The linker groups matched
sections first by number of active intervals, then by phase mask
and original address. Unmatched sections retain the regular linker
rules. Recollect the profile after any change to the traced image.

The synthetic placement test selected 40 unique window.o functions
in the control symbol table with two distinct phase masks. The test
used matching code from the selection-fix control and rejected the
different .text in the expanded size build. The resulting 40 functions
appeared in requested address order and overlapped 4 distinct 4096-byte
file pages versus 12 with function sections alone. Both limited links
retained 23403 definitions, 1527 imports and 407227 SPARC relocations.
These page counts describe the synthetic sample only. Compare actual
execution profiles, page faults and rendering before using this layout.

### Preserve transfer demand loading through Weld staging

On the selection-fix and six-library images, the original staged
LanguageTool and UUI libraries referenced lo_curl.so.4 but the replacement
libsofficeapp.so referenced libcurl.so.4 directly. A direct dependency
there makes the provider part of the loader's startup work. The packaged
provider has 27214 non-PLT relocation entries covering 280 KiB of target
pages. This is potential page traffic, not a measured RSS saving.

When the bridge is installed, weld-iso251.sh now reapplies the staging
step after copying the core. In media251, verify the exact staged
package and repeat staging after subsequent private core replacements.

    python3 curl-stage-test251.py "$stage/libreoffice/program"
    p="$private_copy/libreoffice/program"
    python3 curl-stage251.py "$p" "$p/lo_curl.so.4"

On the six-library package the three clients had 7, 8 and 0 curl
references. Tests covered initial setup, repeated setup, a replaced core,
linked reference inputs and refusal of a provider missing curl_easy_init.
The fixed core changed only two bytes in DT_NEEDED's string. The private
UFS overlay passed a complete image comparison. Guest validation of this
overlay is pending. Compare unused startup, editing, saving and reopening
against the six-library image. Check provider mappings and first, repeat
and missing provider behavior separately before drawing conclusions.

In the unmodified six-library replay Writer startup read 347.31 MiB
versus 390.57 MiB in the selection-fix control. First edit read 93.84 MiB
versus 97.20 MiB and the page break read 36.89 MiB versus 36.80 MiB.
All three screenshots matched. These figures precede the bridge fix.

### Six-library replay through reopen on the emulated SS2

Solaris 2.5.1, 16 MiB guest, 8-bit X, 4 MiB/s disk cap. Compare the
selection-fix image with the six-library image before the curl bridge
correction. Reads span open-start through reopen-exit, including guest
OS, swap, read-ahead and both process lifetimes. RSS is the maximum
sample from either process. CPU and major faults sum the last samples
from both processes. The runs overlapped other host work, including a
separate execution trace. CPU increased and needs an uncontended check.

| App and image | Guest reads MiB | Peak RSS KiB | CPU s | Major faults |
|---|---:|---:|---:|---:|
| Calc control | 1497.34 | 9780 | 164.152 | 200990 |
| Calc six libraries | 1314.00 | 9732 | 208.964 | 175106 |
| Writer control | 1413.39 | 9908 | 184.695 | 192270 |
| Writer six libraries | 1301.10 | 9756 | 258.007 | 175188 |
| Draw control | 1429.69 | 9960 | 168.955 | 195550 |
| Draw six libraries | 1317.91 | 9868 | 175.721 | 180309 |

Across the three workloads, reads fell from 4340.42 to 3933.01 MiB and
major faults from 588810 to 530603. Sampled CPU rose from 517.802 to
642.692 seconds. Each revised workload still requires more than 325
seconds of read bandwidth alone at the configured 4 MiB/s rate across
both launches. This is a throughput calculation, not measured UI latency.

Run from ss2-16 after both guests exit.

    python3 compare-suite251.py "$control_vm" "$candidate_vm"

The comparison checks 25 screenshots, the saved Calc formula and its
value, both Writer paragraphs and the ordered text of all 24 Draw pages.
Review every reported frame difference. It also checks the sequence of
device counters and reports the CPU, faults and peak resident samples.
During Writer reopen one pair of samples showed user CPU decreasing
2 ms while system CPU rose 13 ms. Total CPU and faults remained
monotonic. The stricter phase-cost251.py check rejects that interval.
All eight Calc and seven Draw frames matched. Writer differences were confined to a 2 by 16
pixel caret rectangle at Home, Page Down and return. Run the following
from ss2-16 with the corresponding UFS extent map and staged files.

    SST251_UFS_PREFIX=/export/home/lo37/ SST251_CUMULATIVE=1 SST251_BY_FILE=1 \
        python3 read-reuse251.py "$vm" "$map" "$stage" > cumulative.tsv

For libsofficeapp.so alone, compare the sum of read lengths against
the union of file intervals within each category. All values are MiB.
The initial open ends before editing or restarting the process.

| App and interval | Code read | Distinct code | Link metadata read | Distinct metadata |
|---|---:|---:|---:|---:|
| Calc initial open | 66.08 | 14.43 | 40.78 | 6.55 |
| Writer initial open | 61.18 | 13.99 | 35.74 | 6.55 |
| Calc through reopen exit | 248.81 | 19.05 | 107.87 | 6.55 |
| Writer through reopen exit | 242.93 | 17.89 | 100.00 | 6.55 |

Repeated code and loader reads already dominate during the initial
open. File ranges include speculative filesystem reads. Use execution
traces to choose function placement. These figures cannot establish how
many instructions executed, how much RAM could be saved, or physical
SPARC performance.

### Suite-wide function placement

The selection-fix text-reads251.py trace ranks the remaining shared
C++ objects by bytes read. Exclude exit phases and weight editing,
navigation and saving three times as heavily as open and reopen. The
256 highest ranked eligible units extend the existing 96. Together they
accounted for 62.56% of the attributed core code reads outside exit
phases and 64.83% during selection, edits, Home and page navigation.
This is coverage of the earlier reads including filesystem read-ahead.

For a combined build, use the archive paths from the HarfBuzz trial,
the language object directory and the control ELF matching the trace.
Run from media251 inside the cross build.

    SST251_EDIT_SIZE=1 SST251_SUITE_SIZE=1 SST251_FUNCTION_SECTIONS=1 \
    SST251_PDF_PROFILE=1 SST251_LINGU_DIR="$language_dir" \
    SST251_REFERENCE_ELF="$control" SST251_MATCHED_BLOCKS="$matched" \
    SST251_HB="$harfbuzz" SST251_HB_SUBSET="$subset" bash shared-size251.sh

The 256 extra objects can compile during profiling using
SST251_SUITE_SIZE=1 SST251_FUNCTION_SECTIONS=1 SST251_EXTENSION_ONLY=1
and SST251_OBJECTS_ONLY=1. Run suite-objects251.py with the unstripped
reference ELF and the resulting build directory. Use selected.tsv for
those objects when assembling changes.tsv before generating executed.ld.

The first cross compile completed all 256 units. The symbol screen
retained size optimization on 200. The other 56 compiled at the original
optimization level with function sections to preserve exported symbols,
avoid new imports or limit relocation growth. The final linked interface
audit remains mandatory. Neither placement nor RAM savings follow from
successful object compilation alone.

### Combined shared build and application placement

The selection-fix profile contained 1062271 records and zero reported
drops. The shared core had 239724 matched block records. The linker
received 13265 placement requests for 8559 different names. Of those,
8542 have unique symbols in both linked files. Their complete bodies
span 2345 versus 927 distinct 4096-byte file pages. There were 120
adjacent order reversals among these matched names, so the request list
alone does not prove the final order. Across all 19450 common traced
functions the page count fell from 4246 to 2962.

The limited core link preserved 23403 definitions, reduced imports from
1527 to 1523 by deferring the four profile calls and increased SPARC
relocations from 406801 to 407393. The four staged libraries together
went from 113286384 to 108165312 bytes compared with the six-library
image. The private UFS overlay matched the expected image.

Calc through reopen on this build read 1272.65 MiB versus 1314.00 MiB.
The sampled peaks were 9680 versus 9732 KiB and major faults were
169786 versus 175106. The saved formula, result and all eight frames
matched. Host workload differed across these runs. The revised run
used 96.674 sampled CPU seconds, compared with 208.964 earlier.
Do not interpret the CPU difference as a measured speedup.

For the initial Calc opening, shared core code read decreased from 66.08
to 63.12 MiB. Distinct ranges fell from 14.43 to 12.13 MiB. Repeated
reads still accounted for 51.00 MiB. Across the package, dynamic symbol
names accounted for 45.70 MiB and symbol entries for another 17.78 MiB.

For the next build, generate one matched profile per application from
the original trace using executed251.py. Store the output under each
library name with .tsv appended. Copy the 31 numbered phase tags into
tags52 in the same directory. Each phase starts after its named marker.
Use the unmodified header build of Calc to identify the donor and the
on-demand formatter build for the candidate. The other two donors are
the info and preview-demand builds. Run from media251 with the existing
module-private251.py inventory and an absolute private build directory.

    export PYTHONPATH=/out/media251
    python3 module-order251.py "$profiles" "$formatter" "$plan" "$build"
    bash module-split251.sh "$build"
    python3 module-order251.py "$profiles" "$formatter" "$plan" "$build" --link

Rank ordinary input objects by the number of distinct intervals summed
over matched functions in each object. Exclude matches outside the
application's own phases. Preserve the replacement Calc interpreter
context object. Verify final placements for each application using the
appropriate app and library names.

    python3 placement251.py "$build/reference/$lib" "$build/candidate/$lib" \
        "$build/$lib.matched" "$build/$lib.ld" "$profiles/tags52" --app "$app"

| Application | Split objects linked | Unique targeted functions | Target pages before | After |
| --- | ---: | ---: | ---: | ---: |
| Writer | 100 | 2562 | 820 | 407 |
| Calc | 99 | 2790 | 902 | 447 |
| Draw | 100 | 1879 | 495 | 283 |

Place the stripped modules and the staged combined core in a private
input directory. Preserve the curl bridge. Run the following offline.

    python3 lookup-layout251.py "$input" "$output"
    python3 module-private251.py verify "$six_library_stage" "$output"

The layout orders hash buckets by the first non-PLT relocation lookup
and colocates their symbols, version entries and names. It preserves
hash chain order and relocation targets, types, addends and symbol
identities. The inverse symbol permutation must recover the string-packed
image byte for byte. The package-wide import and definition lists matched
the previous combined package after sorting. The model only simulates
symbol and name page visits for a limited lookup stream. It omits other
DSOs, interposition, loader caches, read-ahead and the rest of the working
set. Measure the full guest workload before claiming any savings.

### Per-workload traffic and small RTL strings

From ss2-16, pass the common lo37 extent map and the completed guest
directories in chronological order. Use --through calc or --through writer
only when the later applications are still running. Output is in bytes.

    python3 suite-traffic251.py "$map" "$control_vm" "$candidate_vm"

The tool consumes the trace through the final requested exit. It verifies
the cumulative disk bytes at each checkpoint against the system disk
counters. The swap slice can contain data from any guest process. Slot
reuse prevents attribution to an allocation or to a live heap size.

Calc in the combined shared build, before the application placement,
lookup ordering and RTL string changes. All counts are MiB read.

| Interval | Whole guest | Swap | Core | App modules |
| --- | ---: | ---: | ---: | ---: |
| Open | 367.25 | 67.97 | 117.72 | 26.66 |
| First entry and formula | 125.96 | 28.22 | 34.96 | 14.04 |
| Home, Page Down, return | 54.39 | 16.68 | 14.01 | 7.20 |
| Save | 89.56 | 21.17 | 28.84 | 9.43 |
| Both exits | 222.58 | 73.07 | 54.06 | 11.96 |
| Reopen | 412.91 | 79.92 | 135.36 | 33.49 |
| Total | 1272.65 | 287.03 | 384.95 | 102.79 |

The previous six-library Calc run read 289.78 MiB from swap and 410.06
MiB from the core. Edit swap increased from 25.07 MiB. Navigation swap
was essentially unchanged at 16.69 versus 16.68 MiB.

The private SAL trial uses 4080-byte malloc chunks for ordinary RTL
string allocations of 1 through 128 bytes, rounded to eight bytes. The
pre-initialization arena stays separate. Larger requests stay with libc.
The allocator gives an empty chunk back to libc, which may retain the
memory. Sparse partially occupied chunks and mutex traffic can also cost
memory and CPU. Rebuild the string and buffer units with -Os. From
media251 run the following host stress check and cross build separately.

    clang++ -O1 -g -std=c++20 -pthread -fsanitize=address,undefined \
        -fno-sanitize-recover=all string-pages-test251.cxx -o "$tmp/stress"
    "$tmp/stress"

    SST251_CONTROL="$staged/pipewake/libuno_sal.so.3" bash string-pages251.sh

The build uses the prepared pipewake object list. SST251_MEDIA locates
mutex/wrap.flags and SST251_LIBS locates the private runtime libraries
when building from a local scratch copy. The host stress run passed all
sizes, cross-thread destruction, reuse, mixed libc storage and empty
pool checks. The original program-directory build is shadowed by the PIPE251 launcher.
All six launches in each of the two completed control runs read the
pipewake copy. Rebuilding with the pipe and socket replacements matched
that active control byte for byte. The unstripped control was 686908
bytes and the stripped candidate was 454852 bytes. These sizes cannot
be compared as a storage saving. The dynamic contract was unchanged.
The candidate SHA256 was
d6ef09b328319761383be90f8bafa7a87ca7c5281213d3623ddd360dc874e86e.
Pass PIPE251=1 and SST251_STRING_SAL pointing at the private output
directory to office-iso.sh. The staging step compares the active control
before replacing it. For an existing UFS installation, target the
pipewake copy and leave the program-directory copy alone. Use
suite-traffic251.py --require-pipewake to check the actual extents
during initial launch and reopen and reject any inactive SAL reads. The trial
is staged alongside application placement and symbol lookup ordering.
Guest measurements cover their combined effect. The host stress result
does not establish Solaris locking behavior or a RAM saving.

### Fresh and reused user state

The original exercise deliberately assigns a new home and profile to
each process. Calc in the combined shared build read 4967424 bytes from
font files and bibliography preset paths on reopen, including read-ahead.
A fresh home also discards the previous Fontconfig cache. These reads do
not establish that Base started or that all of them can be avoided.

Keep SST251_REUSE_PROFILE unset for matched fresh-profile comparisons.
For a separate six-launch replay with the updated office-run.sh, set
SST251_REUSE_PROFILE=1 on the host driver and use a single guest terminal
for Calc, Writer and Draw in that order. The Calc open creates a private
suite home. The five following launches keep that home, the profile and
its overrides. Each process still receives its own temporary directory,
sampler, logs and PRNG socket. Each exit must report the same suite home
over serial. The driver records the first path in profile251.home.

A host ksh exercise of the profile setup verified creation, five reuses,
preservation of an edited setting, rejection of a missing state and
duplicate initialization, and isolation of fresh profiles. Guest cache
reuse and the effect on subsequent launches still need measuring. Record
the mode with the results and keep the first launch separate.

### Fixed SS2 registry and shared profile comparison

Use the assembled branches251 control with the keys-demand objects in the
Solaris cross-build container. Run `bash component-trees251.sh` from the
media251 recipes. Keep the printed build directory containing both stripped
libraries. With that directory and the control installation on the same host,
run from media251

```sh
python3 check-component-trees251.py "$office/share/registry"
python3 component-package251.py "$office" "$build" "$newOffice"
```

Use a fresh destination. Replace the entire share/registry directory and
program/libconfigmgrlo.so together on a private overlay. Merging directories
would leave obsolete optional defaults behind. Keep the same office-run.sh
and shared profile policy on both sides. The launcher records font cache
metadata after process exit. Compare the first launch separately from the
five subsequent launches and account for the extra logging at exit.

The cross-build reproduced the control and checked the exported interface.
Host reconstruction covered 14 schema trees, including ordered defaults,
and rejected missing data, a localized override and a cross-component
reference. The fixed registry retained 428 unique format defaults after
removing 79 duplicates (41,796 bytes). The generated package matched the
staged files byte for byte. Disk size changes alone establish no RAM saving.
This replay candidate still needs the full 16 MiB QEMU suite, first and
repeat use of deferred providers, missing-provider behavior and independent
hardware qualification.

### Shared library lookup layout

Run `python3 lookup-layout251.py --shared "$office/program" "$newDir"`
on private, assembled SPARC libraries. The output contains only replacements
that improve modeled lookup misses in at least one case without increasing
them in any of the nine application and cache combinations. Overlay these
files on the private program directory, preserving all other files. The
model counts symbol and string pages, omitting swap, filesystem read-ahead,
actual loader search scope and execution of application code.

On the deferred-registry input, only libstdc++.so.6 qualified. Across the
three application streams the 32-page model counted 96,062 misses before
and 35,167 after. Both larger capacities counted 357 either way. The other
five libraries were unchanged in the model. The generator verifies the
reverse index permutation, names, attributes, version indices when present,
hash chains and relocation targets. The staged QEMU overlay compared equal
to the expected raw disk. Verify runtime behavior in the next combined
suite before attributing any disk or memory improvement to this change.

### Combined font and shared runtime placement

Rebuild the two private archives with `python3 hb-size251.py --function-sections`
and `python3 hb-size251.py --function-sections --subset`. Keep the sibling
objects for the archive membership check. Set SST251_HB_SECTIONS=1 alongside
both archive paths and the full matched profile in the combined shared build.
With a prepared build, pass both paths separately using --archive on
block-order251.py. Reuse the selected object list and check that removing
the archive directives reproduces the prior placement fragment.

The SPARC build verified all 79 archive members and produced 427 placement
requests. The 239 distinct requested names with unique definitions in both
linked cores occupied 84 file pages before and 44 after, counting complete
function bodies. This is a static footprint, including potentially shared
pages. The new link preserved 23403 definitions, 1523 imports and 407393
relocations. After applying lookup-layout251.py again, the three application
libraries compared equal to the input. The combined core and private C++
runtime overlay matched the expected raw disk. Guest paging, text rendering,
PDF font subsetting and physical hardware checks remain pending.

### String ownership and occupancy in the combined SS2 build

The first short-string pool walked linked chunks on release. Even a libc
allocation could touch unrelated heap pages. The revised pool looks up
the predecessor address in a sorted array and checks its range before
accessing the chunk. The inline index holds 256 pointers. Larger indexes
grow geometrically and return to inline storage below half its capacity.
Allocation favors chunks at least three quarters occupied within each size
class. This adds pointer movement on creation and destruction of chunks
and may increase CPU time.

Repeat the sanitizer command and pipewake cross-build under the string
storage notes above. The host exercised directory growth beyond 512 chunks,
interleaved release, mixed libc allocations, size classes 1 through 128
and cross-thread reuse. ASan and UBSan passed. The SPARC control matched
the original 686908-byte pipewake library. The stripped 456092-byte
candidate retained the checked interface. The private UFS overlay with the
combined font layout, C++ runtime and revised pipewake SAL compared equal
to the expected disk. Attribute guest results to the combined changes.

### Full fresh-profile QEMU comparison before the ownership change

The Solaris 2.5.1 SS2 guest used 16 MiB and a 4194304-byte/s disk limit.
The candidate combined application placement, lookup ordering and the
original linked-chunk string allocator. This run predates the revised
ownership index, shared profile, deferred schemas and new font layout.
Each application ran separately through edit, navigation, save and reopen.
Disk reads cover the whole guest. CPU, RSS and major faults are sampled
office process counters. The two launches contribute one maximum RSS.

| App | Reads MiB before / after | Peak KiB before / after | CPU s before / after | Major faults before / after |
|---|---:|---:|---:|---:|
| Calc | 1272.65 / 1222.92 | 9680 / 9996 | 96.674 / 95.159 | 169786 / 164856 |
| Writer | 1220.19 / 1185.12 | 9780 / 9908 | 87.341 / 87.058 | 166146 / 160610 |
| Draw | 1259.18 / 1240.27 | 9776 / 9872 | 86.966 / 86.061 | 173150 / 170375 |

Total reads fell from 3752.03 to 3648.31 MiB. Module reads fell from
290.07 to 220.73 MiB and core reads from 1157.23 to 1125.49 MiB.
Swap reads increased from 879.68 to 901.48 MiB. Host load varied.
Do not claim a CPU speedup or a reduction in peak RAM. Saved contents
passed for all three apps. All eight Calc and seven Draw frames matched.
Writer matched seven of ten frames. Each other frame differed by exactly
32 pixels in a 2 by 16 rectangle consistent with a blinking text caret.

### Reused profile and file attribution

From ss2-16 run `python3 profile-reads251.py "$map" "$vm"` for the fresh
control and append `--shared` for the reuse build. Use the matching UFS
map for each run. The report checks guest counters, SAL selection and
the profile home. Compare regular cache files by name, inode, size and
displayed modification time. Exclude symlinks. This metadata cannot prove
cache hits. Count actual installed-file reads separately, including any
filesystem read-ahead. Report phases end at the open or reopen checkpoint.

The 16 MiB SS2 QEMU reuse run created six caches totaling 67112 bytes.
All five subsequent launches retained their metadata. Each read five of
13 bundled TrueType files and no OpenWindows font files. Over those five
launches the three font categories totaled 9.04 MiB versus 26.95 MiB,
and preset reads fell from 0.845 MiB to zero. Across the whole workload
guest reads rose from 3648.31 to 3654.13 MiB, swap reads from 901.48 to
911.50 MiB. Editing and navigation accounted for 448.13 MiB versus
450.55 MiB. The cache accounts for little of the overall traffic.

| Application | Peak RSS KiB | Sampled CPU seconds | Major faults |
|---|---:|---:|---:|
| Calc | 9744 | 79.349 | 165953 |
| Writer | 9788 | 91.350 | 161708 |
| Draw | 9764 | 85.112 | 171839 |

The saved values, formula and text passed. All eight Calc frames matched.
Four Writer captures differed in one 2 by 16 rectangle each, and Draw
selection differed in one 2 by 17 rectangle, consistent with caret timing.
Draw reopen differed in 60 pixels in a 12 by 7 status bar rectangle.
Its numeric readout changed. All 24 saved frame attribute sets matched.
The cause of the readout change is unconfirmed.

### Expanded execution profile placement

In media251 set SST251_REFERENCE_ELF to the traced unstripped core with
layout.map beside it, SST251_MATCHED_BLOCKS to the matching execution
trace TSV, and SST251_CURRENT_BUILD to the prior combined build containing
changes.tsv and limited/layout.map. Keep the prior function-section
SST251_HB and SST251_HB_SUBSET paths and SST251_PDF_PROFILE=1.

    bash suite-coverage251.sh
    bash suite-coverage251.sh --link "$coverage"
    python3 placement251.py "$SST251_REFERENCE_ELF" "$coverage/limited/libsofficeapp.so" \
        "$SST251_MATCHED_BLOCKS" "$coverage/executed.ld" "$tags" \
        --previous "$SST251_CURRENT_BUILD/limited/libsofficeapp.so"

Use the first printed directory as coverage. The cross-build selected 812
additional upstream units. Of those, 44 retained the original optimization
level with function sections. The 1165-object change list produced a
60361648-byte stripped core with 23403 definitions, 1523 imports and
407526 relocations. Across 19386 matched names common to both links,
whole function bodies intersected 1759 pages versus 2896. These are static
page counts. The combined UFS overlay also includes application lookup
ordering, the selected private C++ runtime, revised string allocator and
deferred configuration. Its raw comparison passed. Runtime results and
physical hardware checks remain pending.

### Deferred trees and combined 16 MiB SS2 results

Run the profile-reads251.py command above with --shared --trees and the
matching installation map. The report lists parser requests separately
from UFS reads. A read may include adjacent bytes, and a parse request
does not certify successful feature use. The fixed registry contains
14 separate trees. Neither QEMU run requested or read BasicIDE, DataAccess,
ExtensionManager, FormWizard, Math, PresentationMinimizer, PresenterScreen,
TableWizard or UI.Effects. Writer requested WriterWeb. Draw requested
both Writer and Impress. This does not establish that every corresponding
library or shared helper was absent.

In the first run Calc read 72704 bytes from Writer during editing.
ScInputHandler::EnterHandler2 used the global AutoCorrect object for four
quote values. Its constructor also loaded Writer/AutoFunction. The Calc
overlay in formula-demand251.py reads the four common settings directly,
using zero for unset values as in SvxBaseAutoCorrCfg::Load. It retains
the original locale and replacement code. The options dialog commits
these preferences. The paired cross-link reproduced the control exactly
and removed only the SvxAutoCorrCfg::Get import. Neither Calc launch in
the combined run requested or read the Writer tree. The numeric formula
and result passed. Quoted formulas, localized delimiters and changed
preferences still require runtime coverage.

The combined build includes expanded function placement, short-string
ownership changes, C++ symbol ordering and the Calc quote change. All
three rows below used a shared profile, sequential applications, 16 MiB
of guest RAM and a 4 MiB/s UFS limit. Read counts are whole-guest MiB.

| Build | Total reads | Swap reads | Shared core | Edit and navigation |
|---|---:|---:|---:|---:|
| Shared profile | 3654.13 | 911.50 | 1133.54 | 448.13 |
| Deferred trees | 3560.20 | 866.19 | 1116.77 | 447.51 |
| Combined | 3460.52 | 833.32 | 1070.38 | 428.81 |

| Combined workload | Read MiB | Scroll sequence MiB | Peak process RSS KiB | Sampled CPU seconds | Major faults |
|---|---:|---:|---:|---:|---:|
| Calc | 1156.93 | 46.51 | 9932 | 76.091 | 154347 |
| Writer | 1124.75 | 37.47 | 9868 | 85.593 | 152087 |
| Draw | 1178.84 | 73.27 | 9720 | 82.804 | 161113 |

The combined run preserved Calc's formula, both Writer paragraphs and
all 24 ordered Draw pages. Compared with the deferred build all eight
Calc and seven Draw frames matched. Six Writer frames each changed in
a 2 by 16 pixel rectangle consistent with caret timing. The other four
matched exactly. Scroll counts include Home, Page Down and return.
They measure guest traffic, not individual key latency. The measured
paging remains high. CPU comparisons are sensitive to host load.
Physical SPARC testing remains pending.

### SS2 combined placement experiment 67

Keep pack 66 as the reference. With the same executed-block profile,
object list and PDF settings, set SST251_DATA_ORDER=1 for the
suite-coverage251.sh --link and module-order251.py --link recipes.
The selector follows relocation edges from profiled functions into
read-only objects and tables. References are a placement heuristic.
They do not establish that the guest read each object. Run
data-pages251.py with the unstripped control, candidate and immutable.ld
to compare the file pages occupied by matched objects. For the core,
3,798 named rodata objects went from 203 to 171 pages and 4,067 relro
objects from 279 to 167. The stripped core grew by 64 bytes.

Generate SST251_HELPER_PROFILE with executed251.py using the same
block trace and the original libuno_cppuhelpergcc3.so.3. Run
bash helper-order251.sh with absolute paths to that profile, SST251_LIBS
(the private libraries) and SST251_CONTROL (installed stripped helper).
The recipe checks the baseline byte for byte and compares ABI contracts.
The 544 matched helper functions occupied 80 pages, down from 140.

One paired Solaris 2.5.1 QEMU run per build used 16 MiB, 8-bit X and
a 4 MiB/s disk limit. Each run started a fresh profile, then used
Calc, Writer and Draw sequentially, including edit, scroll, save,
exit and reopen. Reads and writes are guest MiB. Peak RSS is KiB.
CPU is in seconds. Major faults are process counts.

| App | Pack | Reads | Writes | Peak RSS | CPU | Major faults |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Calc | 66 | 1156.93 | 185.69 | 9932 | 76.091 | 154347 |
| Calc | 67 | 1146.19 | 186.51 | 9932 | 76.688 | 153194 |
| Writer | 66 | 1124.75 | 182.50 | 9868 | 85.593 | 152087 |
| Writer | 67 | 1135.02 | 189.48 | 9620 | 80.853 | 153863 |
| Draw | 66 | 1178.84 | 204.38 | 9720 | 82.804 | 161113 |
| Draw | 67 | 1201.70 | 209.59 | 9612 | 81.837 | 163875 |

Calc retained 21 and the formula doubling it to 42, Writer both
paragraphs and Draw 24 pages. All eight Calc frames matched. Six
Writer frames differed within 2 by 16 pixels each and one Draw frame
within 2 by 17 pixels, consistent with caret timing.

With SST251_BY_SECTION=1, read-reuse251.py attributed 80.27 then
54.93 MiB to the helper, including 60.73 then 35.52 MiB of text.
Core reads increased from 1070.38 to 1085.89 MiB and swap reads
from 833.32 to 848.38 MiB. Total reads rose from 3460.52 to
3482.91 MiB. The combined experiment cannot isolate the contribution
of each change. Leave data ordering disabled by default. Paging
remains excessive for interactive use. Physical testing is pending.

### Shared configuration and EditEngine demand overlay

Starting with the pack 66 coverage directory, keep its original build
directories and log3 files. Use a new absolute output directory and the
same profile, reference, HarfBuzz archives and PDF settings as pack 66.

    python3 config-demand251.py "$SST251_CURRENT_BUILD" "$out"
    bash suite-coverage251.sh --link "$out"

The six original objects must match byte for byte before substitution.
The combined cross-link retained 23403 definitions, 1523 imports and 407526
relocations. Common251 and GetForEditEngine251 are local symbols.
The source overlay leaves public construction eager. Both EditEngine
callers use the common correction object. The first public Get loads
Writer settings on that same object and enables its notifications.
ReleaseTree registration skips the initial discarded tree. Listener
removal skips acquisition when no listener exists.

The earlier matched block trace (52) included SvxSwAutoCorrCfg::Load
during Draw selection and both Writer launches. This predates the Calc
quote change. For the next combined guest run compare registry requests,
UFS reads, CPU, faults and exit traffic against 66. Check Draw text and
spelling replacements, then first and repeated Writer use with modified
AutoFormat preferences in one process. Check notification and persistence
after reopening and failed tree acquisition. Cross-link results alone
establish no runtime savings.


The same overlay defers SfxPrintHelper setup from DocCreated and
LoadFinished. Model-owned helpers receive PrintDoc through the existing
model subscription. This covers a first menu job without adding a second
listener during a broadcast. Explicit printer access, printing and listener
registration still acquire the helper. Removing an absent listener does
not create it. Standalone initialization still subscribes directly.

Pack 68 combines these changes with pack 66 and the separately ordered
UNO helper from 67. Core data ordering stays disabled. The sequential
suite exercises unprinted documents only. Separately qualify first and
repeat menu and API jobs, settings, cancellation, job listener event
order and disposal before enabling this profile for release.

### Pack 68 combined qualification

The Solaris 2.5.1 SS2 QEMU run used 16 MiB, 8-bit X, a shared fresh
profile, sequential apps and a 4 MiB/s disk cap. compare-suite251.py,
suite-traffic251.py --require-pipewake and profile-reads251.py --shared
--trees completed. The guest exited and its disk check passed.

| App | Guest reads MiB | Writes MiB | Peak RSS KiB | CPU seconds | Major faults |
| --- | ---: | ---: | ---: | ---: | ---: |
| Calc | 1141.40 | 185.08 | 9972 | 74.047 | 152609 |
| Writer | 1090.30 | 179.53 | 9880 | 80.088 | 147499 |
| Draw | 1150.16 | 201.90 | 9904 | 78.248 | 157281 |

Relative to pack 66, total reads fell from 3460.52 to 3381.86 MiB,
swap reads from 833.32 to 819.84 MiB and edit plus navigation reads
from 428.81 to 409.61 MiB. All three peak RSS samples increased.
Writer alone read 24.10 MiB from Home through Page Down and return.
Even at the disk cap that requires over six seconds of transfer.
This single comparison does not establish repeatability or usability.

The numeric formula and result, both Writer paragraphs and 24 Draw
pages survived. All three reopened frames matched. Of 25 frames, 20
matched exactly. Four Writer frames differed within 2 by 16 pixels
and one Draw frame within 2 by 17 pixels, consistent with caret timing.
Both Draw launches still requested Writer and Impress. Writer still
requested WriterWeb. The trace does not identify the requesting caller.
No claim of eliminating a whole tree or independently measuring the print
helper follows from this run. Physical SPARC testing remains pending.

### Navigation placement from the current SPARC link

Run 69 used pack 68 unchanged with executed251, 16 MiB and a shared
profile. Keep this execution diagnostic separate from qualification.
The trace reported 1042674 records, zero overflows and 31 markers.
The saved content checks passed. Compared with 68, 19 frames matched
exactly and six Writer frames differed within 2 by 16 pixel rectangles.
executed251.py matched 233685 records against the installed core.
The recorded .text digest matched the unstripped limited ELF.

For a replay of the same object list, set SST251_PROFILE_LINK to the
absolute pack 68 build directory with changes.tsv and limited/ containing
libsofficeapp.so and layout.map. Keep the original archives and source
objects unchanged. Set SST251_PROFILE_TAGS to the full marker file and
SST251_MATCHED_BLOCKS to the executed251.py output. Keep the original
SST251_REFERENCE_ELF control. Leave SST251_DATA_ORDER unset.

    cp "$SST251_PROFILE_LINK/changes.tsv" "$out/"
    bash suite-coverage251.sh --link "$out"
    base="$SST251_PROFILE_LINK/limited"
    python3 mapped-order251.py "$base/libsofficeapp.so" "$SST251_MATCHED_BLOCKS" \
        "$base/layout.map" "$SST251_PROFILE_TAGS" --compare "$out/limited"

Pack 70 retained 23403 definitions, 1523 imports and 407526 relocations.
The report projects block entry offsets within identical input sections
onto the new map. The union of 4 KiB pages for the six intervals after
Home and Page Down dropped from 764 to 303, including HarfBuzz entry
pages from 67 to 26. Across all marked intervals the count fell from
3018 to 1831. These are training-trace estimates. They exclude data,
swap, read-ahead, and any block absent from the matching trace.
Qualification needs a separate run without the execution plugin.

### Pack 70 navigation qualification and module follow-up

Repeat the pack 68 suite without the execution plugin using only the
reordered core. The other six overlay inputs compared byte for byte.
The Solaris 2.5.1 SS2 QEMU session used 16 MiB, 8-bit X, a fresh shared
profile, and 4 MiB/s storage. Guest shutdown and the disk check passed.
compare-suite251.py verified the Calc formula and result, both Writer
paragraphs and all 24 ordered Draw pages. All reopened frames matched.
Of 25 frames, two Writer frames differed within 2 by 16 pixels and one
Draw frame within 2 by 17 pixels, consistent with caret timing.

| App | Read MiB | Write MiB | Peak RSS KiB | CPU seconds | Major faults | Down and back MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Calc | 957.89 | 172.50 | 9852 | 67.695 | 128114 | 25.41 |
| Writer | 910.15 | 167.67 | 10016 | 76.447 | 123125 | 14.90 |
| Draw | 939.87 | 183.41 | 9928 | 72.373 | 128812 | 15.54 |

suite-traffic251.py --require-pipewake measured 3381.86 versus 2807.92
MiB total reads, 819.84 versus 728.44 MiB swap reads, and 1054.16 versus
702.26 MiB core reads. The full navigation group including Home read
153.46 versus 103.14 MiB. Measuring from the completed Home marker to
the completed Back marker excludes Home. Those intervals alone read
80.49 versus 55.85 MiB, including 31.87 versus 25.32 MiB swap.
read-reuse251.py with SST251_BY_SECTION=1 attributed 15.85 versus
3.46 MiB to core .text in these intervals. With SST251_SCROLL_PAGES=1
the number of core text file pages read in both directions fell from
447 to 160 in Calc, 440 to 82 in Writer and 587 to 57 in Draw.
These counts include UFS read-ahead. This is one paired run on the
profiled workload. Scrolling remains slow and hardware testing is pending.

For module replay, run executed251.py on the same run 69 trace with each
installed pack 68 module and save the matching files under profiles as
libswlo.so.tsv, libsclo.so.tsv and libsdlo.so.tsv alongside tags52.

    PYTHONPATH=/out/media251 python3 module-replay251.py "$profiles" \
        "$module_build" "$formatter" "$formula" "$out"

Use the prior module-order251.py build, formatter demand directory,
and formula-demand251.py changed directory. Each baseline link must
match the original stripped library before lookup ordering. Use only
markers for that application, since other processes can reuse addresses.
The three links passed their controls and ABI checks. Projected navigation
entry pages went from 224 to 196 in Writer, 162 to 129 in Calc and 86 to
71 in Draw. No module replay savings have been measured in the guest.

### Shared Motif controls and symbolic images

Regenerate Weld adapters and the inventory, then run check-native251.py.
Build strict-dialog251 and motif-builder251 with the native UI flags.
For the ordered core link, replace strict-dialog251.o and stock251.o
with those objects in changes.tsv. The executed section list must use
the same paths as the object lists. Compare the control to stock251.so
and audit the limited link against the existing PDF demand profile.

Regenerate fill-widget251.c with fill-panel251.py before compiling.
Link the current native panel, widget and drop objects together. Check
Motif imports against libXm.so.3 and deploy the plugin and core as a
pair. Check both form v30 entry points, popup v4 and embedded canvas v2.

The SPARC cross-build produced a header-only missing-signature report.
The plugin passed the Motif import check. These checks do not exercise
live controls. In an 8-bit CDE session check mixed toggles, changing
button captions, disabled groups, menu icons, editable combos with sorted
images, and multiline buffer contents across Writer, Calc and Draw.
Check application windows and interaction before reporting UI coverage.

### Native grid and Writer menu regression

From media251 run `clang -Wall -Wextra -Werror -fsanitize=undefined test-grid251.c -o /tmp/grid251 && /tmp/grid251` in a private scratch environment. The fixture uses deterministic widget sizes. The previous grid code rejected the sparse layout. The new code passed with 82 entries, a distant attachment, a spanning cell, invalid dimensions and a size group above 48.

Rebuild the ordered core and the native plugin together, including native-panel.cxx and the regenerated fill-widget251.c. The limited core retained 23,403 exports and 1,523 imports. The plugin passed the libXm.so.3 import check.

In a 64 MiB QEMU SS2 UI guest with Solaris 2.5.1, 8-bit CDE and LC_ALL=C, start Writer with SST251_DIALOG_TRACE=1. Type Sunstorm SS2, open Edit and inspect Undo and Repeat. Earlier builds displayed corrupted quote bytes. The corrected labels used ordinary double quotes. Disabled menu lettering remained faint.

Dismiss the menu, press Ctrl+G and inspect the page number, arrow buttons and both labels. The first viewport build clipped the row. The corrected build displayed the entire field. Enter 1, accept, open again and cancel. The trace recorded svx/ui/gotopagedialog.ui twice with four fields and responses 1 and 0. Save and exit. verify-saved.py validated the 6,750 byte ODT containing Sunstorm SS2. metrics251.py reported peak sampled RSS 44,612 KiB and peak brk 9,088 KiB across this run. These are development measurements only.

Large live forms, action wrapping, Find and Replace, Calc and Draw still require verification with this build. No physical or 16 MiB qualification is implied.

### Motif Edit menu lifetime and 8-bit text

Regenerate fill-widget251.c with fill-panel251.py and build both the C
and C++ sides of the native plugin. The SPARC build passed the Solaris
2.5.1 libXm.so.3 import check. On a private SS2 UI development overlay
with a focused CDE terminal in /var/tmp and the exercise tree mounted at
/mnt, run from ss2-16, one application at a time.

    bash menu-cycle251.sh "$vm" writer
    bash menu-cycle251.sh "$vm" calc
    bash menu-cycle251.sh "$vm" draw

These inputs assume a 1152 by 900 8-bit desktop and the English test
profile. Check both Edit captures visually. Disabled rows should use the
pane's own shadow colors, with intact shortcuts in the same column as
enabled shortcuts. The original Writer menu lost most strokes on disabled
entries. The first pixmap version reserved space twice for the shortcuts.
The final version measures the natural labels before changing the
insensitive pixmaps. The screenshot check rejected an earlier Calc capture
that missed the second menu despite a matched trace.

On the 64 MiB QEMU SS2 running Solaris 2.5.1 the first and second Edit
menu regions matched in each application. Each close reached the row
cleanup path after dispatch. The counts below are per opening.

| Application | Rows | Disabled pixmap pixels | Sampled peak process RSS KiB | Sampled peak brk KiB |
| --- | ---: | ---: | ---: | ---: |
| Writer | 29 | 21616 | 44552 | 9016 |
| Calc | 24 | 17088 | 43588 | 7720 |
| Draw | 23 | 29408 | 42924 | 8856 |

These counts do not measure server allocation overhead, freed pages or
changes in RSS attributable to menus. verify-saved.py read the edited
Writer paragraph, Calc values 21 and 42 and the A1*2 formula, and Draw's
edited first paragraph and 23 additional paragraphs. This development
run did not test the 16 MiB limit or physical hardware.

On reopening writer.odt in the same guest, Alt+E then A dispatched
Select All. The status line reported two words and 12 characters selected
and the document displayed the saved text. The menu trace showed 29
rows on both creation and cleanup for this additional command.

### SS2 data access overlap in the pack 70 diagnostic

Use a single-vCPU SPARC QEMU build with the matching plugin headers.
From ss2-16, build the host-only plugin and describe the guest images
using a prior block trace with the same load bases. The second and third
directories contain the prior and current installed ELF files respectively.
The descriptor format requires whitespace-free absolute paths.

    clang -Wall -Wextra -Werror -O2 -bundle -undefined dynamic_lookup \
      -I"$QEMU_SRC/include/plugins" $(pkg-config --cflags glib-2.0) \
      touch251.c -o "$lab/touch251.dylib"
    python3 touch-images251.py "$prior_run" "$prior_pack" "$current_pack" >"$lab/images"

Start the private guest in a fresh run directory with
`-plugin "$lab/touch251.dylib,out=touch,phase=phase52,images=$lab/images"`.
Use SST251_EXECUTED=1 with the paired UFS driver and the normal Calc,
Writer and Draw sequence. After QEMU exits run both reports.

    python3 touch-report251.py "$lab/images" "$vm/tags52" "$vm/touch"
    python3 touch-report251.py "$lab/images" "$vm/tags52" "$vm/touch" --reuse

The plugin observes guest data addresses from contiguous blocks of at
least two SPARC instructions matching the core or active module text.
It stores per-page read and write phase masks, without data values or
process IDs. Matching blocks can occur in other processes. Section names
use the largest overlap with a virtual page. Low addresses do not prove
heap ownership. Reuse excludes the second process. Navigation starts
at the completed Home marker and ends at Back. Edit includes preparation
through Home. Interactive includes editing, navigation and save. Reuse
groups overlap and cannot be summed.

Run 71 used the pack 70 binaries before the later Motif work, 16 MiB,
8-bit X and 4 MiB/s storage in the Solaris 2.5.1 SS2 emulator. All 31
markers were present. The plugin reported 3800 address rows and zero
invalid transactions. Regenerating the descriptors matched exactly.
Changing a marker name failed validation.

| Application | Navigation pages | Also edited | Also edited and saved | Both edit and navigation below 64 MiB | Startup only | Exit only |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Calc | 731 | 722 | 645 | 409 | 426 | 38 |
| Writer | 646 | 642 | 601 | 327 | 389 | 55 |
| Draw | 803 | 786 | 703 | 474 | 610 | 72 |

Each page is 4 KiB. The overlap measures distinct addresses touched
during those phases. It does not establish simultaneous residency,
page faults, swap ownership, pointer identity or allocator lifetime.
The diagnostic excludes instruction fetches and accesses originating in
other libraries. Do not use the instrumented timing as a performance
comparison or extrapolate it to physical hardware.

### Application relocation order experiment

Use a private copy of the ordered Solaris 2.5.1 program directory with
libsofficeapp.so, libswlo.so, libsclo.so and libsdlo.so. From media251 run
`python3 reloc-order251.py original candidate` into a new directory, then
`python3 check-reloc-order251.py original candidate`. Overlay only the
three resulting application libraries on a copy of the same baseline.
Keep the common core unchanged. This is an offline experiment outside
the release recipe.

The host comparison resolves symbol indices to names, attributes and
versions and compares all relocation targets, types and addends, preserving
PLT order and the relative prefix. All three modules passed. Each rejected
a damaged prefix, duplicate destination, zero symbol index and changed
addend. A second generation produced byte-identical libraries.

The model counts 4 KiB page misses for the requesting module, common
provider SysV hash walk and relocation destinations, using independent
32, 128 and 256 page LRU simulations. All three selected groups of 512
provider symbol indices. At 128 pages Writer went from 6593 to 2485
modeled misses, Calc from 5217 to 1624 and Draw from 3959 to 1024.
At 32 pages destination-only misses worsened in every module. The model
omits other providers, actual runtime lookup scope, lazy PLT binding,
kernel page replacement, swap and read-ahead. It cannot establish a RAM,
disk or latency saving. Use matched SS2 workloads with the same Motif
plugin and compare-suite251.py and suite-traffic251.py before adoption.

### Profile-guided placement for lazy SPARC calls

For each of libsofficeapp.so, libswlo.so, libsclo.so and libsdlo.so
run executed251.py against the training guest's blocks52 and that
guest's exact ELF. Put each report in reports/ with the library name
and .tsv appended. From media251 use the original training files and
a current program directory already ordered by lookup-layout251.py.

    python3 plt-layout251.py training current reports candidate
    python3 check-reloc-order251.py current candidate

The first command decodes direct SPARC CALL instructions to procedure
linkage table slots in matched blocks. It transfers only observed names
and phase masks to the current build. The second command independently
compares resolved application relocations. The common layout pass also
checks all four images by inverting the symbol permutation. Keep the
startup lookup chains, symbol indices and name offsets unchanged. Reject
a different training text digest. Use the unmodified file if any modeled
phase grows. Nothing binds at install time or preloads a provider.

Using run 69 reports with pack 68 and applying to pack 79 retained all
626 observed core requests, 1283 Writer, 1470 Calc and 1224 Draw.
The summed per-phase symbol and name page counts changed as follows.

| Image | Before | After |
| --- | ---: | ---: |
| Core | 18317 | 14666 |
| Writer | 2013 | 1496 |
| Calc | 1570 | 1112 |
| Draw | 991 | 808 |

No modeled phase grew. All eager lookup LRU counts at 32, 128 and 256
pages were identical. Two generations matched byte for byte. Substituting
pack 79 core as the training image failed the digest check. The three
application comparisons and twelve negative cases passed.

Each phase counts distinct pages again. The core includes its own caller
table and separate provider walks for module calls. These counts omit
indirect calls and actual symbol resolution order. A translated block
can contain a call that never executes. The model counts a call in later
phases even if the loader has already bound it. Use guest disk traces to
evaluate actual savings. Pack 83 isolates this change from the relocation
order experiment. The runs overlap on the host, so elapsed times can be
affected by host scheduling.

### SS2 swap offsets and frame changes

Use the same disk map and checkpoint inputs as suite-traffic251.py.
For an in-progress suite select an already completed phase, leaving out
--through only after the last Draw exit.

    python3 swap-offsets251.py "$map" "$vm" --through calc-reopen-exit

The report checks cumulative bytes against the guest disk counters and
counts 512-byte sectors in the swap slice. Unique counts cover one phase.
Repeat counts are excess reads of the same sector within that phase.
Previous and earlier count distinct sectors also read in the immediately
preceding phase and any earlier phase of this launch, respectively.
These overlap. Swap slots may have been rewritten or reassigned.

The SS2 Solaris 2.5.1 Calc trials used 16 MiB, 8-bit CDE, the same Motif
plugin, shared profiles within each run and a 4 MiB/s disk cap. Each
trial launched Calc twice. The second process reopened the saved sheet.
Total traffic includes all guest processes. CPU and faults are the sums
of the last process samples, and RSS is the larger sampled peak.

| Calc trial | Read MiB | Write MiB | Peak RSS KiB | CPU seconds | Major faults |
| --- | ---: | ---: | ---: | ---: | ---: |
| 79 baseline | 964.20 | 172.58 | 9792 | 77.949 | 127866 |
| 80 relocation order | 939.32 | 164.75 | 9760 | 83.662 | 125255 |

Both sheets contained 21, the formula of:=[.A1]*2 and the result 42.
All eight Calc frames were pixel identical across trials. During Page
Down and return, swap reads totaled 10572 and 9752 KiB respectively.
Of the distinct swap sectors read during return, 1368 and 1344 KiB
also appeared on Page Down. The new order used more sampled CPU time.
These overlapping emulator runs do not establish a repeatable speedup.

For the separate frame diagnostic use the touch251 build and launch
instructions above with the matching SS2 plugin headers (API version 6).
Append ,frames=on to the plugin argument and use the standard 31 markers.

    python3 touch-report251.py "$lab/images" "$vm/tags52" "$vm/touch" --frames

Compared counts virtual pages with an observation in a prior phase of
this process. Changed counts pages whose first observed physical frame
differs from the last observed frame in the previous phase that touched
that page. Changed_within counts pages with at least one observed change
in a single phase. Multi-phase groups count each virtual page once per
column. The instrument compares physical frame numbers in memory and
outputs only bit masks. An allocation can reuse an address, a page can
return to the same frame and code matches lack process identity. These
changes cannot prove swap ownership. Exclude diagnostic timings.

Host checks compared the original and updated reports on run 71, both
with and without --reuse. Both matched. A synthetic trace marking every
eligible comparison changed passed, and an invalid phase-zero flag failed.

### Extension-free listener and backup policy

The Solaris replay uses --disable-extensions. The original SPARC header
defines HAVE_FEATURE_EXTENSIONS as 0, but the staged sofficerc still had
SecureUserConfigExtensions=true. BackupFileHelper::tryPushExtensionInfo
can consequently reach ExtensionInfo::createUsingXExtensionManager at
normal exit. SmartTagMgr and LngSvcMgr also register listeners for
extension changes independently of the normal configuration listeners.

replay.sh applies extension-policy.py listeners before compilation. For
an existing 2.5.1 build, apply that command to private copies of the
generated language-demand lngsvcmgr.cxx and SmartTagMgr.cxx, then
recompile using the corresponding original flags and include paths.
package.sh applies the backup subcommand using the generated target
header on the staged program/sofficerc before auditing and packaging.
Never apply the backup command to an installed user profile.

Host checks used the actual generated header and staged sofficerc. The
only setting changed was SecureUserConfigExtensions. Regular profile
backup, compression and the two-copy setting were preserved. Repeated
application had no further effect. A header with extensions enabled
left the file unchanged. Missing, duplicated and unfamiliar settings
were rejected in the extension-free variant. Run python3 verify-source.py
from sunstorm/solaris to check the updated recipe hashes and syntax.

Both modified SPARC objects omitted the ExtensionManager singleton
lookup string. Cross-compiling with HAVE_FEATURE_EXTENSIONS set to 1
restored it in both. The replayed control using the existing pack 79
link inputs and order matched the previous stripped core byte for byte.
Substituting only the two changed objects passed the limited ABI audit
with 23403 exports, 1523 imports and 406834 relocations. The entire
core still contains other references to the extension manager.
All three application libraries matched pack 79 after lookup layout.
The two private disk overlays compared equal to their raw references.

Compare pack 79 with 86 (profile extension backup disabled) and 87
(also guard both listeners). Check application content, frame differences,
profile reuse, exit and reopen, libdeployment.so traffic and normal
configuration backups. The build and disk checks alone establish no
runtime savings or service absence. The separate pack 83 PLT experiment
completed Calc with eight matching frames and the expected formula.
Its 955.83 MiB reads, 170.08 MiB writes, 10076 KiB sampled peak RSS,
88.701 sampled CPU seconds and 125982 major faults give little reason
to adopt that change from Calc alone.

### Writer and visual navigation measurements

The two 16 MiB Solaris 2.5.1 SS2 trials with 8-bit CDE and a 4 MiB/s
disk cap continued from Calc to Writer. Both saved documents contained
the paragraphs Sunstorm SS2 and Second page. The return, reopen and end
frames matched exactly. The other seven differences each fit in a 2 by
16 pixel rectangle at the insertion point. Both launches are included.

| Writer trial | Read MiB | Write MiB | Peak RSS KiB | CPU seconds | Major faults |
| --- | ---: | ---: | ---: | ---: | ---: |
| 79 baseline | 918.55 | 163.60 | 9948 | 97.772 | 123666 |
| 80 relocation order | 905.01 | 158.75 | 9944 | 91.306 | 112652 |

Use an already reviewed reference run with the same screen dimensions,
window positions, page contents and suite driver. Set SST251_NAV_REFERENCE
to that run's absolute directory when invoking paired-ufs251.sh. Keep the
results, warm-writer and warm-draw subdirectories and original PNGs.
With this option the navigation probe sends the original key exactly
once. It writes one .visual file per direction in the output directory.
For example, from ss2-16 run the following after a capture.

    python3 visual-nav251.py "$vm/results/calc-down.visual"

Sample the 1152 by 900 guest framebuffer about twice per second using one
temporary PPM. Compare the rectangle from (8,130) to (1135,878) exclusive.
Require at least 1000 different pixels before navigation and two consecutive
final samples within 64 pixels of the reference. The tolerance allows a
blinking cursor and grid border differences. Report the preceding sample
start, first matching sample end, and cumulative system disk read bytes
since sending the key as observed just after that frame. None means the
probe did not establish a match within 90 seconds. Check the settled PNG
independently. The regular disk settling interval still follows this probe.

With trial 70 as reference, Calc and Writer navigation frames from 79
and 80 differed by at most 31 pixels. A simulated monitor serving captured
Calc frames rejected a transient match and identified the sustained one.
Host boundary tests covered 64 and 65 changed pixels relative to target.
These checks do not establish live latency. Monitor polling and host
scheduling affect elapsed time. Visibility alone does not establish when
the next input can be processed. Compare instrumented runs separately.

### Completed 16 MiB relocation comparison

Trials 79 and 80 both completed Draw, exited QEMU and passed disk checks.
Run compare-suite251.py and suite-traffic251.py --require-pipewake using
the same UFS map, then profile-reads251.py with --shared --trees for each
guest. These are the same runs as the Calc and Writer tables above.

| Draw trial | Read MiB | Write MiB | Peak RSS KiB | CPU seconds | Major faults |
| --- | ---: | ---: | ---: | ---: | ---: |
| 79 baseline | 965.33 | 179.87 | 9692 | 93.924 | 130270 |
| 80 relocation order | 937.29 | 176.75 | 10072 | 101.826 | 119085 |

All 24 ordered Draw pages survived in both files, including the edited
first page. Six of seven Draw frames matched exactly. The selection
frame differed in a 2 by 17 pixel rectangle at the insertion point.
All three reopened frames matched exactly. Across 25 screenshots, the
only other differences were the seven Writer rectangles described above.
Use trial 79 for Draw navigation references because an earlier build
rendered the thumbnail area differently.

| Six launches | Read MiB | Swap read MiB | Common core read MiB | CPU seconds | Major faults |
| --- | ---: | ---: | ---: | ---: | ---: |
| 79 | 2848.08 | 738.72 | 708.40 | 269.645 | 381802 |
| 80 | 2781.62 | 710.38 | 696.11 | 276.794 | 356992 |

The sums cover each app from first launch through second exit. They
exclude intervals between applications. The guest disk cap was 4 MiB/s.
Disk reads include all guest processes and read-ahead. CPU and faults
come from the sampled office processes, with host workload varying.
The single pair showed a modest read reduction, mixed CPU results
and higher peak RSS for Draw. Keep the relocation change experimental.
Both runs still requested WriterWeb in Writer and Impress and Writer
configuration in Draw. These results do not establish usability at
16 MiB or physical hardware performance.

### Draw presentation list loading and SS2 follow-up

Run the following from lo-replay/media251 after applying draw-layout.py
to the pinned source. Use a clean sd build because drawdoc.hxx changes.

    python3 check-draw-layout251.py /path/to/replayed/source

The host fixture compiles the transformed getters and loaders with
instrumented configuration and DOM providers. It passed independent
first requests, repeat requests, an override after a missing file,
empty selections, all missing files and retry after an uncaught error.
This does not exercise real UNO providers. In the SPARC diagnostic build
the two rebuilt translation units retained the original 616-byte
SdDrawDocument size and 8-byte alignment. The unmodified control relink
matched the staged libsdlo.so byte for byte after symbol ordering.
Check reads of simpress/layoutlist.xml and simpress/objectlist.xml
separately on ordinary Draw use and on a layout request before crediting
any reduction. The two files accounted for only 10 KiB in the earlier
Draw launch trace. DOM construction costs remain unmeasured.

On the 16 MiB 8-bit SS2 QEMU setup at 4 MiB/s, trial 83 (experimental
PLT ordering) read 955.83, 920.12 and 947.37 MiB across the two launches
of Calc, Writer and Draw respectively. CPU seconds were 88.701, 97.898
and 98.085. The documents passed validation. Three Writer captures
differed at the caret and the other 22 frames matched trial 79.
The mixed results do not justify selecting this ordering.

Trial 86 (extension inventory backup guard) completed the Calc pair
with 925.90 MiB read, 161.32 MiB written, 10044 KiB peak sampled RSS,
84.746 CPU seconds and 122370 major faults. All eight frames matched
trial 79 and saved values and formula passed. Trial 79 had 964.20 MiB
read, 9792 KiB peak sampled RSS and 77.949 CPU seconds. Host load varied.

The Writer menu-cycle test now retains the initial Go to Page view and
captures page-selected, page-caret, page-empty and page-typed.
The pointer can remain at the right edge of the field. Inspect text, selection and both arrow controls
in each state. Menu callback counts alone cannot validate the field.
These extra captures still require a UI development run.

### SS2 virtual page reuse during navigation

Diagnostic trial 85 used trial 70 binaries and the matching stage 61
UFS map. After QEMU exits and flushes the frame trace, run from ss2-16.

    python3 touch-report251.py "$images" "$vm/tags52" "$vm/frames84" --frames
    python3 suite-traffic251.py --require-pipewake --split-navigation "$map" "$vm"

Use navigation rows for the page counts and add the down and back rows
for guest reads. Exclude Home setup, which alone read 7.30 MiB in Calc,
9.48 MiB in Writer and 32.50 MiB in Draw. The default scroll group
includes Home. The split rows summed exactly to the original group for
every category and the default report remained byte-identical.

| App | Compared pages | Changed frame across phases | Changed within a phase | Read MiB | Swap read MiB | Core read MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Calc | 726 | 360 | 224 | 24.90 | 10.23 | 3.16 |
| Writer | 643 | 285 | 61 | 14.44 | 6.72 | 1.95 |
| Draw | 808 | 461 | 76 | 15.58 | 8.11 | 2.01 |

The probe compares the first observed data access in a phase to the last
observed access to that virtual page earlier in the same launch. Within
a phase it compares successive accesses. Counts overlap and a page can
change more than once. The probe covers data references by matched code,
excludes instruction fetches and has no PID or allocator attribution.
A changed frame does not identify a swap read. The separate disk counters
include the entire guest. Swap contributed 41% in Calc, 47% in Writer
and 52% in Draw. Do not use instrumented timing for qualification.

### Writer HTML configuration on demand

Run from lo-replay/media251 after writer-web.py has transformed a fresh
checkout of the pinned source.

    python3 check-writer-web251.py /path/to/replayed/source

The original SwModuleOptions created both HTML insert and table settings
and SwModule created the HTML toolbar configuration unconditionally.
The host test compiles the replayed accessors against counting providers.
It checked separate ordinary and HTML values, setter notifications,
repeat reads, retry on failure and toolbar cleanup after deinitialization.
Real configuration layers and actual HTML operations still need testing.

Rebuild Writer and its UI together. SwModuleOptions has changed layout.
The diagnostic cross build rebuilt 24 affected translation units from
the selected Writer and Writer UI object lists. dbinsdlg.cxx was absent
from both lists. The control libraries matched the staged binaries after
the usual symbol ordering. The candidate Writer UI imports two new
accessors from Writer. The unchanged linked dependencies and the new
imports were checked before staging.

For trial 92 only, the UI object subset was compiled with -Oz and the
section-header table was stripped from the test copy of libswuilo.so
to fit the existing private UFS allocation. The program headers and
remaining bytes from offset 52 through the last load segment matched
the unstripped-section version. Do not apply this staging workaround
to the package. Compare trial 91 and trial 92 with the stage 78 UFS
map and profile-reads251.py --shared --trees. Check the WriterWeb
requests independently from ordinary Writer. Absence of one constructor
does not rule out another request for the same tree.

### Calc output EditEngine lifetime

The pinned ScOutputData constructor instantiated the engine before
SetFmtDevice, SetRefDevice, SetShowSpellErrors or SetUseStyleColor could
discard it. DrawEdit and DrawRotated also initialized the engine before
inspecting cells. The replay now initializes once on the first use in
each pass. The existing per-cell reset, reference device, spelling,
direction, language and color handling remain in place.

Both changed translation units compiled for SPARC. The control relink
matched the installed Calc library byte for byte after the normal lookup
ordering. The candidate kept the same dynamic symbol and dependency
contract and increased the stripped file by 16 bytes. These checks
do not establish a working-set reduction.

Create a private fixture from ss2-16. The size option is only for the
existing test slot on a private stage 78 disk. It pads the stored manifest
with trailing XML whitespace. A padded ZIP comment triggered the
repair prompt in trial 97. For an existing private disk with that old
fixture, place an exact copy at "$vm/paint-source.ods" so the driver
can verify the entries and omit the comment during the guest copy.

    python3 paint-sheet251.py "$stage/blank.ods" "$tmp/strip-calc.ods" --size 6558

Use that file as /mnt/strip-calc.ods on the read-only test mount. After
the paired workload, keep the same terminal focused and run the
following before stopping the guest.

    bash paint-cycle251.sh "$vm"

This opens a separate copy with a fresh profile. It never overwrites
the saved formula workbook. Review paint-calc/open.png, down.png and
back.png for numbered rows, bold runs, second lines and tilted labels.
Compare against the original library. The automatic check requires a
changed viewport on Page Down and a matching return. Identical captures
alone cannot establish that text is present. Keep this extra run outside
the six-launch performance counters. The 64 MiB control is visual only.

### Extension-free SS2 runtime comparison

Use the matching stage 78 UFS map. The following report checks for all
five monitored files before accounting their reads. A missing map entry
is an error. The old report without --demand matched the original for
all three trials.

    python3 profile-reads251.py "$map" "$vm" --shared --trees --demand

All runs used QEMU SS2, Solaris 2.5.1, 16 MiB, 8-bit X and a 4 MiB/s
guest disk cap. Each row totals the three application pairs from open
through reopen exit. CPU is sampled office process time. Reads are
guest-wide and include read-ahead. The last column combines the two
deployment libraries and is already included in reads.

| Trial | Read MiB | Swap read MiB | Core read MiB | CPU seconds | Major faults | Deployment bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 79 control | 2848.08 | 738.72 | 708.40 | 269.645 | 381802 | 7583744 |
| 86 backup guard | 2733.62 | 703.13 | 687.86 | 272.591 | 366086 | 3597312 |
| 87 backup and listener guards | 2765.57 | 718.99 | 693.84 | 290.872 | 368249 | 0 |

The split CPU counters in trial 86 Draw showed a compensating 3 ms
decrease and increase in one sample. The total did not decrease.
Both trials passed saved document checks. In each, 20 of 25 screenshots
matched trial 79 exactly. The other five differed in two-pixel-wide
rectangles at insertion points. The maximum sampled RSS across the
three apps was 9948, 10044 and 9840 KiB respectively. Host load varied.
These runs establish the deployment read reduction under this workload.
They cannot establish a general CPU or memory saving or service absence.

Offline inspection of the closed guest disks found registry, autotext,
Basic, autotable and database backup packs in trials 85, 86 and 87.
The 32-byte ExtensionInfo.pack present in the older trial 85 profile
was absent in 86 and 87. File presence alone does not test restoration.

### Writer and Draw configuration results

For trials 91 and 92 use the same --shared --trees --demand report.
The 16 MiB QEMU SS2 runs retained the 4 MiB/s cap and 8-bit display.

| Trial | Six-launch reads MiB | Swap reads MiB | Writer peak KiB | Writer CPU seconds | Writer major faults |
| --- | ---: | ---: | ---: | ---: | ---: |
| 91 deferred Draw lists | 2717.79 | 698.54 | 9980 | 87.478 | 110001 |
| 92 plus deferred Writer web options | 2692.91 | 689.61 | 9516 | 93.732 | 112517 |

Trial 92 eliminated both WriterWeb parse requests and both 7168-byte
tree reads. The document reopened with both expected paragraphs. The
five changed Writer frames differed only in 2 by 16 caret rectangles.
In both trials, Draw read 7168 bytes of layoutlist.xml and 3072 bytes of
objectlist.xml on each launch. Draw page construction can request notes
layouts. No reduction in these reads was observed. Both deployment
libraries remained at zero recorded reads.

### Motif traversal and Calc rich text controls

On the private 64 MiB UI SS2 the original Go to Page dialog showed
a selected 1 but Right changed the highlighted button from OK to Cancel.
A one-time focus request on FocusIn failed as well. Keep traversal
enabled on layout managers even if their own can-focus property is false.
Check the regenerated plugin against the original control before swapping
it into a private overlay. Rebuild fill-widget251.o with the changed
native-widgetops251.inc. The unmodified plugin matched the staged binary
and the changed plugin fit the same UFS slot without additional stripping.

From ss2-16 run menu-cycle251.sh as above. check-page251.py checks the
English CDE test font and fixed 1152 by 900 geometry. Right must leave
the buttons alone. Motif can retain the selection at the end. Backspace
must clear the number and typing 1 must restore its glyph. The original
capture failed the button check. Trials 99 and 100 passed the field
checks and produced identical selected, empty and retyped frames.
In 99 a fixed wait captured the document before the first menu appeared.
In 100 the driver waited for a changed, stable menu area. Writer passed
the two 29-row cycles, visual comparison and ODT content check.

The 64 MiB Calc controls in 98 and 99 showed a 140-pixel color difference
between open and return. Each corresponding frame matched exactly across
runs. Keep this observation separate from the Calc engine change. To
compare against a reviewed control, link its paint-calc folder to
"$vm/paint-reference" before running paint-cycle251.sh. Alternatively run

    python3 check-paint251.py "$vm/paint-calc" --reference "$control/paint-calc"

All three positions must match the reference exactly. Without a reference
a changed return still fails. The 64 MiB UI runs used uncapped storage.
No performance claims are derived from them.

Trial 100 also passed Calc (24 rows) and Draw (23 rows) twice each,
with zero tracked row bytes after each close and saved content verified.
These checks cover Edit and the Writer Go to Page field only.

Trial 94 on the 16 MiB SS2 used the older UI plugin and deferred Calc
edit engine setup. All six launches completed. The formatted Calc viewport
matched control 99 at open, Page Down and return, including the same
140-pixel change on return. Ordinary Calc matched 8/8 frames and Draw
7/7. Five Writer frames differed in 2 by 16 pixel regions at text positions.
Calc open plus reopen rose from 925.47 to 958.93 MiB read, sampled peak
9572 to 9672 KiB and CPU 84.075 to 97.729 s against 92. Page Down took
4.07–4.59 s and return 5.09–5.60 s, overlapping control timings.
Six-launch reads rose from 2692.91 to 2783.33 MiB including swap reads
of 689.61 and 720.74 MiB respectively. Both unchanged apps also read
more. No measured saving attributed to this change.

### Trial 94 shared core reads by operation

From ss2-16 use the trial 94 read trace, the UFS 78 extent map and the
installed core from pack87 under libreoffice/program in the analysis
stage. Only the core is needed for this filter.

    SST251_UFS_PREFIX=/export/home/lo37/ SST251_BY_SECTION=1 \
        python3 read-reuse251.py "$vm" "$map" "$stage" > sections.tsv
    awk -F '\t' '$3 ~ /\/libsofficeapp\.so$/ {
        op=$2
        sub(/^[^-]+-/, "", op)
        if (op ~ /^(open|reopen)$/) group="launch"
        else if (op ~ /^(down|back)$/) group="scroll"
        else if (op ~ /exit$/) group="exit"
        else if (op ~ /^(first|formula|edit|break|second|select)$/) group="edit"
        else group=op
        all[group]+=$5
        if ($4 ~ /^\.(hash|dynsym|dynstr)$/) {
            lookup[group]+=$5
            repeated[group]+=$7
        }
        if ($4==".text") code[group]+=$5
    } END {for (g in all) print g,all[g]/1048576,lookup[g]/1048576,
        repeated[g]/1048576,code[g]/1048576}' sections.tsv

MiB across Writer, Calc and Draw on the 16 MiB QEMU SS2. Repetition
resets at each checkpoint. Launch stops at the open or reopen marker.
The suite traffic report additionally counts Writer's end interval in
reopen. Home setup is separate from the two navigation operations.

| Operation | Core | Lookup tables | Repeated lookup bytes in MiB | Code |
| --- | ---: | ---: | ---: | ---: |
| Six launches | 530.99 | 175.32 | 164.04 | 223.13 |
| Writer end | 2.63 | 0.55 | 0.04 | 1.18 |
| Edit | 37.70 | 9.37 | 3.87 | 17.94 |
| Home | 9.04 | 0.76 | 0.16 | 5.13 |
| Page Down and return | 6.45 | 0.24 | 0.01 | 3.27 |
| Save | 45.04 | 8.61 | 4.36 | 23.56 |
| Exit | 69.47 | 18.30 | 9.91 | 35.22 |

Lookup tables cover .hash, .dynsym and .dynstr. The last alone accounted
for 114.55 MiB during launch with 8.05 MiB distinct summed over launches.
The two navigation operations also read 25.50 MiB from swap across the
three applications (suite-traffic251.py --split-navigation). This limits
the direct scrolling benefit of further symbol layout work. These totals
include read-ahead. They cannot establish which pages were executed,
the ownership of swap slots or how many reads a change will prevent.

### Shared core collision grouping, trials 101 and 102

Offline experiment only. From media251 with the four libraries installed
in control 92 (core 87, Writer 92, Calc 79, Draw 91), run

    python3 lookup-layout251.py --cluster-collisions "$program" "$newdir"

Group chains probed by at least two distinct non-PLT requested names
before the others. Retain first-visit order within each group and keep
all chain members in order. The output contains the core alone. The
inverse permutation check passed. Comparing check-reloc-order251.py
records in original order matched 405565 dynamic and 1269 PLT entries.
Section headers and all sections outside the lookup, version and
relocation tables matched. The 128-page symbol and name model fell
from 4035 to 2414 misses for Writer, 3778 to 2345 for Calc and 3252 to
2034 for Draw. The 32 and 256 page models also fell for each app.

SS2 QEMU, 16 MiB, 8-bit CDE, 4194304 bytes/s cap. Trial 101 used fresh
profiles and is excluded from the comparison. Trial 102 used
SST251_REUSE_PROFILE=1 like 92. profile-reads251.py --shared verified
initialization and five reuses. Both trials saved and reopened all three
documents. Against 92, trial 102 matched 8/8 Calc, 4/10 Writer and 6/7
Draw frames exactly. Writer differences were confined to 2 by 16 pixel
rectangles and Draw select to 2 by 17. Visual Page Down windows were
4.05–4.56 s Calc, 2.03–2.55 s Writer and 2.54–3.04 s Draw.

| Six launches with intervening work | Control 92 | Candidate 102 |
| --- | ---: | ---: |
| Core lookup reads at launch only, MiB | 167.89 | 168.32 |
| Repeated within each launch, MiB | 156.60 | 157.03 |
| All disk reads, MiB | 2692.91 | 2704.05 |
| Swap reads, MiB | 689.61 | 697.06 |
| Largest sampled RSS, KiB | 9732 | 9952 |
| Summed sampled CPU, s | 265.374 | 198.085 |
| Summed major faults | 337750 | 362630 |

Use the preceding section filter with each matching core. The lower
sampled CPU in this single comparison is inconclusive. The model's
predicted reduction in lookup traffic did not materialize. Keep this
option outside the normal packaging path.

### Small RTL string high-water measurements on SS2

From media251 build the prepared pipewake trial twice, setting
SST251_STRING_STATS=1 and SST251_COMPACT_STRINGS=0 then 1 in the
environment of string-pages251.sh. Set SST251_CONTROL as above.
The second build rounds requests through 64 bytes to four bytes.
Both use eight-byte increments above 64 through 128. The cross build
checks alignment of rtl_String and rtl_uString. The uninstrumented
default rebuilt byte-identically to the original installed SAL.
Both diagnostic libraries also reproduced the tested SHA-256 digests.
Run the string-pages-test251.cxx sanitizer command with
-DSST251_STRING_STATS and repeat with -DSST251_COMPACT_STRINGS added.
Each passed 1339163 pooled allocations including cross-thread release.

For these private diagnostic disks replace pending251 with strings251
in the exercise251.sh serial filter. Keep the UI and tree probes.
Use SST251_REUSE_PROFILE=1 and the same 16 MiB guest, CDE and 4 MiB/s
disk cap. Validate from ss2-16 with

    python3 string-usage251.py "$control_vm" "$compact_vm"

Trials 103 and 104 had no finalizer report in any guest log. Trials
105 and 106 also sampled at peak chunk counts 1, 9, 17 and so on and
every 32768 allocations. The checker verifies sample continuity up to
the last observed counters. Peaks are lower bounds. Peak occupied slots
include padding. Rounded is the peak for those same live strings rounded
to eight bytes in the compact run. It excludes chunk headers and unused
slots. The two peaks may occur at different times. Each chunk requests
4080 bytes from libc. No string contents are collected.

| Process | Control slot bytes | Compact slot bytes | Rounded bytes | Control chunks | Compact chunks |
| --- | ---: | ---: | ---: | ---: | ---: |
| Calc open | 1481232 | 1436708 | 1480024 | 377 | 369 |
| Calc reopen | 1454504 | 1436128 | 1481768 | 369 | 369 |
| Writer open | 1617632 | 1558504 | 1617632 | 409 | 398 |
| Writer reopen | 1357680 | 1311880 | 1351216 | 345 | 337 |
| Draw open | 1441584 | 1388868 | 1441584 | 367 | 356 |
| Draw reopen | 1288664 | 1248520 | 1287672 | 329 | 321 |

Both runs saved and reopened all documents. All eight Calc and seven
Draw captures matched. Six Writer frames differed within 2 by 16 pixel
rectangles. The largest sampled process RSS changed from 9948 to 10008
KiB and reads from about 2731 to 2733 MiB. Diagnostics ran concurrently.
Do not infer runtime speed, whole-heap usage, swap ownership or resident
memory savings from these counters. Compact spacing remains opt-in.

### Avoid persisting Writer settings on load

From media251 run the following against pristine pinned sources.

    python3 check-pref-load251.py "$pristine"

The test compiles the real preference setters and selected load calls
with counting modification sinks. Two reads marked both groups twice
before the fix and zero times afterwards. Explicit edits remained dirty
across a subsequent load. The normal writer-web.py replay now passes
the existing no-modification argument when loading DefaultZoom and
EncloseWithCharactersOn. It leaves existing user overrides intact.
Profiles already containing overrides can still trigger the Writer tree.
A GUI test changing these two options remains pending.

SS2 trials 110 and 111 used the same diagnostic configuration path
trace, eight-byte string counters and corrected Motif focus plugin.
Rebuild sw/source/uibase/config/usrpref.cxx in the Writer 92 build with
the same split sections and ordering, then apply lookup-layout251.py.
The unchanged relink matched the installed Writer 92 byte for byte.
The changed library was also 19090040 bytes with the same symbol contract.
The 64 MiB preliminary Draw run timed out on Edit. Two further development
guests failed X startup. The measurements below are from the completed
16 MiB Solaris 2.5.1 QEMU SS2 runs with 8-bit CDE and a 4 MiB/s disk cap.

Initialize one private profile per run with SST251_REUSE_PROFILE=1.
Open, edit, navigate, save and reopen Calc, Writer and Draw in that order.
Use profile-reads251.py --shared --trees and verify the saved profile's
registrymodifications.xcu from the closed disk. In the control, 35 item
paths under Writer/Content and one under Writer/FmtAidsAutocomplete
matched the extra path resolutions on both Draw launches. The changed
profile contained none of these overrides. Entries fell from 77 to 41
and file size from 17128 to 11882 bytes. Writer read 72704 bytes from
its tree on each launch in both runs. Draw went from 72704 bytes and
one Writer parse per launch to zero reads and zero parses on both.
Draw still read the Impress tree. All three saved document checks passed.
All eight Calc and seven Draw captures matched. Seven Writer frames
differed around text and caret positions. The second page was legible.

Total reads changed from 2728.66 to 2684.20 MiB, swap reads from
704.00 to 683.40 MiB and the highest sampled process RSS from 9872 to
9916 KiB. Draw's sampled small-string chunk peaks changed from 367 to
353 on open and 329 to 321 on reopen. Sample timing and paging vary.
Only the avoided profile entries, tree requests and associated tree
reads are directly attributed to this change.

### Draw slide sorter preferences and shared startup storage

Run `python3 media251/check-sorter-prefs251.py` from lo-replay with the
upstream Git objects available. The host comparison exercises the original
and transformed methods against counting preference providers. The SPARC
build rebuilt all three consumers of the modified sorter header.

The 16 MiB emulated SS2 comparison (111 and 112, Solaris 2.5.1, 8-bit X,
4 MiB/s, shared profile) changed only libsdlo.so. Draw reopen requests
for SlideSorterBar fell from six to zero. The closed profile went from
41 entries and 11882 bytes to 35 and 10915. Draw still read 15360 bytes
of Impress settings per launch. Eight Calc and seven Draw frames matched.
Five of ten Writer captures differed in caret-sized regions. Draw reads
went from 892.17 to 902.28 MiB, CPU from 65.316 to 65.931 seconds and
sampled peak RSS from 9908 to 9688 KiB. No speed or RSS gain is established.
Manual visibility toggling remains unverified.

The subsequent service-storage.py and config-names.py changes were
cross-compiled separately from those guest results. Rebuild servicemanager
and defaultbootstrap, plus components, valueparser, xcdparser, xcsparser
and xcuparser against the changed private headers. The control binaries
matched the staged SPARC libraries byte for byte. The configuration library
retained its dynamic symbol contract. The helper retained its dependencies
and exports and added one import, rtl_string2UString at UDK_3_0_0, verified
in the staged SAL dynamic symbol table.

SPARC GCC -fdump-lang-class reported 136 bytes per Implementation before
and 72 after, plus 64 per allocated Runtime before allocator overhead.
The two staged registries contained 32 and 839 implementations. Enumeration
can allocate Runtime for a wrapper without loading a provider. Configuration
name sharing adds 64 references per live value parser. Measure actual use
with the next integrated guest batch, including enumeration, unused and
repeat use, explicit preload, missing providers, shutdown, configuration
overrides, saved documents and resource traces. No hardware result is implied.

### Sparse configuration metadata

Run `python3 media251/check-config-storage251.py` from lo-replay. The host
comparison builds the upstream and transformed Node and PropertyNode
methods with stand-ins for strings, references, UNO values and a counting
external provider. Both paths passed copy semantics, policy layer zero,
clearing individual fields, successful, absent and throwing lookups,
retry after failure, repeated reads and both override paths. Upstream
copies finalization and pending external values but omits descriptions.

The SPARC cross-build rebuilt all 31 configmgr objects with the new
headers, including the bounded name cache. The control matched the
staged library byte for byte. The stripped library grew from 495216
to 495488 bytes with matching dynamic dependencies and symbol contract.
GCC class layouts in bytes were as follows.

| Class | Control | Candidate |
| --- | ---: | ---: |
| Node | 20 | 16 |
| PropertyNode | 44 | 32 |
| LocalizedPropertyNode | 60 | 52 |
| GroupNode | 64 | 60 |
| SetNode | 80 | 76 |

These are complete object sizes. Do not add base-class savings again.
A description, finalization policy or pending external descriptor incurs
a separate metadata allocation. The last field cleared releases it.
The staged XCD files inspected had no info blocks. Extension and user
inputs can differ. Guest RSS, CPU, paging and actual allocation counts
remain to be measured together with the service changes.

### Integrated service storage and private C++ type experiment

SS2 diagnostic batch 115 uses the previous sorter and Writer builds,
the shared configuration changes with path tracing, and the UNO service
changes. To fit the existing private UFS extents, compile servicemanager
with -Os and retain the other helper input flags and section ordering.
The two additional C++ stream imports resolved against the staged
libstdc++.so.6. The configuration library used --strip-section-headers.
Verify its loadable content after the 52-byte ELF header against the
section-bearing image through the end of the last file-backed segment.
Preserve the section-bearing file for tooling that needs it.

Batch 117 adds one experimental linker change across the shared core
and the three application libraries. Do not apply the plan to other
installations or additional plugins. Start with the complete staged tree
and all four original linker version scripts named LIBRARY.map.

    python3 private-types251.py inventory "$stage" "$plan"
    python3 check-private-types251.py "$stage" "$plan"
    python3 private-types251.py maps "$plan" "$reference_maps" "$maps"

Build each control and candidate from identical objects, linker flags
and order files, changing only the corresponding version script. Compare
each stripped control before ordering with the prior build. Run the
ordinary lookup-layout251.py on each four-library set. Compare the four
ordered controls byte for byte with the staged files. In the cross
environment with readelf, run

    python3 private-types251.py verify "$plan" "$ordered_control" "$ordered_candidate"

Only weak, default-visible object definitions in the typeinfo, type name,
vtable and VTT families qualify. A reference or definition of any member
in another package image keeps the entire family visible. Verify the exact
removed set, remaining imports and exports, object sizes, dependency order
and SONAME. Recreate the inventory whenever a package input changes.
This static check cannot prove compatibility with external consumers
that resolve symbols by name.

Discard trial 116. Its initial inventory missed the sectionless Writer
UI library. The loader-table reader found 1908 C++ entries in that image.
Keeping shared families restored 3 core and 99 Writer symbols, including
type information for TextFilter and SwDocShell. The two inventory paths
agreed for the section-bearing controls and the configuration image.
The regenerated maps and four matched controls passed verification.

| Library | Localized objects | Control bytes | Trial 117 bytes |
| --- | ---: | ---: | ---: |
| Core | 5745 | 60328360 | 59869904 |
| Writer | 1210 | 19090040 | 18999928 |
| Calc | 1048 | 17953208 | 17854840 |
| Draw | 281 | 8568352 | 8543776 |

For each completed six-launch trace, run the following from ss2-16.

    python3 suite-files251.py "$map" "$vm" > files.tsv
    python3 suite-traffic251.py "$map" "$vm" --require-pipewake
    python3 profile-reads251.py "$map" "$vm" --shared --trees --demand
    python3 compare-suite251.py "$reference" "$vm"

File totals include read-ahead and repeated reads. Unmapped extents appear
as other. Swap traffic includes all guest processes. Compare navigation
capture windows separately from the automation waits. Concurrent guest
runs can affect timing. See the paired results below.

### Direct indexed drawing and four-library section collection

For the native drawing experiment run from media251 on the host, then
in the prepared Solaris cross-build using the current native plugin inputs.

    c++ -std=c++20 -Wall -Wextra -Werror check-indexed-draw251.cxx -o "$tmp/check"
    "$tmp/check"
    SST251_INDEXED_DRAW=1 bash fill251.sh

For a matched private relink, generate the drawing unit with

    python3 indexed-draw251.py /src/vcl/unx/generic/gdi/X11CairoSalGraphicsImpl.cxx "$tmp/drawing.cxx"

Use the fill251.sh compiler flags, adding the include path to the new
inc file. Replace only fill251.o on the existing native plugin link line.
The reproduced control matched the UI 99 plugin byte for byte. The
candidate went from 1233256 to 1224976 stripped bytes, removed 11 Cairo
imports and preserved dependencies and exports. The host protocol test
checks clip counts, a single overlapping move, graphics exposures, exact
opaque pixels, differing maps, transforms, oversized clips and GC release.
It does not render.

Keep SST251_FILL=1 and SST251_XSCROLL=1 in the guest. The existing
source-copy API handles conversions when a direct 8-bit copy cannot
represent the operation. Only use XCopyArea on matching screens, visuals,
displays and colormaps. A scroll retains GraphicsExpose. Virtual-device
sources must be in bounds. The experimental path also uses exact CDE
colors for small opaque rectangles, equal outlines and single pixels.
Keep it opt-in pending visual review, particularly for text edges and
document colors.

A separate offline link trial used the four corrected type-localization
maps from 117. Repeat their link commands with -Wl,--gc-sections and no
other changes. Before lookup placement, compare the stripped binaries
in the cross environment with

    python3 suite-gc251.py "$reference" "$candidate"

The audit requires the same dynamic definitions and dependencies and
no new imports. Positive numbers are reductions. Target KiB counts the
4096-byte virtual pages containing non-PLT relocation targets. A negative
value means a larger span. These counts are not measurements of RSS.

| Image | Removed imports | File bytes | Relocations | Target KiB |
| --- | ---: | ---: | ---: | ---: |
| Core | 61 | 1519488 | 6619 | 32 |
| Writer | 2 | 54344 | 205 | 4 |
| Calc | 3 | 146280 | 138 | -4 |
| Draw | 2 | 79696 | 42 | -4 |

The four files together lost 1799808 bytes including 1440104 bytes of
text. Only 28 KiB of relocation target pages disappeared across all four.
One application at a time uses just its module and the shared core.
No guest in 115, 117 or 118 uses section collection.

### 118 indexed drawing results on the emulated SS2

At 64 MiB the menu and save checks passed in Writer, Calc and Draw.
Writer also passed the page selection check. The strict rich-cell
comparison against 99 **failed**. The viewport returned exactly to its
opening pixels after scrolling, but the three captures differed from
their controls as follows. Columns count changed pixels by resulting RGB.

| Position | #fff7e9 | #554955 | #aa2455 | Total |
| --- | ---: | ---: | ---: | ---: |
| Open | 820 | 303 | 17 | 1140 |
| Down | 896 | 323 | 15 | 1234 |
| Back | 820 | 303 | 29 | 1152 |

White, pale pink and pale yellow stippling became solid cream in
parts of the fixture. Colour alone cannot establish that every affected
pixel belongs to the desktop UI. Keep the experiment opt-in and retain
the unchanged comparison until document paint is distinguished from
desktop paint. No low-memory or physical qualification is implied.

In the opening frame changes cluster within the cell text, including
columns B and C. After 118, direct virtual-device copies require
SST251_XPIXMAP=1 independently of SST251_FILL and SST251_XSCROLL.
Set all three to reproduce 118. Leave XPIXMAP unset to isolate the
effect of preserving source pixel indices across a pixmap transfer.
Compare against the same control with all three unset and retain the
strict viewport check. The individual cause remains unverified.

### Trial 120 combined offline layout

Use the four section-collected images from 119 with the corrected 117
inventory. Run in media251 with fresh output paths.

    python3 lookup-layout251.py "$gc" "$ordered"
    python3 lookup-demand251.py "$ordered" "$combined"
    python3 check-reloc-order251.py "$gc" "$combined"
    python3 suite-gc251.py "$reference117" "$combined"

The last step needs the cross environment. All four retained their
exports and dependencies and the same reductions as 119. The placement
pass checks the permutation and each resolved relocation in sequence
including the core. The separate relocation checker tests the three
modules and rejects four invalid cases per module.

Prioritize names requested during non-PLT relocation in more applications
within each SysV bucket. Preserve the sequence for identical names.
Place visited symbols and strings first, then additional symbols visited
by PLT lookups. This changes file locality only. No lazy call is forced.
The first design omitted the second group and increased simulated misses
for the shared core with PLT lookups. Reject staging on any increase in
probe counts or modeled misses at 32, 128 or 256 pages.

Core symbol and name LRU misses at 128 pages for 119 with ordinary
placement versus the combined layout, with the same code in both.

| Module | Startup before | After | Including PLT before | After |
| --- | ---: | ---: | ---: | ---: |
| Writer | 396 | 109 | 6231 | 1571 |
| Calc | 471 | 100 | 5754 | 1954 |
| Draw | 496 | 102 | 5499 | 2321 |

The second stream appends every distinct PLT name per library in table
order. It is a sensitivity check. Real first calls can occur in another
order or never occur. Both models omit other libraries, filesystem
read-ahead and competition from code and heap pages. No measured RAM,
paging, CPU or launch improvement follows from the model.

### Paired SS2 results for 115 and 117

QEMU Solaris 2.5.1, 16 MiB total, 8-bit CDE, 4 MiB/s cap, one app at
a time. Each row includes opening, editing, navigation, saving, closing,
reopening and exiting. Read columns include the whole guest. Swap is a
subset of reads. RSS is the sampled office process peak. Entries give
115 followed by 117.

| App | Reads MiB | Swap reads MiB | RSS KiB | Process CPU seconds | Major faults |
| --- | ---: | ---: | ---: | ---: | ---: |
| Writer | 883.87 / 851.47 | 223.59 / 218.29 | 9896 / 9932 | 73.77 / 85.59 | 119155 / 114408 |
| Calc | 925.66 / 916.11 | 226.74 / 226.46 | 9772 / 10036 | 64.68 / 71.20 | 122417 / 120321 |
| Draw | 909.19 / 896.55 | 244.99 / 241.76 | 9704 / 9924 | 94.00 / 129.84 | 123146 / 120959 |

Core .hash, .dynsym and .dynstr reads across all three fell from
207.25 to 171.46 MiB including read-ahead. Total reads fell from
2718.72 to 2664.13 MiB. Swap reads fell from 695.32 to 686.50 MiB.
Every sampled RSS peak rose. Concurrent emulation and a host clock
discontinuity during Draw save/exit in 117 preclude a speed conclusion.
Before that gap, visual observation windows for Page Down and return
in 117 were each roughly 4.04–4.57 s in Calc and 2.01–2.55 s in
Writer and Draw. These are still disruptive delays.

Both runs verified the formula and values 21 and 42, the two Writer
paragraphs and the Draw fixture with 24 paragraphs. Calc matched 8/8
frames, Draw 6/7 and Writer 3/10. Draw selection differed within a
two-pixel-wide caret. Writer differences included caret-sized regions
and a red underline in second and down. Writer end matched after reopen.
Keep the pixel mismatches recorded. Trial 117 contains neither the
indexed drawing experiment nor the combined 120 layout.

### Integrated cache and configuration batch 122

From media251 run the host checks against the upstream Git objects.

    python3 check-config-values251.py
    python3 check-cache-budget251.py

The first compiles the generated scalar and list functions with stand-ins
for XML spans, UNO and reference-counted strings. Forced collisions, empty
and multibyte entries, embedded NULs, custom separators, the 1024-unit
limit, retained references, numeric lists and invalid input passed.
The existing guest already shared scalars and explicit list entries via
Any. Sharing now happens before constructing Any and also covers separated
lists. The parser retains at most 128 value and 64 name references.

The second test uses the upstream LRU and generated cost functions with
stand-in types. It checks eviction across 10000 failed layouts, a hit,
replacement with an oversized entry, subsequent eviction and clearing,
and reserved vector capacity. Each layout now accounts for two key objects
and a value even when empty. Costs omit indirect key storage, allocator
overhead and container links. The LRU retains its newest oversized entry.

The SS2 trial uses these initial schema defaults in bytes.

| Property | Original | SS2 |
| --- | ---: | ---: |
| GlyphsCacheSize | 20000000 | 262144 |
| TextRunsCacheSize | 100000 | 24576 |
| GraphicMemoryLimit | 300000000 | 1048576 |

The graphics threshold starts idle reclamation. It is not a hard limit.
Font instance cleanup starts at 24 instead of 50 and preserves live
instances. The glyph bounds LRU holds 768 entries instead of 3000.
Existing configuration overrides remain in force.

Rebuild all 31 configmgr objects. The stripped control matched 114,
and the new library kept its dynamic contract. Both stripped images
were 495512 bytes. Use the same section-header removal as 115 for the
fixed UFS extent. Reproduce the three VCL objects with the original
shared-size251.sh compile commands, -ffunction-sections and -Os.
All three controls matched the linked inputs byte for byte. Substitute
the candidates in the response file and order script, repeat 119 and
120 and confirm the three application images before ordering match 119.
The four-library audit and relocation checks passed.

The fixed test disk used the three cache limits with trailing whitespace
to preserve the original registry extent. Section 366 retains that
padding when generating the combined defaults from the base registry. Validate
XML and compare the entire overlay against the expected raw disk. Use
the 115 package with the four combined libraries, revised configuration
library and updated defaults. Keep the 117 plugin. Do not attribute
combined guest differences to an individual change.

### 122 results and subsequent shared memory batch

Trial 122 completed on QEMU Solaris 2.5.1 with 16 MiB total, 8-bit
CDE and the 4194304 bytes/s cap. Compare with 117 using the 115
report commands. These are guest reads for both launches per application.
RSS and CPU refer to the office process. Host timing differed between
runs and the earlier Draw run spanned a host clock discontinuity.

| App | Read MiB | Swap read MiB | Peak RSS KiB | CPU s | Major faults | Identical frames |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Writer | 865.91 | 224.25 | 9928 | 65.56 | 116362 | 5/10 |
| Calc | 927.82 | 229.84 | 9928 | 67.89 | 121991 | 8/8 |
| Draw | 890.41 | 243.63 | 9940 | 69.65 | 120220 | 7/7 |

The saved formula and values, both Writer paragraphs and the Draw fixture
passed. Writer differed in caret and red underline regions. Page Down
did not reach the reference tolerance and remains unscored. Return took
2.02–2.53 seconds. Calc down/return windows were 3.54–4.06 and 4.56–5.08
seconds. Draw windows were 2.02–2.54 and 2.03–2.55 seconds. Total reads
rose from 2664.13 to 2684.14 MiB and swap reads from 686.50 to 697.73.
The lookup model did not predict an improvement in actual traffic.
The combined 122 run establishes no general memory or speed benefit.

### 123 source and cross-build checks

Trial 122 does not include these changes. Run from lo-replay.

    for unit in service-names filter-storage font-demand graphics-storage draw-geometry package-demand
    do
        python3 "media251/check-${unit}251.py" || exit 1
    done
    python3 ../verify-source.py

The host fixtures compile generated code with stand-ins for providers.
Service lists preserve order, duplicates, empty entries and repeated reads.
Filter discovery matched 180 cases, avoiding 720 full copies in this
fixture. Font discovery covered 4096 acceptance patterns for each build.
Bitmap checks cover mirrored images, area limits and strip boundaries.
Draw checked all 22 upstream XML definitions and release of the source
trees. The package fixture covers unused streams, short reads, skip,
large lengths, end of stream and sticky errors. It does not test an
actual document archive. The existing archive reader and entry selection
remain responsible for validation and format handling.

Build with replay.sh. For a diagnostic relink on 122, preserve the
following dependencies and compile settings.

- Rebuild servicemanager, defaultbootstrap and shlib with the private
  service header, keeping the service manager at -Os. SPARC GCC class
  dumps showed Implementation at 64 instead of 72 bytes. There are
  694 one-service implementations and 842 without a singleton among
  871 staged registrations. Multiple names still allocate a list.
- Rebuild filtercache, filterfactory and typedetection together, and
  both ZipFile and XBufferedThreadedStream. Include the original
  service-advice hint object in each library. The large-entry stream
  requests a single 8192-byte block on demand. It no longer queues
  four 32768-byte blocks or creates a worker per stream. The block
  counts exclude the underlying decoder and caller buffers.
- Use the original -O2 and function sections for fontconfig, -Os
  and function sections for impglyphitem and BitmapScaleSuperFilter.
  Regenerate the native adapters and run check-native251.py as in
  motif-builder251.sh. The control object reproduced byte for byte.
  Part251 fell from 600 to 504 bytes before optional spin, range and
  calendar records. Address stability is required while Xt uses them.
- Rebuild drawdoc and sdpage with the same Draw header. SdDrawDocument
  stayed at 616 bytes. Retain the first-use XML configuration path.
  Only the extracted geometry survives initialization. Draw notes can
  still legitimately read both XML files.
- Repeat the four-library placement and relocation checks from 120.
  Core, modules, filter and helper dynamic contracts matched 122.
  The package library shrank from 766284 to 758836 bytes and removed
  three C++ deque instantiations. No staged ELF directly imported
  those definitions. Do not infer external plugin compatibility.

Guest verification is pending. Include large archives, partial reads,
repeated scaling, mixed text, calendar and spin input, filter overrides,
missing providers and saved geometry. Recomputing large scaled images
and adjacent substrings may increase CPU cost. No runtime savings are
attributed to these source or class-size results.

### 124 — Writer index types and Calc listener storage

Run `python3 media251/check-document-demand251.py` from lo-replay in
the upstream checkout. The host harness exercises the generated C++
storage and initializer with stand-ins for listeners and shell resources.
It checks empty scans, page boundaries, sparse and dense storage, move,
destruction, first access, repeat access and another default index set.
ClearDoc retains the upstream append behavior. First access determines
the localized names. Check a locale change before first use on target.

The standard 16384 by 1048576 Calc grid has 192 column groups and 896
row groups. The first range listener formerly allocated 172032 pointers
per participating sheet. With four-byte pointers, a directory of 1344
page pointers and one 128-entry page use 5888 bytes versus 688128 bytes,
excluding allocator overhead and the slots themselves. Dense sheets pay
the directory and allocation overhead. Empty pages are skipped during
whole-sheet scans. Once allocated, pages live until table destruction.
This is a storage calculation, not measured RSS.

The diagnostic SPARC build replaced bcaslot, docnew, doctxm and tox
objects in the 123 module lists and updated matching linker order paths.
Both stripped modules linked with unchanged dynamic symbol sets. Use
a full replay for release because both private headers changed. Guest
qualification deferred. Cover multi-sheet reference updates, last cell,
row and column insertion, listener removal, formula recalculation,
index creation, document clearing, saving and reopening.

### 125 — Stream Draw thumbnail records directly to disk

Run `python3 media251/check-preview-storage251.py` from lo-replay with
permission to create and unlink a temporary file under /var/tmp. The
host harness uses the production block store with a dummy replacement
base. It covers fragmented writes, patching a header across a block
boundary, record isolation, reuse, zero-filled holes, short reads,
capacity failure and block release. It does not exercise the SvStream
buffer or VCL DIB codec.

Build through preview-demand251.sh. The diagnostic SPARC relink replaced
SlsBitmapCache251.o in the 123 Draw response and order files. Stripped
Draw grew 1840 bytes. The five additional dynamic imports (SvStream
constructor, destructor, RTTI, ResetError and Flush) resolve in the 123
core. The disk path uses a 4096-byte stream buffer instead of staging
a complete serialized DIB on each read and starting each write with a
49152-byte memory stream. Bitmap pixels, block indices and codec scratch
still cost memory. This path does not call the PNG encoder. No suite-wide
PNG unloading or measured RSS change is established.

Guest work remains deferred. Include opaque and alpha images, pixel
comparisons after return navigation, disk errors and the existing
check-preview-roundtrip251.py run. Compare I/O operations, CPU and
paging as well as memory because streaming can increase seek frequency.

### 126 — Single-CPU saves, PNG scratch and icon retention

The Solaris replay routes compressed package entries through the
existing synchronous ZipOutputEntry, including entries previously
queued above 100000 bytes or divided into blocks above 1000000 bytes.
The stored and raw-copy routes remain separate. The serial input and
output buffers each use 8192 bytes. The ZIP encoder retains the 32 KiB
history. PNG uses an 8 KiB history, reuses one converted scanline and
releases the write structures on libpng error. Both use memory level 5.
The staged core links liblibpng.a statically. This change does not
implement unloading the library. The image tree retains up to 96 small
icons per scale and two scales per style. Eviction follows hash
iteration order. Check for repeated decodes and changed alias behavior.

Run the host allocation probe in a fresh scratch directory with z pointing
to the replay's unpacked zlib and media pointing to lo-replay/media251.

```sh
gcc -O2 -I"$z" -c "$z"/{adler32,crc32,deflate,inflate,inffast,inftrees,trees,zutil}.c
g++ -O2 -std=c++17 -I"$z" "$media/check-save-memory251.cxx" *.o -o probe
./probe
```

With host zlib 1.4 all 28 streams decoded byte-for-byte and all tracked
allocations were freed. The table gives cumulative encoder requests per
stream and compressed lengths in bytes. The wrapped stream uses the
configured PNG parameters without libpng filtering or window tuning.

| Settings | Allocated | XML-like input (1608890) | Noise (1100000) |
|---|---:|---:|---:|
| Raw 15/8 | 268112 | 77090 | 1100340 |
| Raw 15/5 | 153424 | 77479 | 1102690 |
| Wrapped 15/8 | 268112 | 77096 | 1100346 |
| Wrapped 13/5 | 55120 | 77460 | 1102696 |

For the diagnostic SPARC link, replace ZipPackageStream, ZipOutputStream,
ZipOutputEntry and Deflater in the 123 package list. Replace ImplImageTree251
and PngImageWriter in both core inputs and section ordering. Both dynamic
contracts matched 123. verify-source.py checked 64 replay and four baseline
inputs. No guest run. Pending integrated checks include new and resaved
archives, stream failures, repeated saves, large entries, protected files
where supported, PNG palette, alpha and animation exports, failed writes,
localized toolbar icons and scale changes. Measure CPU, paging and file
size on target. Host allocation totals do not measure suite RSS.

### 127 — Native PNG writer provider

Apply the base replay including save-memory.py first. Regenerate native
lists with native-ui251.sh before the native merge and bundle. Ship
libsstpngwrite.so beside libsofficeapp.so. The writer opens the provider
relative to the core with immediate symbol resolution and local scope.
Its osl::Module lives across one export, including nested APNG frames.
Failure to load the provider or its v1 entry returns false. The provider
has no process-wide registration. Retain the pinned libpng headers and
build both sides together. A changed PNG API needs a paired rebuild.

The first diagnostic link still pulled pngwrite.o through png.o's
simplified write cleanup. The native build disables that unused API
through pngusr.h and excludes writer objects from the reader archive.
check-png-link251.py runs on the unstripped native link. It passed for
the diagnostic SPARC relink of 126 with PngImageWriter251.o in both
inputs and section order and libpngread251.a in place of liblibpng.a.
The stripped core changed from 58350584 to 58279840 bytes. The provider
adds 70820 bytes, for a net 76 bytes more before packaging. Its only
dynamic dependencies are libsolcompat.so.1, libm.so.1 and libc.so.1.
These are file sizes. Read-only pages might already have stayed cold.

From a fresh Linux scratch directory in the replay container run
`bash /out/media251/check-png-demand251.sh`. The host probe compiles the
private provider using the unpacked sources and decodes its pixels using
the system PNG reader. Three successful alpha exports and one intentional
write failure passed. Expect one libpng Write Error diagnostic. RTLD_NOLOAD
found no remaining mapping after each dlclose. The probe also checks an
absent file and an unknown symbol using the host loader. It does not run
the LibreOffice adapter or the Solaris loader.

Guest qualification remains pending. Trace startup, icons, disk previews,
explicit PNG and APNG export, a failed output stream and repeat use. Verify
the provider appears only for an actual write and check its mapping after
return. Withhold the provider in an isolated test and check the caller's
error and recovery. Check first-use latency, disk traffic, CPU and paging.
The native package and a complete fresh replay have not yet been run.

### 128 — Configuration allocation and release

The COMPACT251 path in optional251.sh now packs localized values and
sets alongside the existing per-type pools for properties, localized
properties, groups and NodeMap entries. Each type keeps its own pages.
A sorted vector of page addresses replaces one tree node per page.
Four occupancy lists favor fuller pages. Empty pages return to the
C++ allocator. The directory frees its capacity on the last release.
Live objects never move. Neither memory returned to Solaris nor page
residency follows directly from these counts.

From media251 compile the host probe in a scratch directory.

```sh
clang++ -std=c++20 -O1 -Wall -Wextra -Werror -pthread \
    -fsanitize=address,undefined -fno-sanitize-recover=all \
    check-compact251.cxx -o "$tmp/probe"
"$tmp/probe"
```

To compare the old implementation, copy the probe beside compact251.hxx
from a520e7422 and compile there with -DCONTROL251. Both passed the
sanitizer run including map insert, copy, swap, erase, retained pointers
and six threads allocating and releasing 72000 objects across threads.
For the same 16-page synthetic workload, the old policy retained 11
pages and the new policy retained 8 after the sparse population drained.
This workload deliberately stresses fragmentation. It does not predict
a percentage improvement for an office process.

Rebuild all 31 configmgr objects with matching headers. The diagnostic
SPARC control matched the 495512-byte values121 link before placement.
The candidate was 498968 bytes. The initial arithmetic introduced a
.udiv import on SPARC V7. Constant thresholds removed it, restoring the
control's dynamic contract. The placed trial 122 library is 494284 bytes.
Regenerate placement and package space before guest qualification.
Check startup, configuration tree loading, language changes, overrides,
document close and reopen, CPU and paging in the combined run.

### 129 — Integrated SS2 installation tree and dependency audit

Rebuild the page painter in pages251.sh. The old focus border imported
StyleSettings::GetAccentColor even though the merged core marked it local.
The new painter uses the existing selection ink on the sorter background.
For a diagnostic relink, replace SlsPageObjectPainter251.o in the Draw
response and ordering files from 125. Keep the new preview cache object.

Use the 116 staging inventory for unchanged files only. Replace all four
suite images, configuration, package, filter and helper libraries. The
support directory supplies the 122 exercise script, active pipewake SAL,
registry main.xcd and native plugin. The raw directory contains core 127,
Writer and Calc 124 and corrected Draw 129. The libraries directory holds
configmgr 128, package 126, filter and helper 123 and the 127 PNG provider.
Run in media251 with fresh output paths.

```sh
python3 lookup-layout251.py "$raw" "$ordered"
python3 lookup-demand251.py "$ordered" "$placed"
python3 stage-integrated251.py --extension-config "$build/config_host/config_extensions.h" "$base" "$support" "$raw" "$placed" \
    "$libraries" "$install" "$motif" "$sdk/openwin/lib" "$sdk/lib"
(cd "$install/tree" && shasum -a 256 -c ../SHA256SUMS)
```

The paired stage runs the relocation checks on all four files, including
four invalid inputs per library. The dependency audit uses ELF program
headers, including the sectionless Writer UI. It considers the startup
closure plus each application or provider's transitive dependencies and
checks strong imports by name. The active SAL is the pipewake copy.
The old Draw image failed on the private accent getter. Withholding
libsstpngwrite.so failed the provider check. The corrected tree passed
for 210 office images and 16 external libraries using the 2.5.1 SDK and
the cross sysroot's libXm.so.3. This does not verify symbol versions,
runtime lookup order, dynamic component registration or guest behavior.

The two independent assemblies produced identical SHA256SUMS lists
for 3153 regular files (362252761 bytes) with no symlinks. Manifest
SHA256 b2968c87be3697652f74800ec141dc4f0970f1fd6419a28a45406fcbd980f581.
The tree is a test payload, including fixtures and SDK files. Install it
on fresh UFS space and regenerate the extent map before future trials.
The old 495216-byte configuration slot cannot hold 498968 bytes and
the old image lacks the PNG provider. Do not patch it in place.
The optional UFS launcher copy now keeps the provider next to the core.
No guest image was created or booted. Full rebuild and graphical,
paging, CPU, first-use and physical qualification are still outstanding.

### SS2 offline operation providers, batch 130

Apply operation-providers.py during source replay before configure.
Build the three application libraries and both provider libraries.
Supply libicglo.so and libtextconversiondlgslo.so in the libraries
directory for stage-integrated251.py alongside the previous five.
The base must include the curl bridge and real provider. Assembly
reapplies bridge routing after copying the newly linked core.

For this diagnostic build, eight changed SPARC translation units
compiled using flags from related units. Five libraries linked with
the previous cached objects. The scratch linker omitted stale direct
provider dependencies in the three cached client link lists. A clean
gbuild must reproduce those omissions using the changed makefiles.
The integrated audit checked 210 office images and 16 SDK dependencies,
including strong imports, exported provider entries and absence of
direct dependencies on the three deferred libraries. The preceding
package failed the new CGM export check as expected. All four relocation
comparisons and their negative cases passed. All 3153 files verified
with shasum -a 256 -c ../SHA256SUMS from the staged tree. Manifest digest
f4ab79123f868f5c212c1ab8f9389bd03cb42a78e501447038d02327f663bc23.

From lo-replay/media251 run python3 check-operation-providers251.py
and python3 curl-stage-test251.py with the staged program directory
as the latter's argument. Both passed. The former exercises generated
C++ with host stand-ins for missing libraries, missing symbols, retries,
dialog cancellation, accepted settings, CGM arguments and repeat use.
Successful loads stay resident for the client lifetime. The latter
checks initial, repeated and mixed curl staging.

The SPARC .rela.dyn counts were 27214 for libcurl, 24 for its bridge,
149 for the translation dialog and 151 for CGM. These counts describe
ELF contents only. Dynamic service loading, actual Solaris resolution,
first-use latency, UI error handling, disk traffic and memory remain
unverified. No guest or hardware trial was run.

### SS2 merged core dependencies, batch 131

merge251.py leaves empty shared objects under the original library names
for explicit component and plugin lookups. Each depends on the same core.
stage-integrated251.py now coalesces repeated paths through these objects
after verifying the raw link relocation layout. It retains one existing
forwarder at the first forwarder position per client, without renaming
files or moving any unrelated dependency ahead of another. The rewrite
is confined to the fresh test tree. Clients with unknown tags or version
requirements on a removed forwarder fail staging.

Repeat the batch 130 assembly with the same inputs in a new destination.
From lo-replay/media251 compare the two trees with

```
python3 check-merged-deps251.py "$old/tree/libreoffice/program" \
    "$new/tree/libreoffice/program"
```

The comparison passed for all shared objects including two injected
unknown-tag cases. Only dynamic segments changed, and all non-NEEDED
active tags matched. Breadth-first traversal from each library retained
the same ordered list of non-forwarders. Across 95 clients, 598 redundant
DT_NEEDED entries were removed. With the core and gen plugin as additional
roots the reachable empty forwarders went from 26 to 1 for Writer,
25 to 1 for Calc and 26 to 1 for Draw. Explicit component opens can
still map these files. These are graph counts, not measured loader
activity, page reads or resident savings.

The strong import audit, curl staging tests and all 3153 file checks
passed. Manifest SHA256
24cca3fa9e001d92566b67e0574163dc25d4b45c1df90bdd3a50cf5b740cc5ba.
Solaris runtime lookup, plugin activation and resource usage still
require guest qualification. No disk image was created.

### SS2 Writer embedded objects and Draw signature services, batch 132

The six Writer imports from msfilter came from htmlplug.cxx and
htmlreqifreader.cxx. operation-providers.py routes only those embedded
object operations through sunstorm_reqif_v1. Its table uses upstream
function types and delegates the default hex line length and OLE export
to msfilter. Retain the module for the lifetime of each successful
client. Writer UI and Draw had no strong imports from msfilter and
xmlsecurity respectively. Drop their unused makefile links. Keep both
signature libraries and the UNO registrations in the package.

Repeat batch 131 with the new Writer and Draw images and add the matching
libmsfilterlo.so and libswuilo.so to the libraries directory. The SPARC
diagnostic compiled all three changed C++ files and linked four DSOs
using cached objects and omitting the corresponding obsolete dependency
tags from the scratch linker inputs. Writer UI required the batch 92
object list matching the staged Writer ABI. The batch 93 list failed
to link due to missing SwModuleOptions methods. All four final DSOs
retained their previous exports and only msfilter added a public entry.
A clean source build remains outstanding.

Comparing the two installed trees with the core and gen plugin included,
Writer and Writer UI each lost libmsfilterlo.so from the transitive
DT_NEEDED set. Draw lost libxmlsecurity.so and libxsec_xmlsec.so.
Calc was unchanged. No additional library entered these sets.
check-program251.py verifies both signature service constructors in
services/services.rdb against the provider exports. The 210-image and
16-SDK dependency audit, curl staging, relocation checks, source checks,
check-operation-providers251.py and 3153 checksums passed. Manifest
SHA256 e70a99f36b288a9298a941b1ea0e1449754f8880762de91388cc490abe4ece45.

Host stand-ins verified dispatch, retry after missing modules or symbols,
argument passing and repeated calls. They do not exercise file formats.
At integrated qualification check blank documents, ReqIF embedded object
round trips, signed Draw document verification and signature creation,
including unavailable providers and first and repeated use. Record
actual module loads, timing and memory on each workload. No guest ran.

### SS2 Calc CSV and native dialog dependencies, batch 133

Replay csv-demand.py before unpacking the bundled Orcus tarball.
It installs the parser entry in csv_parser_base.cpp through the
UnpackedTarball patch list and updates Calc's fetch, live stream and
error dialog paths. A system Orcus lacks this entry. The replay uses
the bundled version only. The native CDE object list has no extension
gallery JSON reader, so desktop251.py omits both Orcus dependencies
only for that list. The standard UI and spreadsheet filters retain
their dependencies. For stage-integrated251.py supply libcuilo.so and
liborcus-parser-0.21.so.0 in the libraries directory alongside batch 132
inputs and replace Calc in both the raw and placed directories.

The CSV module resolves before clip document allocation or reader thread
launch. The stream reader caches its function pointer. The immutable CSV
configuration and successfully loaded module are shared until Calc unloads.
The fetch worker keeps the original exception_ptr. The synchronous path
now wraps it in sc::CsvParseError251 for the existing CSV error dialog
without requiring Orcus RTTI at startup. Other exception types propagate.
The streaming path still propagates the original Orcus exception.

Run python3 check-csv-demand251.py /tmp/check/workdir/UnpackedTarball/liborcus
from media251 on the build host with the sibling mdds source present.
The host test uses actual Orcus parsing and a counting loader stand-in.
It passed quoted commas, escaped quotes, empty fields, 64 stream rows,
missing module, missing entry and retry. Direct Orcus accepts the simple
unfinished quoted cell used here. The check compares that case against
direct parsing and uses junk after a closing quote for the delimiter
error in both call paths.

The scratch build applied the patch with zero fuzz. Three Calc objects
and the parser object compiled for SPARC. Calc, native CUI and the parser
linked using cached supporting objects with stale Orcus dependencies
omitted. Calc no longer exports three Orcus parse_error RTTI/vtable
symbols. No strong import in the previous package referenced them.
The parser added sunstorm_csv_v1 and CUI retained its exports.
Comparing installed dependency graphs against batch 132, Calc lost the
parser, native CUI lost the parser and full Orcus library, and Writer,
Draw and scfilt were unchanged. The 210-image and 16-SDK import checks,
relocation checks, curl staging and 3153 file checks passed. Manifest
SHA256 2274164332804551aa920a70a93aca837b5c0c07fd9587fd2191df36433ca65d.

Still required are clean replay, actual Solaris loading, error dialog
and live stream checks, first and repeat imports, ordinary spreadsheet
filter regression checks and resource measurements. No guest ran.

### SS2 relative relocation experiment, batch 134

Only for private SPARC test trees. Build the initializer inside the
cross workspace and set the absolute object path for both the core merge
and the three application links. From media251 use

```
sparc-sun-solaris2.7-gcc -O2 -fPIC -mcpu=v7 -ffreestanding -fno-stack-protector \
    -c relative-runs251.c -o "$scratch/runs.o"
export SST251_RELATIVE_OBJECT="$scratch/runs.o"
```

Use the batch 133 link inputs with this object between crti and
crtbeginS. In the diagnostic links the object was inserted directly
into the four cached input lists at that position. Inspect .init with
sparc-sun-solaris2.7-objdump -d -j .init. The register-window save
precedes the run initializer, then the existing CRT calls follow.
Use the same raw links and lookup placement for both assemblies.
Run stage-integrated251.py normally for the zero-count control, then
with --relative-runs in a separate destination for the candidate.
The unmodified loader handles both images' dynamic symbol lookups,
the GOT, exported data, constructors, PLT and ordinary writable data.
Only aligned local .data.rel.ro relative entries with zero original
slots qualify. Their addends move into the existing words. The run
table stores 16-bit word skips and lengths. The initializer adds the
load bias once before CRT constructors. The skipped RELA region is
zeroed to preserve layout. File length and dirty target page count
do not decrease from packing.

| Library | Relative records moved | Runs | Bytes outside scan after including run table |
| --- | ---: | ---: | ---: |
| Core | 302181 | 42688 | 3455420 |
| Writer | 48489 | 15766 | 518804 |
| Calc | 45469 | 14353 | 488216 |
| Draw | 30326 | 12156 | 315288 |

Run python3 check-relative-runs251.py with the control and candidate
libreoffice/program paths. The production C loop compiled for the host
matched the full data sections computed from the original records for
three load biases in all four libraries. Three corruptions per library
were rejected. The checks also compare the remaining RELA records, PLT,
segment headers and dynamic tags. The prior package and the candidate
had identical direct dependencies, dynamic exports and strong imports
for the four libraries. Both assemblies passed loader scope checks,
curl tests and all 3153 checksums. Manifest digests were
fc5ee0e9680962108cee7788c4da3c0a7d32ad6894834f6087ed1164c337dc99
for the control and
ebe5f9c18a86684bec1267e341c774f05fee0ae2a76f948f87fa6b8ad97c5e7f
for the candidate.

No guest ran. Keep this opt-in until Solaris verifies the once-only
CRT path, absence of early access through dependency constructors,
service activation, repeated loads, shutdown and actual read traffic.
Compare startup CPU and paging on the same workload. The scan reduction
is an ELF byte count. Filesystem readahead, demand paging and swap can
produce different disk traffic. RAM savings are unproven.

### Shared graphics memory pressure, batch 135

The packaged main.xcd sets GraphicMemoryLimit to 1048576 and
GraphicAllowedIdleTime to 10 seconds. Upstream schedules a one-second
timer only on size changes. A single burst could exceed the budget,
reach the callback before any image was eligible, then stay over budget
indefinitely. Objects of 100000 bytes or less were skipped even when
their combined footprint exceeded the budget.

Replay graphic-pressure.py after graphics-storage.py. The manager now
starts with the port's 1 MiB limit and still reads the configured values.
It retries when the first candidate should pass the existing strict
whole-second age check. Under pressure it prefers graphics above 100000
bytes, then considers those down to 16 KiB. Stop after four successful
swaps, after releasing at least 256 KiB, or below the configured limit.
A single large graphic can exceed that byte target. Small icons and
recently used graphics can keep the cache above the threshold. Explicit
drops retain their existing age check and no size floor. The pass
rechecks snapshot membership after callbacks and avoids arming a retry
solely because a disk operation failed.

Run python3 check-graphic-pressure251.py in media251. A deterministic
host clock, fake graphics and timer exercise the generated C++ policy.
Twenty 64 KiB objects put the test at 1280 KiB. At age one second the
next check was scheduled ten seconds later. At age ten none qualified.
At age eleven the recently touched object stayed and the first pass
stopped at 1024 KiB. The next pass stopped at 960 KiB. The tests also
covered a large object deleting another during reduction, failure,
explicit drop and disabled swapping. These are simulated managed bytes.

Compile the transformed vcl/source/graphic/Manager.cxx with native-ui251.sh
VCL flags plus -ffunction-sections -fdata-sections. The SPARC diagnostic
replaced Manager.o in the batch 134 core response and ordering files and
reused the three application links. Both assemblies passed dependency,
curl, relocation and 3153-file integrity checks. The production relocation
loop passed the host comparisons for all four libraries. Manifest hashes
were d9dd2850c67dd197ffb2c2582865a44e19b291cd906cfd60b15738b422090024
for the control and
612b69ef6dea444db892217ce619d733276ad7b484d1a8a67df85697d29d25c6
for the opt-in relocation layout.

No guest ran. During integrated qualification compare an image-heavy
document left idle and then scrolled back, edited, saved and reopened.
Measure swap file writes and redecodes as well as RAM, paging, timer
latency and CPU. Check configured thresholds and disabled swapping.

### Sequential XML and worksheet import, batch 136

Run xml-stream.py after graphic-pressure.py on the pinned source. The
shared fast SAX parser uses the upstream synchronous callback path for
all sizes. Previously the threaded path could start above 10000 bytes,
with 1000 events per vector and a queue high-water setting of eight
vectors. Remove both queues, the parser worker and the producer/consumer
machinery. Keep the DisableThreadedParser option accepted. The converter
now requests 8192 bytes per read. Each entity owns its pending UTF-8
text until conversion, releasing capacity over 32768 bytes before
calling the model. A complete text node still has to fit in memory.
The OOXML workbook reader creates one parser at a time in sheet order.
It retains sheet globals for the existing finalization steps. Row
progress now goes directly through the original progress objects.

Run python3 check-xml-stream251.py /src from media251 on the build host
before transforming the source. Host libxml2 drove the generated text
callbacks with 1, 511, 8192 and 16384 byte chunks, a 90000-byte field,
entity reference, multibyte characters and a following field. The actual
sheet loop with stand-in model and parser objects visited 512 sheets in
order, had one live parser at peak and released it on an injected error.
No real office document was loaded by this harness.

For the SPARC diagnostic replace sax/source/fastparser/fastparser.o in
the batch 135 merged core response and ordering files. Replace the
workbookfragment.o entry in the scfilt object list and include the
relinked libscfiltlo.so in the stage libraries directory. Both libraries
retained all dynamic exports. The core file decreased by 25936 bytes
and scfilt by 24616 bytes with the diagnostic compiler flags. Both
assemblies passed the import, relocation, curl and 3153-file checksum
checks. The host relocation comparisons passed for all four images.
Manifest digests were
8f32a0bbaa48d94f7b977e2b8e4443f91f712874074234b8d57136da9cba8dad
for the control and
3a19854b4e13162265113f125bd6868d955160f356e2f89fe0d593d88f2f8cab
with the optional run layout.

At integrated qualification check namespaces, malformed XML, handler
exceptions, long text, progress/cancellation and multisheet XLSX with
cross-sheet formulas, drawings and filters. Check save/reopen for ODF
and OOXML. Measure peak heap, stacks, paging, CPU and responsiveness.
No guest ran and no resident savings are established.

### Fast XML output and nested marks, batch 137

Run xml-output.py after xml-stream.py. Recompile both fastserializer.cxx
and fshelper.cxx because the internal serializer layout changes. Replace
both objects in the batch 136 core response and ordering files. The
diagnostic SPARC core retained all dynamic exports and dependencies and
introduced no strong imports.

The former 1048576-byte uninitialized cache was allocated at construction.
The new 8192-byte staging array is allocated at first nonempty write.
Delivery uses an exact-sized sequence of at most 8192 bytes. Nested XML
marks move lists of immutable byte sequences for append, prepend and
postpone. Sorting copies reference-counted handles in token order so
repeated order keys still work. The outer mark drains and releases
blocks incrementally. Outstanding marks still retain their payload and
list nodes. Many tiny fragments can increase bookkeeping. The reduction
in reserved cache capacity does not establish resident savings.

Before applying the source transform, run python3 check-xml-output251.py
/src in media251. The host test used the generated merge and cache
methods with stand-ins for UNO sequences and the output sink. It passed
nested ordering, sorted prepend, repeated sort keys, empty marks, retained
output, a failed flush and retry, and six payload sizes through 3145731
bytes at 64 nested levels. The stand-in counted one payload copy into
marked sequences and one into output sequences regardless of depth.
This count excludes staging memcpy, allocator and downstream costs.

The two fresh trees passed the dependency audit, curl tests, relocation
comparisons and 3153 checksums each. Manifest digests were
b39e1bfbdbceeb4455eb333f30d94270f882fb897696993f5722ade6f465f828
for the control and
1cbc87748255bc4775cab4a016211288d2a08043a705640a9278c63e4aa039c6
for the optional run layout. No guest ran. Check real DOCX and XLSX
exports, nested Writer tables, drawings and large embedded payloads,
repeat save and reopen, output failures, CPU, paging and peak memory
during the integrated trial.

### Document stream, embedded payload and sort storage, batch 138

Run payload-storage.py after xml-output.py. The integrated memory stream
previously reserved 16 KiB on construction through stream251.sh. Both
source replay and standalone relinking now allocate on demand and discard
vector capacity above 8192 bytes on truncate. Closing an input or output
still rewinds it. Writer reads embedded OOXML objects in at most 8192
bytes per request in place of an initial 1 MiB sequence. Embedded fonts
use a reusable 4096-byte input sequence, omit the unconditional 1000000
byte reserve and release source storage before registering the font.
Both readers still require a complete payload for their consumers and
vector growth can leave spare capacity. Font rights and subset checks
remain in place.

Calc uses a 256 KiB cell budget for extra ranges surrounding sorted data.
The previous 500 MiB constant was a chunk calculation, not an allocation.
The existing loops still process at least one full row or column, which
can exceed the budget. This does not bound the main sort or row overhead.

Run python3 check-payload-storage251.py /src from media251 with original
upstream sources. The host test exercised generated C++ with stand-ins
for short reads through 3145729 bytes, key processing across reads,
invalid counts, truncate boundaries and sort spans through 1048576.
It does not parse fonts or exercise the full sorting and formula paths.

For the diagnostic links replace stream251.o and embeddedfontsmanager.o
in batch 137's merged response and order files. Replace table3.o in the
Calc input list and layout, and OOXMLBinaryObjectReference.o in the
Writer filter list. Supply libsw_writerfilterlo.so in the stage libraries
directory. No exports or direct dependencies disappeared and no strong
imports were added. Calc emitted two extra weak SharedString copy
constructor symbols with the diagnostic compiler settings.
All 3153 files in both trees passed checksum verification along with
the dependency, curl and relocation comparisons. Manifest digests were
f35ae66db9b7253d53a4b2e1ab2f39d9ce5df76476678a0c69dac204bd99c391
for the control and
b194cbe83c76c141abc52acdbc794f88d13788df5339a3567864dc54f1d3f541
for the optional run layout. No guest ran. Check embedded object
round trips, embedded font registration and restrictions, memory stream
reuse, and sorting with formats, notes, formulas and drawings on each
side of the range during integrated qualification. Compare peak memory,
paging and CPU including repeated small operations.

### Shared drawing surfaces and Writer repaint

Apply cache-budget.py and drawing-buffers.py during replay. For the cached SPARC comparison,
recompile drawinglayer/source/processor2d/vclhelperbufferdevice and
svx/source/svdraw/sdrpaintwindow in the core and sw/source/core/view/viewsh
in Writer, with the module include paths before VCL resource headers.
Replace the corresponding objects in both link lists and ordering files.
Stage both layouts and run check-drawing-buffers251.py with the previous
install, new install and new control directories. Both parsed registries
differed only in the two global buffer defaults. Duplicate, invalid and
missing property cases were rejected. Both packages passed relocation,
dependency, curl and 3153 file checks. Writer lost two std::deque<vcl::Region>
implementation exports (_M_push_back_aux and _M_reallocate_map) with no
strong consumers found in the previous program libraries. Neither library
added strong imports or changed direct dependencies.

This was a cached cross-link. No guest ran. During integrated qualification
compare direct and explicitly buffered redraw with selections, drag handles,
transparency, scrolling, resize, expose and Writer layout unlock. Check
flicker, stale pixels, redraw CPU, X server storage, application memory and
paging. Exercise nested scratch allocations, disposal and reuse on both sides
of 16384 pixels, including more than two concurrent devices. The cache
limit applies only after release. Pixel counts exclude stride and mask depth.

### Embedded object retention

Apply embedded-cache.py after drawing-buffers.py. Replace svx/source/svdraw/svdetc.o
in the core input list and ordering script for the cached SPARC link.
Use the install preceding both drawing changes (batch 138) as the reference
for check-drawing-buffers251.py with both new package directories. The
comparison includes both OLE_Objects defaults and both drawing flags.
Both 3153-file sets passed checksum, dependency, curl and relocation checks.
No core export or direct dependency changes or new strong imports appeared.

No guest ran. During integrated qualification, open documents with zero,
two and several embedded objects. Check DrawingEngine reads its limit on
first insertion and schedules a two-second check only over budget.
Verify protected visible, active, modified and parent objects survive,
subsequent retries stop within budget and cold objects reactivate correctly.
Check Writer separately including its existing persistence path for modified
objects, formula and chart round trips, undo, save and reopen. Measure
component residency, paging and repeat activation latency with the two-object
defaults and larger overrides. Neither default limits the size of an object.

### Package input, copy and recovery buffers

Apply package-buffers.py after save-memory.py. Replace CRC32, ZipFile,
ZipOutputStream, XUnbufferedStream, ZipPackageBuffer and ZipPackageStream
in the existing package link and owriteablestream in xstor. Supply both
libpackage2.so and libxstor.so in the stage libraries directory. Run
check-package-skip251.py with the transformed XUnbufferedStream.cxx.
The host probe extracts the skip body and simulates short reads, EOF,
a negative count and a second-block exception. All 98 combinations
and both exception checks passed. It does not exercise an actual inflater.

The cached SPARC links preserved staged exports and direct dependencies
and added no strong imports. Both 3153-file layouts passed dependency,
relocation, curl and checksum checks. No guest ran. Exercise ZIP recovery,
CRC failures, encrypted round trips, stored and compressed entries,
manifest growth and storage copies spanning 4096, 8192 and 30000 bytes
in the integrated run. Compare CPU and I/O including repeat saves.
The storage spill threshold and recovery signature scanner are unchanged.

### X11-only core and native plugin, batch 142

Replay x11-only.py before generating native sources. Require both
HAVE_FEATURE_OPENGL and HAVE_FEATURE_SKIA to be zero. The 8-bit target
uses the inherited unsupported factory and leaves supportsOpenGL false.
The fresh VCL makefiles omit the two OpenGL objects, X11 context and
epoxy dependency. The historical build can still produce a standalone
epoxy library for other targets.

For the cached comparison use the same native plugin inputs as 141
(the focus99 control). Rebuild generic app/salinst and the native
salframe with the modified unx headers and without the epoxy include
directory. Remove x11/context from the plugin and OpenGLContext and
OpenGLHelper from the core, including their section order entries.
Omit libepoxy.so on both links. Regenerate the private export list
against the new plugin as in merge251.py. For a frozen list remove
_ZN11SalInstance19CreateOpenGLContextEv from the local section.
Supply libvclplug_genlo.so in the libraries directory. Stage rejects
epoxy dependencies and weak or strong epoxy imports before publication.

Both layouts passed relocation, dependency, curl and 3152 file checks.
The two changed images lost only the epoxy dependency. The 20 former
core exports include GL classes and three template methods. No remaining
program library imported those symbols even weakly. A literal scan for
libepoxy.so and epoxy_gl in the remaining shared libraries found none.
The plugin now imports the base factory and SalGenericInstance vtable.
The two staged binaries shrank by 11440 and 16216 bytes, plus 847972
bytes removed for dispatch. The previous dispatch image already had only
146 dynamic and PLT relocations. The total reduction across the three
images was 242 such records in the optional layout.

This was a cached SPARC link. No guest ran. Check startup, native widget
creation, resizing, window teardown, drawing and repeated document close
on indexed X during integrated qualification. Verify runtime mappings,
redraw cost and paging separately from installed byte counts.

### Optional type and service registries, batch 143

From media251 in the cross container use the current ordered helper
directory (split and order.ld). Preserve the previous service manager
compaction and the demand-mapped modern type reader. The separate
provider build leaves the host UNOIDL tools alone.

```sh
scratch=$(mktemp -d)
bash registry-providers251.sh "$scratch/images" "$helper"
python3 check-registry-providers251.py "$scratch/images/manager.cxx"
```

Supply the five resulting shared libraries in the integrated stage library
directory. Keep libreglo.so and libstorelo.so available for legacy operations.
The host probe uses fake module lookups to test missing modules and symbols,
retry, source file versus directory dispatch, independent first use and
reuse. A successful module stays loaded because entities and API tables
can outlive the requesting manager. Format detection and exception handling
remain with upstream. Invalid input may reach the legacy reader.

The staged dependency checks exclude both optional readers and registry
libraries from the ordinary core, application, X11 plugin and bootstrap
dependency trees. They verify provider exports and require the legacy
reader to retain the registry and store. Both layouts passed relocation,
curl, dependency and 3154 file checks. The type library gained 55 exports
for shared object lifetimes and related symbols and lost four C++ symbols
with no packaged importers. Bootstrap and helper lost no exports.

Compared with 142 the helper, type manager and bootstrap plus their eager
registry and store dependencies dropped from 2327056 to 1726784 file bytes
and 7880 to 6967 dynamic and PLT relocation entries. Counting the optional
readers and retained registry libraries reduces total disk savings to
16800 bytes. No guest ran. Check guest mappings and first-use latency for
normal startup, editing, saving, repeated source IDL and legacy requests,
invalid data, and missing modules. Verify actual exception propagation,
registry contents, CPU, RSS and paging before drawing runtime conclusions.

### Draw PowerPoint filters, batch 144

Use a fresh absolute output directory, the batch 132 Draw list and
ordering directory, its batch 129 private symbol map and the batch 134
SPARC runs initializer. Run in the cross container from media251.

```sh
bash draw-providers251.sh "$out" "$ordered" "$version" "$runs"
python3 check-draw-providers251.py
```

Use libsdlo.so in raw before the layout passes and libsstpptin.so and
libsstpptout.so in the integrated library directory. The provider split
is private to the linked object inventory. It uses copies of relocatable
objects to expose the required Draw methods, renames the four provider
entries and redirects the stream overload of ReadObjText. The base Draw
component still supplies the registered PowerPoint export constructor.
Successful lookups are pinned per entry because instances may escape.
Preservation of an existing VBA stream does not enable macro execution.

The cross-link separated five import and thirteen export objects. The
object inventory identified 80 shared symbols. Compared to 143 the Draw
DSO added 61 exports and lost 20 with no remaining packaged importers.
The stage checks exact provider exports, dependencies, independence,
shape reader and UNO registration. The host probe uses fake module and
document objects to exercise failed import loads and symbol resolution,
retry, result propagation, argument forwarding and reuse of all five
entry points. Both 3156-file trees passed checksums, dependency audit,
relocation comparisons and curl checks.

The optional layout's linked set for soffice.bin, shared core, native
plugin and Draw lost libooxlo.so and libmsfilterlo.so. Draw itself
shrank from 8458808 to 7771296 bytes. Combined file bytes decreased by
7738088 and dynamic plus PLT records by 27977. The two providers total
849664 bytes, increasing installation size by 162152 bytes.

No guest ran. Dynamic services could still load either library. Trace
blank Draw, editing, native save and reopen, legacy shape text, PPT
import, PPT and PPTX export and repeated use. Include missing modules
and symbols, errors, undo, slide masters, animations, embedded objects
and callbacks across the shared-object boundary. Check first-use latency,
RSS, CPU and paging separately from static linkage counts.

### Native equations and Calc startup styles, batches 145 and 146

Run math-providers251.sh with a new absolute output directory in the
cross container. Supply its three libraries in the integrated stage
library directory. The private relink moves the empty FormulaImExportBase
constructor and vtable to the sole packaged constructor caller, libsmlo.so.
This changes export ownership for third-party consumers. The base class
declaration stays unchanged. Native formula editing and MathML retain
their registered services. OOXML equation import loads libsstmathread.so
and passes Calc-independent literal escaping per call. RTF equations
resolve the typed OutString helper on demand. Successful lookups stay
loaded. Check missing providers, repeated formula activation, literal
escaping, double-struck symbols, RTF Unicode, OOXML cross-casts and native
formula round trips in the guest.

Run calc-styles.py during replay after csv-demand.py. For the cached
SPARC link rebuild sc/source/ui/docshell/docsh, docsh2 and impex and
replace all three objects in the batch 138 Calc list and ordering script.
Run check-calc-styles251.py with the transformed source root. The host
test substitutes the document, file and filter APIs. It exercised two
bundled loads without filter lookup, the 18 generated rows, selected
style properties, short reads, changed, truncated and extended XML,
open and read errors, missing module and entry, null factory result,
retry and reuse. The actual Calc style pool and Orcus parser were not
executed. Compare all item sets with the original importer in guest
qualification, especially inherited formatting, localized parents,
script-specific fonts, colored underlines and Note borders. Check custom
styles and error reporting. Missing installation files now raise an
explicit error. Custom XML still uses the upstream import path.

Both final layouts passed dependency, curl, relocation and 3157-file
checks. Staging checks the bundled XML against the exact bytes compiled
into Calc. Runtime customized files are recognized by content. Calc
and Math lost no exports. The three removed OOXML exports now appear
in Math. No other packaged client imported them.

With the core, X11 plugin and Calc already counted, the optional layout
added 8860864 file bytes and 40633 dynamic and PLT relocations for a
native equation before the split and 1738256 bytes and 13106 records
after it. The spreadsheet filter and its additional dependencies account
for 14300920 file bytes and 63188 records in 146. They overlap the
equation figures and must not be added together. The style call was
dynamic so the static Calc dependency set alone cannot establish when
the filter is mapped. Trace blank, ODS open, save and reopen, custom
styles and first and repeat foreign format use. No guest was run.

### 147. Shared UNOIDL lookup paths

Run `python3 check-registry-path251.py images/reader.cxx PROGRAM` with
the output of registry-providers251.sh and the staged program directory.
The host probe extracts the generated search and ancestry code and supplies
minimal file and string adapters. It checks each key against its directory
offset, misses on both sides, null data and invalid name offsets, cycles,
same-address maps of different lengths and module ownership beyond the
eight inline slots. The three packaged type databases yielded 5376 leaves
and 143 modules. Replaying each leaf depth once with the old set operations
and the new path took 52926 and zero host allocations respectively. This
excludes entity construction, module retention and file paging.

The isolated SPARC rebuild over 146 grew libunoidllo.so by 1656 bytes
with unchanged exported symbols and dependencies. Both 3157-file layouts
passed staging, checksums and relocation checks. No guest ran. Recheck
type database reads, CPU and heap during the combined target workload
before attributing runtime savings.

### 148. Document signature provider

In the private ordered SPARC replay use
`bash signature-provider251.sh prepare OUT ORDERED_CORE` with an empty
absolute output directory. Relink the core with OUT/inputs and OUT/order.ld
and the same private map, startup objects and link flags as 142. Run
`bash signature-provider251.sh link OUT CORE_DIRECTORY` against that link.
Stage libsstsign.so with the other providers and repeat the core lookup
layout and demand ordering. The integrated assembler patches the transfer
bridge dependency on the signature provider. Earlier standalone ISO inputs
still have the original core client.

The cached cross-build over 147 passed both 3158-file layouts, checksums,
dependency, relocation and transfer client checks. The combined program
file set reachable via DT_NEEDED from soffice.bin, core, bootstrap, X11
and the three application modules decreased by 158804 bytes. The core
shrank 16592 bytes and the set lost libsmime3.so and lo_curl.so. PLC
remains reachable indirectly. Three std::call_once template symbols left
the core with no outstanding staged consumers. The provider adds 73060
bytes on disk. NSS and NSPR remain required. These figures cannot establish
resident memory, dynamic service loads or I/O.

`python3 check-signature-provider251.py OUT/dispatch.cxx` passed with
a host module adapter for missing library, each missing symbol, retry,
return propagation and repeat use. No guest ran. In combined qualification
trace unsigned editing and saving, then first and repeat signing, timestamp
requests, detached and stream verification, invalid signatures and missing
provider handling. Check results against 147 including certificate trust
and failure reporting. Keep SPARC hardware results separate.

### 149 and 150. First-use NSS for the core and Office filters

Run `bash nss-demand251.sh OUT SIGNATURE_OUT` with a fresh absolute output
directory and the ordered inputs from 148. Relink the shared core using
OUT/inputs and OUT/order.ld with the same version map and flags as 148,
then repeat lookup layout and demand placement. Rebuild math-providers251.sh
with the updated desktop251.py to remove unused OOXML dependencies. Retain
the separate signing and XML security providers and all packaged NSS files.

The cached cross-build kept the core and OOXML exports unchanged. Both
3158-file layouts passed the checksum, relocation, transfer and dependency
checks. Applied to both layouts, check-program251.py rejected 148 for five
startup libraries and 149 for six filter libraries, then accepted 150.
Compared with 148 the combined startup set of 148 lost 1498740 file bytes.
Including libooxlo, libscfiltlo and the two PowerPoint providers in both
sets gives a total reduction of 1635144 bytes including S/MIME. These
counts overlap. File sizes do not establish residency or reads.

Run `python3 check-nss-demand251.py` on the host. The loader adapter
exercised missing libraries, all 26 individually absent functions, cleanup,
retry and three passes through the published table. It uses typed test
functions. The real headers were used in the SPARC build. Successfully
loaded libraries remain available until process exit for live contexts.

No guest ran. In combined qualification trace blank and ordinary documents,
graphics checksums, spreadsheet protection, unsigned Office formats, first
and repeated encrypted open/save/reopen, incorrect passwords, signatures
and absent libraries. A real hash request can load NSS even without an
encrypted document. Compare output and errors with 148 and collect actual
mappings, CPU, latency, RSS and paging on the SS2.

### 151. Shared language operations and Calc regex

In a private replay directory with desktop251.py and the language helper
files, run `bash language-ops251.sh CORE CALC` using the absolute ordered
input directories from 149 and 146. Use `python3 language-link251.py
CORE_MAP CALC_MAP CALC_HINT` with the final version scripts, the Calc
hint object and the existing relative initializer in the core response
file. Repeat layout and placement on linked/libsofficeapp.so and
linked/libsclo.so. Include libsstlanguage.so in the staged provider set.
Keep the final -Os override after the generated -O2. The first relink
without the earlier CSV and text conversion exclusions was rejected by
the integrated dependency check. The checked-in link preserves both.

Against 150 both binaries retained all exports and removed just the direct
libicui18n.so.78 dependency. The combined launcher, bootstrap, X11 plugin,
Calc and Draw dependency set shrank 3401268 file bytes including a 56736
byte reduction in Calc and 144 in the core. The provider adds 36512
installed bytes. Writer still reaches ICU i18n through its break iterator
service library. ICU common and data remain linked. Dynamic services and
ordinary percent labels can bring ICU i18n back immediately.

Both 3159-file layouts passed checksum, transfer, relocation and dependency
checks. Run `python3 check-language-ops251.py` beside the generated
formula251.inc. Host ICU 76.1 with UTF-16 and module adapters passed missing
provider, symbol and table checks, retry and reuse, match flags, prefix
acceptance, percent format, character set detection and formula extraction,
replacement and errors. The target link uses ICU 78. No guest ran. Check
first and repeat loads, absence and error reporting, document event URL
rules, password policy, charset detection, localized zoom percentages,
Calc regex limits and formula results, Writer script boundaries, CPU,
paging and resident memory in combined qualification.

### 152. Whole percentage labels and optional locale tables

Use the ordered 151 build with percent251.hxx and check-percent251.cxx
alongside language-ops251.sh. The check runs the build-host ICU from
workdir_for_build. All 18981 integer percentages from 1 to 999 for the
19 explicit UI tags matched ICU 78.3 after applying the existing Spanish,
Slovenian and German adjustments. Negative, fractional, zero, nonfinite,
grouped and unlisted inputs retain the full formatting path. Exercise
actual LanguageTag resolution, status zoom, UI language changes, pasted
values and extension tags in guest qualification. A percentage outside
the short path can still activate the language provider.

Run `bash locale-tables251.sh` in a fresh scratch directory with
desktop251.py and locale-tables251.py. It keeps the original SPARC
table objects and generates typed dispatch from their generated sources.
Copy tables/*.so to the integrated library input. The existing 150 UNO
implementations stay registered in the pool. The eight table libraries
are independent of the service registry. Raw data pointers may escape
calls so each successfully resolved provider stays loaded.

Run `python3 check-locale-tables251.py` in the same directory. With
host types and a module adapter, all 68 getters matched direct calls to
the generated data for pointers, counts and repeat calls. The adapter
also exercised a missing module and symbol followed by retry per group.
This does not execute Solaris dynamic loading or Unicode services.

Both 3167-file layouts passed relocation, dependency, transfer and
checksum checks in the cached SPARC build. Core and pool export sets and
dependencies remained unchanged. Relative to 151 the pool shrank from
3251064 to 1072104 bytes while the core file grew 8224 bytes including
alignment. The startup files with Writer shrank by 2170736 bytes in
total. All installed shared libraries together grew 42888 bytes. Prior
tables may already have remained unpaged. No guest ran. Trace first and
repeat sorting, indexes, pronunciation and conversion for each group,
test failure handling, and compare actual memory, CPU and disk traffic
including ordinary Writer text layout.

### 153. FreeType face lifetime and shared font mappings

Use a private directory with font-mapping251.sh, font-mapping251.py,
language-link251.py and desktop251.py. Run `bash font-mapping251.sh BASE`
with the ordered 152 input directory. Both the font file allocator and
FreeType implementation compile against the same private header. Use
the 151 link command with the existing version scripts and Calc hint,
then refresh lookup placement. The two 3167-file layouts passed checksum,
transfer, dependency and relocation checks. The cached SPARC core grew
184 file bytes with unchanged dynamic exports and direct dependencies.

Copy the staged share/fonts/truetype directory into the scratch directory
and run `python3 check-font-mapping251.py` there. It extracts the original
and changed map, face, blob and variation functions, using host FreeType,
HarfBuzz, VCL type adapters and instrumented memory callbacks. Two active
FreeType references and an HB blob had two file mappings before and one
after. The old variation lookup left one face reference and mapping after
client release. The revised path left zero. The probe compensates for
each original leak only after counting its outstanding allocations.

Summed across separate trials of all 13 packaged fonts, outstanding host
FreeType allocation requests fell from 315438 bytes in 521 blocks to
zero after release. The 3704 bytes of glyph IDs, advances and 14-pixel
raster samples for abc matched across all trials including DejaVu Sans,
a failed axis lookup and variable Roboto. The new path also passed
descriptor position preservation, table lifetime after owner destruction,
map failure and retry, missing, empty and malformed file cases.

This is a Linux host comparison. It excludes C++ ownership overhead,
HarfBuzz caches, X server storage and OS residency. Simultaneous mappings
can share physical pages. No guest ran. Check actual retained faces, heap,
mapping lifetime, font replacement, embedded fonts, variation settings,
font preview, redraws and output on the integrated SS2 workload. A live
HarfBuzz face may legitimately retain a mapping after FreeType releases it.

### 154. Shared shaping and partial redraw storage

Repeat the private 153 build using the same ordered 152 base. Include
layout-storage251.py alongside font-mapping251.sh. The script rebuilds
CommonSalLayout as well as both font mapping objects. Both 3167-file
layouts passed staging, dependency, checksum, relocation and transfer
checks. The SPARC core grew 168 file bytes with unchanged exports and
direct dependencies.

Run `python3 check-layout-storage251.py` in that workspace with the staged
truetype directory. The host comparison extracts both cluster mappers,
the boundary prepasses and remap calls. It exercises the 13 bundled fonts
plus DejaVu Sans, both mapper settings, whole and partial ranges, three
directions, combining marks, repeated glyphs, ligatures and supplementary
characters. It also compares binary script lookup with a linear search
on 2048 disjoint runs including gaps and tests unrestricted range limits.

All 13580 cases matched for glyph IDs, clusters, original positions,
advances, offsets and draw decisions. Cumulative C++ allocation calls
inside the second shaping pass dropped from 100924 to 6790 and requested
bytes from 4844352 to 1211088. These counts exclude HarfBuzz C allocation
and the rest of layout. A vector simulating output slot counts using
the original reservation and the new helper had 413000 versus 99520
aggregate final slots, including growth after the new initial reservation
of 98740. These are cumulative counts over synthetic ranges, not a peak
or an estimate of process RSS.

No guest ran. During combined qualification check mixed script paragraphs,
split styling, bidi and vertical selection, fallback fonts, partial repaint,
Calc grids and Writer scrolling. Compare cache hits, CPU, paging and peak
storage, especially expansion beyond one glyph per character.

### 155 Text retained by layout caches

Run check-cache-budget251.py and check-font-demand251.py from media251.
Both caches now charge UTF-16 payload once per entry. Multiple slices
sharing the same backing can overestimate usage. Keep the newest oversized
entry available to its caller. Release superseded temporary glyphs before
a lookup, including cache hits. Identical temporary keys preserve reuse.

The host LRU probe used 512 distinct allocations of 4096 UTF-16 units
each with empty layout results and a 24576-byte test budget. Weak
references showed 279 live strings with value-only accounting and two
with key accounting. Both released all strings on clear. This synthetic
test uses stand-in keys and values and does not measure application RSS.
Replacement, eviction, failed layouts, reserved capacity, temporary key
changes and 4096 font sets passed. The reserved-capacity test explicitly
moves its vector to avoid losing capacity through a pair copy.

Copy cache-budget.py and font-demand.py alongside layout-budget251.sh
in a fresh replay directory. Run bash layout-budget251.sh with the
absolute 154 link directory, then repeat language-link251.py and staging.
Both 3167-file layouts passed dependency, checksum, transfer and relocation
checks. Shared libraries grew 48 bytes in total with unchanged core exports
and direct dependencies. No guest ran. Compare repeated scrolling and
editing of long mixed-script paragraphs for reshaping cost and paging
during combined qualification.

### 156 Last-document rendering cache release

Run python3 check-document-release251.py in media251. The host harness
applies document-release.py to the pinned upstream files and compiles
the inserted callback, removal and cache selection code against a
controlled idle queue. Multiple documents, reopen before dispatch,
coalescing, modal state, shutdown, inactive loop, off-main-thread close
and selective release passed. A skipped idle waits for another last
close. No document or application pointer is captured.

Copy document-release.py alongside document-release251.sh in a fresh
cross-build directory. Run bash document-release251.sh with the absolute
155 link directory and repeat language-link251.py and staging. Both
3167-file layouts passed relocation, transfer, checksum and dependency
checks. The core gained ReleaseDocumentCaches and three STL symbols.
One STL hash clear symbol disappeared with no staged shared library
consumer. Direct dependencies stayed unchanged. The 13328-byte reduction
in file size includes recompilation for size and says nothing about RSS.

During combined guest qualification keep the desktop process alive,
close the final document and allow idle dispatch before reopening.
Compare with immediate reopen and with another document open. Check
scaled images, mixed scripts, active selections, modal close vetoes,
cache refill time and swap writes. No guest or hardware measurement yet.

### 157 On-demand ICU i18n services in the locale pool

In a new cross-build directory with desktop251.py and locale-services251.py
run bash locale-services251.sh with the absolute 152 table build directory.
Copy linked/*.so into the integrated library inputs. Use the 156 ordered
application files. Staging removes Writer's unused direct ICU i18n entry
after checking both weak and strong imports, the provider and the pool.
The pool continues to supply Writer's break iterator RTTI. ICU common and
data remain linked. Do not drop the provider from the installation.

The provider reuses the pool's helper objects through selected SPARC ELF
exports. All 83 original _get_implementation exports remain. 21 other
symbols moved to the provider with no remaining staged shared library
consumer. Of 88 added pool exports 87 are imported by the provider.
Do not mix the two libraries across builds. Each of 13 factory lookups
pins a successful module reference on first use because returned UNO
objects can outlive the call. There is no runtime unload for this group.

Run python3 check-locale-services251.py in media251. Generated constructors
passed a host adapter test for missing library, missing symbol, retry,
context and argument forwarding, first and repeat calls. Both 3168-file
layouts passed dependency, checksum, transfer and relocation checks.
The combined direct and transitive office library set for the launcher,
core, bootstrap, desktop plugin and three application libraries lost
libicui18n.so.78 and shrank 3439100 file bytes. Installed libraries
grew 73136 bytes. These are link results only.

No guest ran. Check dynamic activation during blank startup, edit, save
and reopen. Exercise Gregorian and non-Gregorian dates, sorting, ordinal
suffixes and diacritic-insensitive searches, including missing provider,
retry, repeat latency and shutdown. Check script and word boundaries and
record first ICU load, memory, CPU and paging before claiming savings.

### 158 Avoid unnecessary locale work for ordinary input

Run bash input-demand251.sh with the absolute 156 core link directory
in fresh scratch with month251.py, input-demand251.py and autocorrect251.py. Repeat the
language-link251.py link and stage with the 157 locale libraries.
The scanner preserves the 251 month name overlay. It defers month count
until a positive month with at most two characters needs checking,
using the same Months sequence length as Calendar_gregorian for Gregorian
defaults. Other calendars still use the service. Only digits and eight
case-invariant ASCII punctuation/space characters bypass uppercase and
native digit conversion. The original parser still interprets the input.

Run python3 check-input-demand251.py. Host counting adapters compared
8888 month/day field cases with 12 and 13 months, tested all 65536
single UTF-16 units at the conversion gate and checked 262144 synthetic
ordinal candidates after punctuation trimming. The guard skipped 69632
cases with no digits or an ASCII digit at the end. Empty suffixes cannot
pass CharClass::isLetter. This tests branch decisions, not complete ICU
or document behavior.

Both 3168-file layouts passed checksum, transfer, dependency and
relocation checks. The core shrank 17096 file bytes including compiler
size optimization. Three STL exports disappeared with no staged shared
library consumer and one appeared. Direct dependencies stayed unchanged.
No guest ran. During integrated qualification trace first provider use
for ordinary numbers, decimal and group separators, actual dates, signed
years, native digits, English and Portuguese ordinals, undo and reopen.
Measure paging, memory and first-use time separately.

### 159 Optional SysV definition lookup index

In the 122 QEMU trace the shared core accounted for 685756416 bytes
of disk reads across six launches including workload and exit. Its
.dynstr, .dynsym and .hash together accounted for 184253812 bytes.
Those figures include read-ahead. They do not measure avoidable reads.

Use identical 158 inputs to stage-integrated251.py with --relative-runs
in both layouts. Add --definition-index only to the candidate. Keep
the ordinary layout as the default until Solaris qualification. Run
python3 check-definition-index251.py CONTROL CANDIDATE with the two
package roots containing SHA256SUMS and tree. Verify each manifest from
inside its tree with shasum -a 256 -c ../SHA256SUMS.

Only .hash bucket heads and chain links change. Exclude zero-size,
zero-value default-visible global undefined object and function imports
from export searches. Keep all symbol records, versions, relocation
indices and weak symbols. The core bypassed 1340 entries, Writer 7058,
Calc 6084 and Draw 5274. All 3168 files passed staging and checksum
checks. The comparison verified exact ordered surviving chains, unchanged
bytes outside the index, idempotence and three rejected corruptions per
image. No system libraries or third-party plugins were rewritten.

| Image searched | Startup stream | Chain visits before / after | 32-page misses before / after |
| --- | --- | ---: | ---: |
| Core | Writer | 9176 / 8751 | 1567 / 1567 |
| Writer | Writer | 11916 / 3862 | 2304 / 1368 |
| Core | Calc | 8099 / 7699 | 1392 / 1387 |
| Calc | Calc | 9355 / 2646 | 1477 / 723 |
| Core | Draw | 7704 / 7280 | 1311 / 1302 |
| Draw | Draw | 11333 / 2068 | 2240 / 838 |

This model searches each image independently for the core and app
non-PLT request stream. It excludes caller-side import reads, loader
scope, filesystem read-ahead and paging. The 128 and 256 page models
were unchanged except for Draw's own image (87 to 86). The small core
effect leaves most of its lookup cost unresolved. No guest ran. Pair
the layouts on Solaris for actual dynamic binding, service activation,
late plugin loads, CPU, reads, swap and graphical workload correctness.

### 160 Caller and provider lookup placement

Run python3 lookup-reuse251.py PLACED158 NEWDIR. Use NEWDIR as placed
input to stage-integrated251.py with --relative-runs --definition-index.
The generation step models the definition index on both sides and leaves
its application to staging. The marker rejects staging without that index.
Without it, an application-first search regressed in the offline model.
The ordinary installation remains unchanged.

The generator places symbol records and strings in first-use order,
interleaving core caller records and provider probes, followed by module
requests. Each module orders its own caller records. Two generations
matched byte for byte. Run python3 check-lookup-reuse251.py PACKAGE159
PACKAGE160 after verifying both manifests. All 3168 candidate checksums
passed. Only the four intended files differed. Numeric symbol indices
move, so compare ordered bucket members by name, attributes and version.
These matched, along with resolved relocation records and other sections.
Transfer, dependency, corruption and missing-index checks passed.

The 4096-byte page LRU model includes caller symbols, names and SysV
bucket and chain reads. It tries core alone, core then app and app then
core, both with eager requests alone and with PLT requests appended.
All 90 comparisons improved across 16, 32, 64, 128 and 256 page budgets.
Example eager core-first two-library modeled misses follow.

| Caller | 32 pages, 159 / 160 | 128 pages, 159 / 160 |
| --- | ---: | ---: |
| Writer | 9938 / 5441 | 2088 / 455 |
| Calc | 7726 / 4772 | 1465 / 507 |
| Draw | 7659 / 4348 | 1475 / 445 |

The actual loader can search other images, compare names partially,
resolve versions and execute PLT calls in different orders. The model
excludes target writes, execution, read-ahead and swap. No guest ran.
Compare 158, 159 and 160 separately under the same SS2 profile before
adopting the pair or attributing CPU, RAM or disk savings.

### 161 Graphics scans and final shutdown

The earlier 122 trace attributes 150933504 swap read bytes to the exit
phase across three applications. This does not identify graphics as the
cause. VCL sets mbDeInit before draining events and later calls dropCaches.
The graphic manager's drop can call ImpGraphic::reduceMemory, which calls
swapOut even though these images are being discarded. Skip that manager
scan during deinitialization only. Normal explicit trim, document save,
configuration flush, thread joins and process teardown remain in place.

During normal scans iterate under the existing lock. After a callback
reacquires the lock resume with upper_bound instead of keeping a stale
iterator. Each pass visits at most the initial population. A newly
registered higher-address graphic can be considered if already eligible.
Run python3 check-graphic-pressure251.py in media251. The host timer
and sorted-vector adapter passed ASan and UBSan with age, failure, budget,
priority, shutdown and callback insertion/removal cases. A 4096-icon
pressure scan performed no vector copy and no membership searches. The
former two passes issued 8192 searches and the pointer snapshot alone
would occupy 16384 bytes on 32-bit SPARC for this synthetic population.

In new scratch with graphic-pressure.py run bash graphic-scan251.sh
with the absolute 158 core link directory, then repeat language-link251.py
and normal 158 staging. Both 3168-file layouts passed relocation, checksum,
transfer and dependency checks. Core exports and dependencies matched.
No guest ran. During integrated qualification compare graphics-heavy
save and close, explicit trim before shutdown, exit temp writes, swap
reads, CPU and successful reopen. Measure OS paging separately from
application graphic swap files.

### 162 Sample boundaries for the combined SS2 workload

The 122 six-launch logs have seven inferred quiet intervals for Draw's
six open checkpoints. Keep the ambiguous historical result unscored.
Use bash watch251.sh ABSOLUTE_SCRATCH with watch251.c beside the script
in that directory. Supply --phase-watch SCRATCH/watch251 when staging
the integrated layout. Opt into SST251_PHASE_MARKS=1 on the paired UFS
driver for every app. Use identical settings on both sides of comparisons.
The default remains the existing unmarked sampler.

After each flushed process row the marked sampler writes its sequence
number to the existing serial channel. The driver records received byte
offsets relative to the current launch log immediately after each disk
checkpoint. It verifies the sequence against the transferred process rows
and requires a new sample for each interval, including exit. Unexpected
sampler failures stop the marked run. Run phase-cost251.py VM --marked
to recheck the standard six-launch result folders. Process CPU and
minor/major faults are interval deltas, RSS and brk are sampled peaks,
and disk counters cover the whole guest. The break size excludes other
allocations. These intervals include automation and serial delays.
They do not measure UI response time. Continue visual-nav251.py and
suite-traffic251.py separately for response windows and swap attribution.

Run python3 ss2-16/check-phase-cost251.py VM122 from lo-replay. The host
test used the original 1993 process samples and disk counters with
synthetic serial offsets. All six reports conserved CPU, faults, disk
totals and peak samples and rejected missing, duplicate, mislabeled,
empty or prematurely bounded streams. This does not reconstruct the
original phase timings. The SPARC V7 sampler compiled against the 2.5.1
SDK. No guest ran. Check serial delivery, normal procfs exit status and
measurement overhead on the combined guest before using these results.

### 163 Fresh installation media and read-only SS2 disk verification

From lo-replay/ss2-16 run the following on stopped private images.
The QCOW reader requires local unencrypted, uncompressed qcow2 layers
without external data files. It reads physical extents reported by
qemu-img map and checks layer metadata for changes. Never run against a
live guest. No raw disk conversion is required.

    python3 check-qcow-read251.py OLD.qcow2 CLEAN.qcow2
    SST251_UFS_PREFIX=/export/home/lo37/ python3 ufs-map251.py OLD.qcow2 --inventory --qcow2 >old.tsv
    python3 package-ufs251.py PACKAGE162 --iso combined.iso

The old 13-layer SS2 base and clean CDE image matched 13 and 2 independent
qemu-io probes respectively. The earlier installation contained 3152
regular files. 3045 matched the combined package by content, 107 changed,
17 were added and libepoxy.so was removed. Old and new regular file
sizes rounded to 1 KiB fragments totaled 365694 and 354625 KiB, excluding
directories and indirect blocks. The clean CDE base contained no lo37
regular files. The installed-package check rejected the older image.

The 348 MiB ISO holds office.tar in USTAR format to preserve the long
Solaris filenames. Streaming the tar back from the ISO matched all 3168
hashes, sizes and owner execute bits. Install only in a fresh private
overlay of the clean CDE base with adequate space. With the CD mounted
at /cdrom/cdrom0 and no lo37 directory, use the guest shell:

    cd /export/home && test ! -d lo37 && tar xf /cdrom/cdrom0/office.tar

After clean shutdown check the overlay and regenerate the extent map:

    qemu-img check -q NEW.qcow2
    python3 package-ufs251.py PACKAGE162 --installed NEW.qcow2
    SST251_UFS_PREFIX=/export/home/lo37/ python3 ufs-map251.py NEW.qcow2 PACKAGE162/tree --qcow2 >new.tsv

Keep the ISO detached during measurement. No guest ran for this step.
Solaris tar extraction, installed UFS verification and the combined
workload remain pending.

### 164 Installed SS2 development base under QEMU

The 64 MiB Solaris 2.5.1 SS2 development guest booted from a private
overlay of the clean CDE disk. The existing firmware interrupt level 10
diagnostic still appeared. The first ordinary boot had no /dev/fb or
/dev/fbs entries and Xsun could not start. The console mounted the CD
and extracted office.tar into the previously empty installation path.
Available /export/home space changed from 387027 to 29074 KiB.
After sync and halt the image passed qemu-img check and all 3168 installed
regular files matched the package hashes, sizes and owner execute bits.

On a second private overlay with the CD detached, use b disk -r at the
firmware prompt to rebuild /devices and /dev. Both UFS slices reported
clean. CDE reached the graphical desktop and terminal. uname reported
SunOS 5.5.1 Generic sun4c sparc SUNW,Sun_4_75. The X root window had
eight planes, eight bits per pixel and 32-bit scanline padding. The
/dev/fb link pointed to /devices/sbus@1,f8000000/cgsix@1,0:cgsix0.
After another clean halt the child passed qemu-img check and all 3168
files still matched. The new map contained 85289 rows and a swap slice
at byte 125927424 of length 67608576 bytes.

The installed media includes the 159 definition index, 160 placement,
161 graphics changes and 162 phase sampler. ISO SHA256
72e38febb3ecaf03d07734f8363ad78256aedf95edf36fff2cc1e59b80aebf79
and SHA256SUMS digest
79151c64d2cad02f1c4d35ba71152a80397088467a84696bd6b8310734df2ed1.
Use the reconfigured child as a read-only backing image for subsequent
overlays. Retain its installation parent. No office process ran in these
two sessions. This establishes installation and display readiness only.

### Per-application provider reads during SS2 qualification

Run `python3 suite-files251.py MAP VM --providers` in the ss2-16
directory. Add `--through calc` or `--through writer` after that
application's reopen-exit marker to analyze a completed prefix. Use
the extent map for the corresponding installed image. The report
retains zero-read paths for the selected library families. Filesystem
readahead can fetch unused code and cache hits can hide actual calls.
Use service and mapping evidence separately to establish activation.

On the archived 122 QEMU workload the default file report remained
byte-identical. All 33 provider/application totals matched the original
file report (absent rows counted as zero). The Calc-only report matched
the Calc rows from the complete run. These checks exercise host
accounting only.

### SFX signature service lifetime trial

The 16 MiB QEMU Calc workload on the 164 installation read 1,146,880
bytes of libxmlsecurity.so and 1,417,216 bytes of libxsec_xmlsec.so.
This is file traffic across both sessions. It cannot identify callers.
SfxObjectShell::GetDocumentSignatureInformation constructs the UNO
signer before the existing ZIP signature stream check. The trial moves
construction to the three paths that use the signer. The original
stream check, verifier calls and supplied signer handling remain intact.

Run `python3 check-signature-service251.py /src/sfx2/source/doc/objserv.cxx`
from media251 with a host C++ compiler. The original and transformed
branches each passed 32 cases with counted service construction and
stubbed storage and verifier operations. A missing provider still reaches
the exception handler on each path requiring construction.

In a fresh cross-build directory run `bash "$media/signature-service251.sh" "$base"`
with the absolute 161 input directory, then repeat language-link251.py
with the same version maps and hint object as 161. Both SPARC libraries
linked and libsclo.so compared byte-identical to 161. This candidate is
separate from the running 165 workload. Check unsigned and signed ZIP,
script signatures, PDF and missing-provider behavior with real services
before promotion. Other callers can still activate these libraries.

### Distinguishing failed SS2 launcher transfers

In the 165 QEMU session Writer produced writer-test.vmstat but no normal
profile confirmation, ODT transfer or process report. Its terminal log
and empty watch.err did not establish the exit code. The ODT manually
recovered from the same private directory passed verify-saved.py with
6806 bytes and paragraphs Sunstorm SS2 and Second page. The recovered
632 process samples peaked at 9724 KiB RSS. Keep the first Writer exit
out of clean comparisons because recovery I/O preceded its checkpoint.
Neither navigation timing met the unchanged reference tolerance.

Rebuild the medium with office-run.sh and exercise251.sh together.
The wrapper records a failed office or sampler wait separately from
the launcher code. On failure exercise251.sh sends a diagnostic transfer
ending in failed251. The paired controller rejects it without waiting
for the success timeout. The normal profile and saved-file gates remain.

Host Bash simulation replaced the launcher with a process returning 1
and a recorded office status of 17. The old script stopped after vmstat.
The revised script preserved status 1 and sent writer-test.failed.txt,
office 17 and the completion marker. The paired finish function returned
4 and no ordinary writer-test.txt was emitted. Solaris ksh behavior and
the cause of the original Writer exit still require verification.

### Combined 165 SS2 run on installation 164

QEMU SS2, Solaris 2.5.1, 16 MiB total, GX 8-bit X, 4194304 B/s
storage cap, one office at a time in Calc, Writer, Draw order.
SST251_REUSE_PROFILE=1 and SST251_PHASE_MARKS=1. Compare with 122
as a workload observation. Sampling, disk layout and multiple code
changes differ. The later signature trial and failure diagnostics
were absent. Physical SPARC qualification remains pending.

| Application | Disk reads MiB | Swap reads MiB | Peak process KiB | CPU s | Major faults |
|---|---:|---:|---:|---:|---:|
| Calc 122 | 927.82 | 229.84 | 9928 | 67.892 | 121991 |
| Calc 165 | 855.21 | 214.62 | 9648 | 60.040 | 113847 |
| Draw 122 | 890.41 | 243.63 | 9940 | 69.654 | 120220 |
| Draw 165 | 783.39 | 209.68 | 9780 | 62.078 | 99138 |

Use suite-traffic251.py with the 164 reconfigured map and
--split-navigation. Swap reads are included in disk reads.
The 165 Writer exit required manual recovery as detailed above.
Do not count the batch as a clean pass or substitute recovered.txt
for writer-open.txt. Writer reopened the recovered ODT, displayed
both paragraphs and exited normally on that second session.
The saved and samples functions from compare-suite251.py checked the
individual files. Calc retained 21, 42 and the doubling formula. Draw
retained the new first-page text and all 23 subsequent labels in order.
All seven Draw frames differed from 122 within the page and shadow.
Both Draw navigation comparisons were unscored at the existing pixel
threshold. Only Calc had both timed visual matches.

The --providers report showed zero disk reads for libsstpngwrite,
libsstpptin, libsstpptout and libsstsign across all three workloads.
libicui18n.so.78 had 466944 bytes in Calc and zero in Writer and Draw.
The measured shared core still accounted for 210.15 MiB of Calc reads
and 208.63 MiB of Draw reads. Paging remains excessive. The guest was
stopped after the controller finished and qemu-img check passed.

### 168 indexed Cairo upload and combined package

From a fresh cross-build scratch directory run
`bash "$media/flat-upload251.sh" /tmp/bands251.o` with the matching
bands251 compositor and exact251 surface. The script relinks the
control and rejects a different digest. The stale standalone bands251.so
in the build workspace did not match the installed library. Relinking
the paired objects reproduced the installed b56718c7 control exactly.
The candidate uses the same 137-object recipe with the visual and
surface objects rebuilt together. Dynamic symbols and dependencies
matched. SPARC size reported 164 additional bytes of text and read-only
data, unchanged data and BSS. Each indexed visual adds 512 bytes for
a reverse lookup built from the existing X color snapshot.

Run `python3 check-flat251.py` in media251. The generated upload branch
passed host checks for all 256 indices, duplicate colors and repeated
misses over 16 dither phases with a simulated palette. Unavailable RGB
values use the existing gray ramp or color cube at zero adjustment.
This affects document images as well as desktop painting on the 8-bit
display. Inspect gradients, shadows, glyphs, solid fills and readback
on the next guest run. Image banding is a possible tradeoff. The
document model and vector output are outside this screen upload path.

Combine the SFX service trial with 161 inputs, repeat the lookup layout,
demand and reuse steps, and pass --flat-cairo flat.so together with
--phase-watch, --relative-runs and --definition-index to stage-integrated251.py.
Marked builds now stage the current exercise script and retain the
strings251 trace alongside failure diagnostics. All 3168 file digests,
225 office images, 16 SDK dependencies, relocation checks and curl staging
checks passed. SHA256SUMS digest
b060cdc28d8d63af3c054844edadc16101cf0fc7dd1bd0094bc4f3b84931dab0.
No runtime performance or rendering claim for this package yet.

### 169 UI function placement in the shared core

The 165 UFS trace mapped 8,004,824 bytes of core text traffic to the
Motif builder object excluding open-start and the recovered Writer
open-exit. This includes filesystem read-ahead. It does not establish
execution counts. For placement use the independent 69 executed-block
trace and its digest-matched unstripped 68 core.

In fresh cross-build scratch, with the 167 SFX trial as base, run

    bash "$media/ui-sections251.sh" "$base"
    python3 "$media/ui-placement251.py" --prepare "$base" "$elf68" "$matched69"

Each of the 13 generated UI objects must reproduce its input byte for
byte before recompilation with function sections. Link in separate
directories using language-link251.py with SST251_KEEP_CORE_SYMBOLS=1
and the same version maps and hint object as 167. Use the original
inputs, order.ld and Calc lists for the control. Run

    python3 "$media/ui-placement251.py" --compare control/core.unstripped core.unstripped

Both Calc links were identical. The stripped control reproduced the
167 core. The candidate retained the dynamic symbol names and types,
dependencies and SONAME. SPARC size reported 18780 fewer text bytes
and 4132 fewer data bytes. The 1061 new selectors matched 893 names
unique in both final links. Over the 31 recorded phase masks the sum
of distinct 4 KiB pages containing those function entries changed from
2798 to 1906. Across all 26221 common unique names of 26264 recorded
names it changed from 15597 to 14728, decreasing in every phase.

These counts reuse historical function names and count a page again
in each phase that references it. They exclude function bodies beyond
the entry page, data accesses and missed or ambiguous names. They are
neither measured RAM savings nor predictions of page fault counts.

Repeating the 168 package procedure with the reordered core passed
all 3168 digest checks, the 225 office image and 16 SDK dependency
audit, relocation checks and curl staging tests. SHA256SUMS digest
eede27d58a8c85651f80b7bb8ba071212887da61e186ce349cf58f81907fe1e2.

### 170 overlay and navigation observations

Compare package-ufs251.py inventory results for 162 and 169. Require
the same names and take only the four changed files (exercise251.sh,
office-run.sh, libcairo-lo.so.2 and libsofficeapp.so) into the delta
tree with the same relative paths. Use iso() with that four-file
inventory. Install office.tar under /export/home in a private 64 MiB
child of the reconfigured 164 disk. Refresh devices with drvconfig and
disks before mounting the CD read-only. The stopped child passed
qemu-img check and --installed against the entire 169 package. All
3168 files and owner execute bits matched. The new UFS extent map
had 85286 rows. Keep the installation layer separate from qualification.

The historical reference comparison still uses the same 64-pixel
tolerance, sampling cadence and timeout. visual-nav251.py also records
a SHA256 digest per RGB viewport in a .frames sidecar. Run

    python3 visual-nav251.py APP-down.visual --settled APP-down.png

Repeat for back. This reports the first frame matching the final PNG
when it appeared at least twice with at least 1000 pixels changed from
the initial screen. It includes caret state. This measures an observed
frame and does not establish input readiness, correct content or a
historical reference match. Host checks with the 165 Calc Page Down PNG
and simulated counters rejected one hit and recognized two while the
historical comparison remained unscored.

### 171 sampler failure and 172 handoff

In the 171 SS2 run Calc saved 21, 42 and the formula but the marked
launcher rejected its sampler wait with status 127 after a successful
office wait. The diagnostic transfer held 696 rows with 696 serial
markers. watch251 itself has no return path for 127. Do not treat this
as a successful run or assume the same cause for 165 Writer.

The marked sampler now publishes its PID and final status by rename in
the session's new private working directory after closing stdout. The
launcher requires a matching PID and zero status within 30 seconds.
This avoids relying on the Solaris shell retaining a second child's
wait status. Existing marker, row, profile and saved-file checks remain.
A host stub around the C publication code and the shell check accepted
success and rejected a nonzero result, wrong PID, malformed record and
missing file. Rebuild with watch251.sh and repeat the 169 package steps.
Only watch251 and office-run.sh changed. The 172 package SHA256SUMS
digest was ac85249b99ddc56e5691e8ed0ab78d8a6d764a3900a84a47d780763c9ed32f58.
A private child of the 170 installation passed qemu-img check, all
3168 installed files and owner execute bits, and produced 85290 extent
rows. Qualification must use a separate 16 MiB child.

### Combined SS2 run 173, package 172

Solaris 2.5.1 QEMU SS2, 16 MiB total, 8-bit GX CDE, 4 MiB/s disk cap.
One reused profile, sequential Calc, Writer and Draw. Phase markers on.
The controller and all six launches exited successfully. The stopped
overlay passed qemu-img check. No physical hardware result.

| Application | Guest read MiB | Swap read MiB within reads | Write MiB | Peak process RSS KiB | CPU s | Major faults |
|---|---:|---:|---:|---:|---:|---:|
| Calc | 835.01 | 208.63 | 146.54 | 9644 | 54.893 | 103644 |
| Writer | 746.79 | 186.32 | 124.80 | 9432 | 55.233 | 96242 |
| Draw | 785.40 | 211.98 | 147.09 | 9412 | 58.330 | 100085 |

compare-suite251.py against 122 confirmed 21 and formula A1*2 giving 42,
two Writer paragraphs across pages and 24 Draw labels with the first
edited. All 25 historical frames differ. Draw page 2 and reopened page 1
were visually checked. The input frame had no explicit style. The saved
gr1 inherits standard solid #18a303. The reopened screenshot has 2600
uniform #009900 pixels in [600,730) x [230,250), an indexed approximation.
No historical navigation match. First recurring exact final viewport
samples down/back were 2.55/2.04 s Calc, 0.52/0.52 Writer and 2.54/2.03
Draw. These include sampling delay and do not establish input latency.
Observation windows include background activity. Run 122 lacked markers.
Treat changes as combined observations, not isolated feature savings.

suite-traffic251.py --split-navigation and suite-files251.py used the
172 UFS extent map. With ELF_READS251=1 and SST251_UFS_PREFIX=/export/home/lo37/
in faults251.py, group libsofficeapp.so bytes by section across the run.
Of 586.20 MiB, .text accounted for 276.92, .dynstr 105.41, .rodata 103.89,
.dynsym 39.40 and .hash 16.09 MiB. The 169 map relink matched the stripped
core byte for byte. Counts include read-ahead and repeated reads. They
are neither memory sizes nor guaranteed savings. Paging remains excessive.

### Private weak functions, trial 174

For the closed 172 package only, repeat the 117 inventory, check, maps
and verify commands with --weak-functions on each command. Use the
installed tree for inventory and both installed program directories
for verify. Start from the active map for each library including Draw's
split provider map. Relink both variants with identical inputs, strip,
apply lookup-layout251.py, lookup-demand251.py and lookup-reuse251.py
and stage as for 172. Do not reuse the plan after changing the package.
A symbol in another image, even an undefined weak reference, excludes
that name. No objects or type data qualify. This test does not cover
external plugins, string-based lookup or runtime interposition.

All four raw controls matched 169 byte for byte. The staged dynamic
contracts retained dependencies, SONAME and all symbols except the
planned default-visible weak C++ function definitions. Core, Writer,
Calc and Draw respectively lost 594, 124, 212 and 22 exports, saving
140544, 22240, 74256 and 6144 file bytes. No other files changed.
Sectionless inventory, relocation checks and negative cases, curl
staging and all 3168 manifest entries passed. SHA256SUMS digest
8b45627ecc3749820447b943d7f2c43df2d0890391c8a0e70989505f8a58f7f2.
This remains opt-in pending combined guest coverage including first
use of deferred providers. File size does not predict resident savings.

### Shared runtime layout refresh, trial 175

Repeat trial 174 staging with --refresh-shared after the final application
link and layout. The ordering stream probes the core, provider's own
relocations and then all three application streams. For each private
provider, compare the input with that placement on each core + provider
+ single app stream and the provider alone at 8, 32, 64, 128 and 256
file pages. Require at least one improvement and no regressions across
those 20 comparisons. The model only covers name and symbol lookups with
4 KiB pages, not Solaris paging, search scope, PLT traffic or elapsed time.
No new startup loads are requested.

The private C++ runtime, ICU common and i18n, XML and generic VCL plugin
changed. Cairo remained byte identical. At 32 pages only libstdc++.so.6
improved, from 8355 to 5050 misses for Writer, 7615 to 4571 for Calc
and 7190 to 4281 for Draw. Its own stream went from 2543 to 1542.
In addition to the inverse permutation and chain checks, compare all six
pairs with module-private251.py contract and readelf -Wr, ignoring only
the high 24 symbol-index bits of the ELF32 relocation info column. All
pairs agreed. Relocation negative checks, curl staging and 3168 manifest
checks passed. SHA256SUMS digest
1bac193c4d2843299f6944de2065fa373d5162c116f65b8007471385973b3f87.
Guest startup, paging and first use remain unmeasured for this combination.

### Compact configuration trees, trial 176

Start with a fresh copy of the 128 configmgr/source headers and sources.
Apply python3 config-tree251.py configmgr/source and add the suite's
workdir/UnpackedTarball/boost to the existing include path for all
31 objects. Rebuild and relink with the 128 recipe. The map still uses
the compact allocator, stable element addresses and LengthContentsCompare.
The Boost.Container red-black tree stores color in existing pointer bits.
Keep normal destruction, deferred roots, user overrides, backup and flush
paths. Leave SAL_CONFIG_STATICIZE unset.

The original stripped control matched 128 byte for byte. The first
candidate removed the weak std::piecewise_construct definition. Keeping
its address in nodemap.cxx restored the exact dynamic contract including
dependency order. The final link grew from 498968 to 505208 bytes.
A SPARC V7 object with char arrays sized by sizeof(NodeMap) and
sizeof(NodeMapImpl::stored_allocator_type::value_type) measured 24 and
20 bytes respectively via readelf -s. The prior std::map plus owner and
iterator and std::_Rb_tree_node of the same pair used 32 and 24 bytes.
Thus 8 bytes per map and 4 per entry are saved before page rounding.
Neither shutdown traffic nor actual working set has been measured.

Run the host allocator and container comparison with assertions enabled:

    g++ -std=c++20 -Iconfigmgr/source -I"$boost" -O1 -g \
        -fsanitize=address,undefined -fno-sanitize-recover=all \
        check-config-tree251.cxx -o probe
    ./probe

All 50000 mixed operations passed, including duplicate insertion, retained
addresses, ordered copy, swap and final page return. Repeat 175 staging
with just the new libconfigmgrlo.so in the private provider directory.
All 3168 files, curl checks and relocation checks passed. SHA256SUMS
digest 1626f576b77d753c2b334fc89f9cdb085a1c5fc724fd4264afb9e8baf188e679.
Check deferred configuration loads, editing, override persistence across
reopen and exit reads together with the outstanding suite changes.

### Registry directory placement, trials 177 and 178

The 173 guest trace counted 22867968 read bytes from types/offapi.rdb.
This includes read-ahead and entity bodies. Repeat trial 176 staging
with --registry-layout on a fresh unmodified registry source. The build
appends standard UNOIDL directories and names to types.rdb and
types/offapi.rdb, changing only the root offset in the original bytes.
Every leaf retains its absolute offset. No runtime preload or new reader
is needed. The installed pair grows by 136040 bytes. Leave oovbaapi.rdb
unchanged. Compare the installed program directories with

    python3 check-registry-layout251.py "$before" "$after"
    python3 check-registry-path251.py "$reader" "$after"

Use the 147 reader.cxx. The extracted reader probe visited 5376 leaves
and 143 modules across all three files. Truncated headers, invalid root
offsets and excessive counts were rejected. The first breadth-first
layout increased the sum of distinct directory pages per office lookup
from 10546 to 13877 and was rejected. In 178 align the appended area and
keep each namespace with its descendants. For all 4011 office entries
the sum fell to 9287 with maximum 4 unchanged. The union shrank from 76
to 30 pages. For 436 core entries the sum fell from 954 to 725, maximum
3 to 2, union 12 to 4. Counts model successful binary searches of whole
entries and names on 4096-byte pages, excluding the once-read header,
leaf data and cache reuse. Actual SS2 reads and paging remain unmeasured.
All 3168 checksums, curl and relocation tests passed. SHA256SUMS digest
019c2680cb504e0c95ec7a3d2582a5d74839e77a33d37ee026f4fb649349b2f5.

### SS2 combined run 180 against 173

A 64 MiB installation child applied the 12 changed files from 178 and
halted. Verified the stopped 179 overlay with qemu-img check and
package-ufs251.py --installed including all 3168 files and owner execute
bits. ufs-map251.py produced 85280 rows. Ran the same 16 MiB Solaris
2.5.1 QEMU SS2 GX CDE workload, marked phases, shared profile and 4 MiB/s
cap as 173 in a separate child. The controller exited successfully and
the stopped test overlay passed qemu-img check. No physical test.

| App | Guest reads MiB | Swap subset MiB | Writes MiB | Peak process RSS KiB | CPU s | Major faults |
|---|---:|---:|---:|---:|---:|---:|
| Calc | 814.86 | 203.27 | 144.04 | 9884 | 58.226 | 107594 |
| Writer | 748.30 | 187.92 | 126.61 | 9980 | 56.706 | 101138 |
| Draw | 792.39 | 215.66 | 148.00 | 9788 | 61.303 | 106607 |

compare-suite251.py confirmed the saved formula and values, both Writer
paragraphs and all 24 Draw labels. Compared to 173 only five Writer and
one Draw frame differed within 2 by 16 or 2 by 17 caret-sized rectangles.
Historical navigation references still failed to match. First recurring
final viewport samples down/back were Calc 2.54/2.54, Writer 0.51/1.53
and Draw 2.04/2.03 seconds, subject to the 173 timing caveats.

Using the same file and ELF reports as 173, combined reads fell from
2367.20 to 2355.55 MiB. Swap reads stayed near 607 MiB. CPU rose from
168.456 to 176.235 seconds and major faults from 299971 to 315339.
Core lookup table reads fell from 160.90 to 154.39 MiB, while C++ runtime
lookup reads rose from 64.43 to 65.02 MiB. The two registry files rose
from 25.64 to 28.07 MiB and configmgr from 34.59 to 35.48 MiB.
Changes are bundled, with no causal attribution to an individual option.
Do not promote the combination based on the locality model. Retain 173
as the comparison baseline. Deferred-provider and override coverage
remain separate from these document operations.

### Motif cascade demand trial 182

Return to the 173 comparison baseline. The 169 core used menubarmanager251.o,
not the earlier defer-menu experiment. native-panel.cxx native_fill calls
HandleMenuActivateEvent before populate. Delay child manager population
including command aliases, handlers and nested manager listeners until
that activation. The menu model and first level manager objects still
exist. Keep owned popups, root, standalone menus and accessibility eager.
GetPopupController enumerates already instantiated controllers. In the
generated source unopened non-accessible children do not create any.
Review that assumption when updating the framework.

In fresh absolute scratch, run bash "$media/menu-demand251.sh" "$base"
with the 169 sections directory. Run language-link251.py with the same
169 version scripts and hint. Compare control object bytes, core dynamic
contract and Calc bytes. Repeat 169 placement and 172 staging with
--defer-menu and no 174–178 options. Only office-run.sh and the core
changed in the 3168-file manifest. The core grew by 7864 bytes. Checks
above, curl staging, relocation checks and manifest verification passed.
SHA256SUMS digest adb8a78351e9a1842077a625e6dff0459c973a0e4b6f5c75ceeddd3c30b2d55d.

Run python3 check-menu-demand251.py /out/media251/menubarmanager251.cxx
with the generated source. The host probe compiles the actual inserted
branches with stub dependencies. It verified eager exceptions, disposal,
missing factory retry, recursive activation, partial failure and repeated
activation. It does not exercise real event routing. In the next integrated
guest check first and repeat File, Edit and nested menu activation, command
dispatch, shortcuts, settings replacement, controller queries, accessibility
and closing unused menus. Measure first use as well as unused startup
and shutdown before claiming any resource savings.

### Dedicated Motif panel layout, trial 184

Run python3 motif-layout251.py BASE COMMANDS in a fresh cross directory.
BASE is 182 and COMMANDS is the shared-size251.sh log3 that compiled
the input framework layoutmanager.o with function sections. Use the
same language-link251.py invocation, private maps, hint and integrated
staging options as 182. This is specific to the native panel build where
creation of standard framework bars was already suppressed. The Motif
panel still owns toolbar groups, rows and wrapping. Do not apply this
specialization to other desktop plugins.

Remove the standard ToolbarLayoutManager constructor, child event
subscription and link input. Preserve non-toolbar cleanup on frame
detach, initial layout after docking attachment, model-based preview
checks and independent status bar height accounting. The separate
toolbar factories still have explicit clients through the standard and
add-on wrappers. Their presence in a read-ahead region is not proof of
activation. They were not removed here.

The SPARC control object matched the linked input. nm -Cu showed 40
ToolbarLayoutManager method references before and zero after. The core
shrank from 58133848 to 58043624 bytes with identical dynamic contract.
Calc was byte identical. Only the core and launcher changed compared
with 172. All 3168 manifest checks, relocation and curl tests passed.
SHA256SUMS digest 70fb2de1d7bd2f57bbe769911278311460887b6e6d58f10a927dcbc0a4f7995a.
In addition to 182 check first display, resize through group wrapping,
Draw's vertical strip, status and progress bars, preview frames, frame
replacement and teardown. No RAM or paging improvement inferred.

### Indexed toolbar upload, trial 185

In media251 regenerate fill-widget251.c with python3 fill-panel251.py.
Run python3 check-icon-upload251.py ICON_DIRECTORY with the generated
icons251.h from the same native panel build. The host test compares
all 132 icons (33792 pixels) against scalar nibble decoding using
synthetic palette values and padded rows. It covers repeated requests,
cache reset, failed XImage and GC creation and unsupported pixel size.
The supported target is the default 8-bit X screen. It does not exercise
real colormap allocation or X server behavior.

Use the C flags from native-gen251.sh and the focus99 includes. The
unmodified control matched fill-widget251.o from the 142 plugin list.
Substitute just that object in a private copy of native-gen.list and
relink with the 142 X11-only recipe. The core remains 184. The plugin
retained the dynamic contract and grew 7104 file bytes. readelf -Wl
showed the second LOAD starting at 0x11a000 instead of 0x118440 with
a 0x1aa8 alignment gap. The two segment memory sizes grew by 280 and
8 bytes respectively. File growth does not measure runtime memory.

Stage as in 184 with the new private plugin. Only the core, plugin and
launcher differ from 172. The relocation, curl and 3168 checksum checks
passed. SHA256SUMS digest
9fbcd6e31248fee41a7bad08f396a64db775287a5f129eee4d34da9320ae7340.
Check toolbar pixels, Draw strip, resizing, repeated windows and final
display close with the combined menu and panel changes. The transient
upload batch ends at placement or display shutdown. Finished pixmaps
still use the existing display cache. No guest savings measured yet.

### 185 combined UI test on a 64 MiB SS2, run 189

In the private Solaris 2.5.1 QEMU GX CDE development guest, apply the
three changed files from 185 to a child of 172 after login. Mount the
resulting lo37 tree read-only at /mnt and run menu-cycle251.sh in order
for writer, calc and draw from a focused terminal in /var/tmp. The 186
installation passed inventory and extent checks against 185. Two children
of 186 failed before login with Xsun reporting Server already running.
Do not count those boots as application tests. Run 189 used the same
three-file update in the active desktop session. After the workload use
init 0, quit at the firmware prompt and check the stopped overlay.
qemu-img check and package-ufs251.py --installed passed all 3168 files
and owner execute checks. ufs-map251.py produced 85510 rows.

| Application | Tools | Edit rows on each open | Sampled peak process RSS KiB | Peak brk KiB |
|---|---:|---:|---:|---:|
| Writer | 60 | 29 | 43300 | 8112 |
| Calc | 65 | 24 | 42544 | 6912 |
| Draw | 68 | 23 | 40548 | 7664 |

At width 1125 each panel reported height 81. The first and repeated Edit
menu crops matched within each app and each close released all transient
rows. Writer Go to Page passed the selection, caret, clear and typed
checks. The saved documents retained Writer text, Calc 21 and 42 with
the doubling formula, and all 24 Draw labels with the first edited.
Visual inspection showed horizontal icons and the vertical Draw strip.
No evidence yet for nested dispatch, resizing, accessibility, reboot of
189, or a 16 MiB improvement. These peaks include file-backed mappings
under a larger RAM limit. No physical hardware was used.

### 190 Profile backup encoder workspace

For the combined native panel replay, run python3 backup-memory251.py
in a fresh directory with the absolute 184 link directory and the log3
that built comphelper/source/misc/backupfilehelper.o as arguments. Use
the same language-link251.py inputs as 184. The original object matched
byte for byte, the SPARC core linked with unchanged module-private251.py
contract (58043624 to 58043648 bytes) and the Calc library was identical.
Keep the 185 plugin. This is a candidate for the next combined image.

Repeat the host probe from 126 without NDEBUG. The additional 14 wrapped
streams use Z_BEST_COMPRESSION and 16384-byte chunks. All 42 streams
round-tripped with zlib 1.4 and the encoder allocations were released.
For the 1608890-byte XML fixture, reducing memory level from 8 to 5
cut cumulative allocation requests from 268112 to 153424 bytes while
output grew from 75677 to 76185 bytes. This applies when compressing
changed backups. It does not establish resident savings or explain the
exit swap traffic. No change to extension tracking, compression level,
history size, restore path or copy count.

In the integrated guest run check changed and unchanged profiles,
extension state, recovery of pre-change and new backups, safe mode,
and exit paging. No guest or hardware results for this candidate yet.

### 191 and 192 Private provider lookup chains

For 191 use the linked 190 core, 184 app inputs and 185 plugin with
the 185 recipe. Recompute lookup-layout251.py, lookup-demand251.py and
lookup-reuse251.py before staging with --defer-menu --relative-runs
--definition-index and the same phase sampler and flat Cairo. For 192
add --provider-index only. Compare with
python3 check-definition-index251.py --providers CONTROL CANDIDATE
where both directories contain SHA256SUMS and tree. Verify each complete
manifest inside tree and run curl-stage-test251.py on each program tree.

Both 3168-file packages passed checksums, dependency audit, relocation
checks and curl staging. Manifest digests in control and candidate order

    ff0cc6537f3175b8cc246c173b6a38d09c764613fdad35b8473a648b58cd3763
    5ec7f6d9cd670598f81c4ad699c28758738359cbb453fa5c066663de29ad8d45

Only the six private provider hash indexes changed. The 159 rule bypassed
141 libstdc++, 93 ICU common, 756 ICU i18n, 72 XML, 288 Cairo and 771
Motif plugin import-only records. Ordered surviving chains, bytes outside
the index, idempotence and three corruption checks per library passed.

Independently probing every provider with each app and core non-PLT
stream totaled 178337 versus 132766 chain visits. Modeled 32-page
misses fell from 15763 to 15598. Both 128 and 256 pages gave 573 for
each layout. This overstates searches for unloaded providers and ignores
actual loader order, PLT use, other callers, swap and read-ahead. Keep
the trial opt-in pending Solaris startup, first use and repeat checks
including localization, XML import and rendering. No target RAM, CPU
or disk saving established. No physical or guest run in this batch.

### 193 Compact ODF XML token tables and on-demand names

From a fresh replay directory containing xml-cache251.hxx run
python3 xml-names251.py BASE LOG3 with the absolute 190 link directory
and the log3 used for both xmloff/source/core objects. Use the 190
language-link251.py command and 192 placement and staging recipe with
this core. The generator compares both control objects byte for byte.
Use the matching generated tokenhash.inc and tokens.hxx from this build.
It checks every fast parser spelling and ID and emits compile-time
checks against the legacy enum, whose DUMMY entries have distinct names.
Review any upstream changes to the two APIs before updating the replay.

Build the host check in the same directory with
g++ -std=c++20 -O2 -pthread -Wall -Wextra -Werror check-xml-names251.cxx -o probe
and run ./probe /src/xmloff/source/token/tokens.txt. Both 3357-entry
vocabularies passed, including legacy C++ literal comparison, fast
round-trip, unknown inputs with NUL or high bytes, invalid lengths,
four concurrent readers, retry after a throwing factory and stable
references. The host probe uses std::string for the cache value.

The shared name pool uses 49246 bytes before the final terminator.
The fixed 8192-slot index uses 16-bit token numbers. Lookups compare
the full key after probing. No per-name pointers need relocation.
UTF-8 sequences, Unicode names and legacy strings use separate caches
with 16 slots per allocated block. Published values must stay alive
for callers retaining references. They are released at static teardown.

SPARC size totals for the two input objects

| Section | 190 | 193 |
| --- | ---: | ---: |
| Text and read-only data | 565810 | 85209 |
| Data | 1316 | 1508 |
| BSS | 53793 | 2793 |

The linked core went from 58043648 to 57570128 bytes with identical
dynamic contract. Calc linked identically. Only libsofficeapp.so changed
in the 192 versus 193 manifests. All 3168 checksums, relocation checks,
dependency and curl staging checks passed. SHA256SUMS digest
c4ce6e7636fc3263e81207882289f48589851393b43cd9a78bd216991d3c1a08.

BSS excludes allocated blocks and strings. Measure actual CPU and
paging including probe collisions, string length scans and locking.
Check first and repeated ODF import, namespace handling, unknown
attributes, edit, save and reopen across all three apps. Include large
documents and shutdown. No new guest or hardware measurements.

### 194 ODF style maps and converter demand

In a fresh cross-build directory run python3 xml-maps251.py BASE LOG1
LOG2 COMMANDS with the absolute 193 link directory, the two shared-size
log3 files for sdpropls and PropertyMaps respectively, and the module
split commands file for Calc. The unchanged inputs must reproduce all
six linked objects byte for byte. Keep the Calc split control at -O2.
Copy module-private251.py for contract checks. Use the 193 link command
and regenerate the 193 placement and staging with BOTH linked outputs.
Run python3 check-xml-maps251.py alongside xml-maps251.py in the same
container with the matching /src mounted.

The host probe compiles both mapper bodies against stand-ins for UNO,
the vocabulary and the converter factory. Before first conversion the
export and import factories held 2 and 3 distinct types respectively
in the control, zero each in the candidate. Entry order, import-only
filtering, namespace and type matching, duplicate iteration, merging,
factory ownership after source release, removal, repeated lookup and
two concurrent readers passed. Actual property conversions require
the integrated suite. Each entry refers back to its factory owned by
maHdlFactories, and the factory retains the converter by masked type.
Lookup and insertion share a recursive mutex across merged mappers.
The name stays a token until a caller requests the Unicode string.

Thirteen drawing, chart, page and spreadsheet arrays use constinit.
The text totals for the four array objects fell by 35788 bytes. Data
grew by 16008 bytes and BSS decreased by the same amount. The raw core
and Calc gained 412 and 89 relative relocations respectively. The
core shrank from 57570128 to 57558712 bytes and Calc grew from 17582112
to 17583744. Both dynamic contracts matched. Relocation and curl checks,
dependency audit and 3168 checksums passed. Manifest digest
32d0776444c95a61d0a11e4ca0a22da2b467f7bd67f7f118821b31fbe10d9db2.

Measure first and repeated style conversion and exit, including the
added relocation writes and factory lock costs. Compare Writer page
styles, Calc cell/row/column formats and Draw chart and shape attributes
through save and reopen. Cover missing handlers and legacy namespaces.
No guest or physical measurement in this batch.

### 195 SAX attribute storage and namespace scope

The existing replay.sh invocation of xml-stream.py now also transforms
sax/source/tools/fastattribs.cxx. Use a clean source tree. The clone
constructor copies through the final value offset including its NUL
terminator, after copying the vectors. The first add allocates the
value buffer. A clear after at most 1024 bytes drops capacity over
8192 bytes. The offset and token vectors shed capacities above 513 and
512 entries after at most 32 tokens, and the unknown vector above 256
after at most 16 unknowns. These thresholds are tuning choices.
Namespace declarations are constructed on demand and popped to the
parent count on close. Vector capacity remains reusable.

Run python3 check-sax-storage251.py /src and python3 check-xml-stream251.py
/src in media251 against the unmodified input. The first host test uses
the actual constructor, append, clear and namespace bodies with stand-ins
for the surrounding SAX types. Two consecutive 131072-byte attributes
reused storage. The following two values occupied eight bytes including
terminators. The clone requested 131073 bytes before and eight after.
Clearing the small list left 131073 versus zero value bytes allocated.
The empty clone, embedded NUL, unknown attribute, append after clone,
2048-entry reuse and 100 nested declaration cycles passed. After closing
each child, 192 versus one namespace objects remained constructed.
The existing libxml2 text, worksheet sequencing and error tests passed.

For the SPARC diagnostic use 136 fastparser flags and shared-size
fastattribs flags with -ffunction-sections -Os. Substitute both objects
in the 194 core inputs and section order. Repeat 194 linking and staging.
Only libsofficeapp.so changed. It retained the same file size and
dynamic contract. Dependency, relocation, curl and all 3168 manifest
checks passed. SHA256SUMS digest
6ca677325c5afac996ffc99c8b06b1b18ebddcd95493478820e387a4a8e82d68.

These are synthetic storage observations. Check ordinary documents,
large followed by small shape and text-frame attributes, repeated large
attributes, namespace shadowing and error cleanup in the combined guest
workload. No Solaris memory reduction or hardware result inferred.

### 196 Redland query engine on demand

Run bash /path/to/media251/xml251/query-demand.sh in fresh scratch
after the XML build. Use 195 inputs with the additional argument
--query-demand /path/to/scratch/librdf-lo.so.0 to stage-integrated251.py.
Only the private Redland and UNO RDF libraries changed. The former
grew from 187692 to 188244 bytes, the latter stayed at 259156.
Neither the launcher nor any packaged program DSO now has a direct
Rasqal dependency. Its 410412-byte file remains installed. The SPARC
build retained the Redland exports. There is a compiler deprecation
warning for the upstream rasqal_query_results_formats_check API.
All 3168 checksums, relocation, dependency and curl checks passed.
SHA256SUMS digest
cd5e8220d45b3f372e13a1cdcd98b724d13d23cece08619cf29186059ea4367b.

The private Redland build depends on the existing UNO repository world
mutex around query operations. Do not install it as a system replacement.
Normal world creation keeps Raptor and the graph store available.
Query creation, query language and result format inspection and explicit
Rasqal access trigger query initialization. An external world, an init
handler or SST251_PRELOAD_RASQAL=1 requests early initialization. All
50 function pointers must resolve before publication. The handle stays
loaded for result and world lifetimes. Missing bindings report failure
and release the incomplete handle.

For host coverage use isolated copies of the three matching unpacked
source trees in the scratch directory, excluding previous build objects
and generated Makefiles. Configure Raptor and Rasqal with prefix
$PWD/host (absolute scratch path), --disable-static, Raptor --with-www=none
and Rasqal --with-regex-library=posix. Set ICU_MAJOR and ICU_MINOR to
the host icu-uc version components. Install only in that prefix. Use
host/lib/pkgconfig and host/lib for host dependency discovery. Configure
host Redland with --disable-modular --disable-static --with-bdb=no
--with-sqlite=no --with-mysql=no --with-postgresql=no. Build the 36
matching .lo targets with make -C redland/src using the SPARC object
basenames. The full host install hit a bundled libltdl argz.h error.
The test directly links the non-modular objects. Copy check-query.c
and check-query.sh into scratch beside the generated sources and run
bash check-query.sh on Linux.

The host control had Rasqal mapped at launch. The candidate parsed and
serialized RDF/XML through shutdown without mapping it. First and second
SPARQL ASK returned true for the imported triple. Explicit preload,
absent library and incomplete library checks passed. Both negative cases
returned no query twice and the model retained its single statement.

Run 173 counted 2502656 read bytes for Rasqal. This is historical traffic,
not a saving. Verify Solaris loading and failure propagation through UNO,
SELECT and CONSTRUCT as well as ASK, document metadata preservation and
paging in the integrated guest run. No guest or physical result here.

### 197 One private FreeType implementation

In a fresh diagnostic directory with the standard XML, Cairo and desktop
replay inputs, run the following from the SPARC cross-build environment.
Use absolute paths. The first argument to one-font.sh is the 168 flat
Cairo build directory and the second is its band compositor object.
For one-font.py pass the 195 core build, the 185 native UI build, the
138 Writer filter build and the current core version script.

    bash "$media/cairo251/one-font.sh" "$flat" "$bands"
    python3 "$media/cairo251/one-font.py" "$core" "$ui" "$filters" "$map"

Copy the control and shared directories to the staging host. Replace
the raw core with shared/libsofficeapp.so and use identical 196 raw app
inputs. Regenerate lookup-layout251.py, lookup-demand251.py and
lookup-reuse251.py. Use the 196 stage-integrated251.py command including
--query-demand and the original --flat-cairo control, adding
--shared-fonts DIR with DIR containing control and shared. Verify with
python3 cairo251/check-one-font.py BEFORE AFTER on package roots. Run
curl-stage-test251.py on the new program directory.

The FreeType archives from the build and install trees matched. Keep
one implementation in the already required private Fontconfig DSO.
Pull in the additional glyph and synthesis objects there. Omit the
archive in the merged core and Cairo. Replace it in the module archive
group with the shared provider under --as-needed. No additional direct
dependencies were retained by these modules. Control builds matched
the unplaced inputs including the existing UUI transfer name adjustment.
This changes which DSO owns exports in a closed package. Do not mix
these clients with earlier private libraries. No external plugin ABI
claim is made.

Both manifests passed with 3168 files. All 168 FT_ and TT_ definitions
are available from one provider. The core has 16 direct imports and
Cairo 42. No other packaged client has a direct font import. All 18
relinked libraries retained their dependency sets and non-font exports.
Calc's raw input matched. Its final lookup table order changed with
the core request stream. Symbol inventory, search order for identical
names, resolved relocations, code and all other sections matched.
Dependency audit, curl checks and relocation comparisons passed.
Manifest digest 125543867591451cde8f026b190a01a17df86a7819b3b218ce0c42e9fdfbd8b0.

| Packaged bytes | 196 | 197 |
|---|---:|---:|
| Native UI plugin | 1224144 | 561592 |
| Shared core | 57558712 | 57493488 |
| Private Fontconfig | 1226868 | 1235276 |
| Desktop backend | 734692 | 71988 |
| Writer import filter | 3886512 | 3223912 |

The package lost 9979068 bytes including 7807564 text, 1559976 read-only
data and 248892 dynamic relocation bytes (20741 ELF32 records). Libraries
seen in run 173 account for 3368932 bytes of the file size delta.
Unchanged .data and .bss totals and cold code make these unsuitable RAM
estimates. Measure startup, editing, scrolling, shutdown, first and
repeated font use, fallback glyphs, synthetic styles, embedded fonts,
PDF and printing under Solaris. Check font rendering and glyph metrics
across all three apps. No new guest or physical result in this batch.

### 198 — shared exception cleanup entry, cross-link trial

In the isolated 251 builder run `bash cpp-link.sh --shared-unwind /tmp/new-dir`
with an unused absolute destination. Set SST251_SHARED_UNWIND to the
resulting absolute libstdc++.so.6 path for desktop251.link calls with
separate output directories, STRICT=1 and SST251_LOCAL_CALLS=1. Leave it
unset for controls. Keep the provider and its callers together.

Compared standard object lists for libswlo, libsclo, libsdlo, libucb1,
libunoxmllo, libucpfile1 and libdeployment. After target strip
--strip-unneeded the seven libraries shrank by 194264 bytes combined.
Target nm showed each local _Unwind_Resume replaced by an imported
__wrap__Unwind_Resume. readelf -d and --dyn-syms -W showed unchanged
NEEDED sets and defined symbol names except for that one new runtime
export. Stripped runtime size was unchanged. These are diagnostic links,
not a staged suite or a resident memory measurement.

The SPARC driver and both test DSOs linked. Run unwind-test251 with the
trial directory first on LD_LIBRARY_PATH and the packaged program
directory second on Solaris. Require exit zero for both passes through
throw, catch, rethrow and destructor ordering. Still pending along with
integrated package verification, guest workloads and physical checks.

### 199 — integrated standard clients of the private unwinder

Run `python3 shared-unwind251.py NEW_OUTPUT RUNTIME_DIR` beside desktop251.py
in the 198 cross-builder, with RUNTIME_DIR from cpp-link.sh --shared-unwind.
Add `--shared-unwind NEW_OUTPUT` to the 197 integrated staging command.
The checked list covers 82 ordinary links whose stripped controls matched
the selected files before dependency compaction. Of 117 paired links, 15
differed from the historical base and 20 more have specialized selections.
Preserve those custom builds until their own recipes are converted.

Rebuilt the 82 pairs and runtime pair with the dedicated recipe and
compared each byte for byte with the broader build. Staging passed the
four relocation comparisons with negative cases, program audit (225 ELF
images, 16 SDK dependencies), curl-stage-test251.py and all 3168 checksums.
Manifest SHA256 e2f7b5e043db505cacf5d39bf7550a7c9926f63cc202d50f6580e751fa29783b.

Compared with 197 only the runtime and 82 named clients changed. Exactly
those clients import the alias and all retained their final dependency
sets. Installed binaries shrank by 2313396 bytes, including 617380 across
22 clients seen in run 173. This measures file size only. The three main
application libraries still use their custom builds. Solaris exception
cleanup, rendering, CPU, paging and memory remain unverified for this tree.

### 200 — shared exception cleanup for the customized font clients

Run `python3 shared-unwind251.py NEW_OUTPUT RUNTIME_DIR FONT197 UI185 FILTER138`
with the consolidated font build, native Motif object list directory and
Writer filter object list directory. Add `--font-unwind NEW_OUTPUT` to the
199 staging command alongside --shared-unwind and --shared-fonts. The
runtime must match both pairs. Locate it by filename in the link inputs
because the Motif plugin prepends libXm, Xt and X11.

Two builds reproduced the same stripped controls and candidates. Exactly
the 15 font clients changed from 199. Their final export names and needed
libraries were unchanged. This brings the alias to 97 clients, saving
another 428356 installed bytes. Five of the 15 appeared in run 173.
The 225-image program audit, font checks, four relocation comparisons
with negative cases, curl staging checks and 3168 manifest hashes passed.
Manifest SHA256 2895d9a19d32f12226c0ebb9bcdee2ee4afdc81d199fe55cc8fe1bf7b5cecfc1.
No new guest or hardware measurement. Test exception propagation through
Motif callbacks and Writer filter failures during integrated qualification.

### 201 — ordered application and core exception cleanup

From a fresh directory in the cross-builder with desktop251.py run
`python3 engine-unwind251.py RUNTIME198 FONT197 SAX195 DOC124 VIEW139 DRAW144_IMAGES FORMATTER_HINT CORE149_MAP`.
Supply the formatter demand hint object and core version script. Compare
the control links against their original stripped binaries. The first
Writer control differed by 64 bytes until the historical MS filter,
ICG and text conversion exclusions were restored. All four then matched
byte for byte. Use the shared directory as the new raw input. Reapply
lookup-layout251.py, lookup-demand251.py and lookup-reuse251.py in order.
Pass the old 197 raw directory as --engine-controls alongside both 200
unwind options, using the new raw and placed directories for staging.

All four relocation comparisons and negative cases, 225-image audit,
curl staging and 3168 checksums passed. Manifest SHA256
d744ff7afdfb9594261a68cef9ce724b9adf14d169ac685c16b5a44bfb2fd3ae.
Only the four requested program images changed from 200, with identical
export name and needed library sets. 101 clients now import the helper.
The additional 112720 bytes saved on disk bring the reduction from 197
to 2854472 bytes. Runtime cleanup, visual operation and 16 MiB paging
remain pending. No guest or physical run in this batch.

### 202 — reduce private libstdc++ lookup pressure

Generate with `python3 runtime-exports251.py TREE201 runtime.map`. In
the cross-builder run `bash cpp-link.sh --shared-unwind ABS_NEW runtime.map`.
Target strip --strip-unneeded the resulting libstdc++.so.6 into a folder
with runtime.map. Add --runtime-exports FOLDER to 201 staging. The map
is regenerated and compared during assembly. Use this only in the closed
suite tree. External extensions or names built dynamically can require
additional exports. Never install the library system-wide.

`python3 check-runtime-exports251.py TREE201 TREE202` verified the
4289 localized function names and unchanged other file contents. The
runtime shrank from 2653620 to 1097212 bytes after section collection.
The driver and both throw/rethrow libraries linked. The four relocation
checks with negative tests, 225-image audit, curl staging and 3168 hashes
passed. Manifest SHA256
feda1aa3d8ed51b68580019fb34ab3a7016fdcfe08e204ffa170550b4c4de975.

Modeled symbol and string page misses using core, provider and application
relocation requests and 32 cached 4 KiB pages fell from 5086 to 701 for
Writer, 4804 to 667 for Calc and 4617 to 583 for Draw. All 15 app/cache
pairs improved. The model excludes hash table reads, actual lookup scope,
code, data and OS competition. No measured RAM, disk or elapsed savings
yet. Run the 198 test and all workload and missing-provider checks under
Solaris before promotion, including locale, stream and exception paths.

### 203 — cluster relocation names after final definition indexing

Add --compact-names to the 202 staging recipe. Shortening internal
C++ names disrupted existing lookup locality in the initial experiment
(Writer's core stream went from 1425 to 7987 modeled misses at 32 pages).
Discarded the alias experiment. The selected pass preserves every name
and index, moving strings touched by relocation lookups ahead of other
strings while retaining relative order within each group. Only dynamic
string bytes and symbol name offsets may change.

All 30 modeled comparisons improved at 8, 32, 64, 128 and 256 pages.
At 32 pages Writer, Calc and Draw module probes changed from 497 to 153,
212 to 33 and 142 to 23. Corresponding core probes changed from 1425 to
1424, 1437 to 1419 and 1454 to 1434. These are separate symbol and name
table simulations, excluding code, data, OS activity and actual lookup
scope. No installed size reduction or measured Solaris paging result.

The four relocation checks and negative cases, program audit (225 images),
curl checks and 3168 hashes passed. Manifest SHA256
f5d323ee572e9e4cca8ec6a1a1c1ecdfd990cf8829676261bbad657f495641e7.

### 204 — place position-independent SPARC unwind tables in read-only mappings

Set SST251_READONLY_FRAMES=1 for the 201 engine link with
readonly-frames251.ld beside the Python script. Compare shared/*.so to
the raw 201 links, then use readonly/*.so as raw inputs through all
three layout passes and 203 staging. Keep -z text and --eh-frame-hdr.
Run `python3 check-readonly-frames251.py PROGRAM203 PROGRAM204` on
the two final program directories. Both earlier link sets reproduced.

The comparison verified the mapping and absence of dynamic relocation
targets in .eh_frame, resolved every search entry and compared unwind
records after normalizing function, personality slot and language-specific
data references to section offsets. The 201443 frame records matched.
Writable PT_LOAD memory lengths fell by 3029408 bytes for the shared core,
793008 for Writer, 822480 for Calc and 317116 for Draw. The new links
cost 4912 additional file bytes across the four images. No frame data
was deleted. Only one app and the core count toward a single-app run.
Writable mapping size does not establish swap reservations, resident
savings or disk activity. Measure each separately and exercise cleanup
and error paths in Solaris before promotion.

All four relocation comparisons with negative cases, 225-image audit,
curl staging checks and 3168 hashes passed. Manifest SHA256
3b90ccb6348bb71607d8976f3f6e48df1dcc038c9057cad598a6331b18b900f6.

### 205 — read-only exception tables across both desktop client groups

Repeat 199 and 200 with SST251_READONLY_FRAMES=1 and readonly-frames251.ld
beside shared-unwind251.py. Keep both control groups unmodified. Supply
the new standard and font directories to 204 staging. Run
`python3 check-readonly-frames251.py PROGRAM204 PROGRAM205 --clients`
and repeat without --clients on PROGRAM203 PROGRAM205 for the engines.

The 97 clients preserved 75227 frame records and all required, weak,
exported and dependency name sets. Total writable segment lengths fell
by 1860544 bytes and installed sizes by 36580 bytes. Only 27 clients
appeared in the 173 read trace, accounting for 354044 writable bytes.
None belong to the shared core's static dependency closure. Calc pulls
in two of them (formula engine and formula UI) totaling 17472 bytes of
mapping reduction. The UI has 48 actual Calc imports, so merely dropping
its dependency would break the application. No measured resident or
swap savings. The earlier four engine checks also passed.

225-image audit, relocation comparisons and negative cases, curl checks
and 3168 manifest hashes passed. Manifest SHA256
93c962f2bc855987a4ce0b769f6a95cb5a4efc4f2e977e64507849a3cd4caa95.

### 206 — defer Calc reference dialogs as a group

In an empty cross-build directory run calc-dialogs251.py with the module
57 dry-run commands file, SAX195 directory, DOC124 candidate libsclo.so.map,
formatter demand hint.o and shared 198 libstdc++.so.6. Use the new libsclo.so
with the other three raw 204 links through layout, demand and reuse.
Add --calc-dialogs PATH_TO_libsstscdialogs.so to 205 staging. Compare final
program directories with check-calc-dialogs251.py PROGRAM205 PROGRAM206.

The loader keeps the original view/slot checks before resolving the factory.
The first valid request loads the modeless provider relative to Calc and
retains it for outstanding objects. Missing module or entry throws a
DeploymentException. There is no alternate factory. The 41 provider
objects include statistics, pivot layout, formula wizard, conditional
formatting and filter dialogs. Keep common address writers and name
switching controls in Calc because other callers reference them.

Two independent builds matched. 48 direct formula UI imports fell to 24.
The remaining input helpers and range controls still need libforuilo.so.
No static client needs the new provider. Its sole export resolves through
the loader. 239 newly exposed Calc names had no duplicate definitions
and were all referenced by the provider. No lost export had packaged
consumers. Calc shrank 621800 file bytes and 11428 writable mapping bytes.
Non-PLT relocation count fell from 29807 to 28748. The optional provider
adds 718920 file bytes, so total package size increased 97120 bytes.
The 32-page Calc lookup model rose from 33 to 40 misses after placement.
Check time and paging before promotion.

All four relocation checks and negative cases, 226-image audit, curl
checks and 3169 manifest hashes passed. Manifest SHA256
2f6d35fe617086e505e6f5256232b65ac5b322297603e0dbdbc81f4cbd759820.
Pending Solaris checks include no provider during ordinary formula typing,
edit/save/reopen, first and repeat wizard, statistics, filter, solver,
pivot and named-range use, cross-view rejection and missing module/entry.

### 207 — remove the eager formula UI library

Set SST251_SPLIT_FORUI=1 in the 206 cross-build. Reapply all three
layout passes and add --split-forui to 206 staging. The source overlay
splits RefEdit and RefButton from argument widgets and FormEditData from
the wizard implementation. The engine gets range controls, edit state
and FormulaHelper. The existing modeless provider gets argument widgets,
the wizard, function page, parameter controls and structure page. Keep
the independent libforlo.so calculation engine. Remove the unused
libscuilo.so dependency only after checking its strong and weak imports.

Two builds reproduced both stripped libraries. Run check-calc-dialogs251.py
with PROGRAM205 PROGRAM206 and again with PROGRAM206 PROGRAM207. No
packaged ELF retains a dependency on libforuilo.so. Only the deferred
provider imports moved functions and Calc defines all of them. All prior
Calc exports remain. Static engine plus formula UI file bytes fell from
17064604 to 16948396, writable lengths from 489596 to 486496 and non-PLT
records from 29029 to 28777. The optional provider grew by 91024 bytes,
leaving 25184 fewer installed bytes overall. These are static comparisons.

Four relocation checks including negative cases, 225-image audit, curl
staging and 3168 hashes passed. Manifest SHA256
9fa3b80c77f914fa437e9031da3e0933d0b62da94fd1f2acfdf31adc93dabbb9.
The 206 Solaris checks remain pending. Include argument tips, nested
functions, range picking, matrix formulas and cancel/reopen after edits.

### 208 — demand-load the full language-tag parser

Run `bash tag251.sh --demand ABS_NEW ABS_RUNTIME198/libstdc++.so.6` from
the cross-build recipes. Supply the stripped ABS_NEW/libi18nlangtag.so
via --tag-demand on 207 staging. The original stripped tag control matched
the package base (3d5737ab61c6a42e0a3c816bfcc5407c4bad6bbff61b400f7f1632546905df4f).
The 8481-entry simple-code path remains intact. Resolve the typed API
before setting the database path. Null tag assignment no longer invokes
the parser. Successful loads stay resident for tag lifetime and database
teardown. The two optional import filters retain their live direct calls.

The shared helper including shared unwind and read-only frames shrank
from 144052 to 118672 bytes. Checked the final static dependency closure
of each application plus native UI. All three exclude liblangtag-lo.so.1
(129256 bytes) and still include libxml2.so.16 via other users.
Run python3 check-tag-demand251.py for the counting host resolver double.
Missing library, all 22 individually missing symbols, failed-load cleanup,
retry, reuse and teardown calls passed. These tests do not exercise the
real language parser or Solaris module loader.

The 225-image audit, relocation comparisons and negative cases, curl
staging and 3168 hashes passed. Manifest SHA256
1694124f70c8e9258263872ec9d3228e2f1e7819881805de4fa127f496b94e7c.
Trace blank documents, edit/save, compound and private-use tags, aliases,
invalid tags, missing parser, repeated parsing, import and exit in Solaris.
Static dependency removal alone cannot establish first use or RAM savings.

### 209 — compact RTL strings without per-allocation diagnostics

Use the original pipewake control for SST251_CONTROL. Reuse the saved
SAL dry-run commands via SST251_STRING_COMMANDS when replaying the same
cross-build. Run string-pages251.sh with SST251_STRING_STATS=1,
SST251_COMPACT_STRINGS=0 and SST251_READONLY_FRAMES=0 to reproduce the
208 pipewake library byte for byte. The uninstrumented build did not
match because the installed control still had sampling and reporting.
Repeat with 0, 1 and 1 respectively and pass the resulting candidate.so
to --compact-sal in the 208 stage. exercise251.sh exports PIPE251=1.
Only pipewake/libuno_sal.so.3 changed in the 3168-file manifest.

Both host string-pages-test251.cxx configurations passed with ASan and
UBSan including concurrent release, alignment, reuse and empty checks.
SPARC nm reported pool size 0x4e8 versus 0x4a8 and no usage counter.
The four-byte classes through 64 bytes cost 64 extra static bytes.
readelf showed the candidate's 24420-byte .eh_frame was read-only.
The binary grew 192 bytes. Needed libraries, exported names, strong and
weak imports matched. The 225-image audit, four relocation comparisons
and negative cases, curl checks and manifest verification passed.
Candidate SHA256 605739e6d6a3acd4fddb29c95788c6142db4bda8969626e75b2f39e72c231990.
Manifest SHA256 ff4b7ec7d4cd5868ae89e0b72de1944025ce9888fdec780af3ac59c38f3a89de.

Earlier 105/106 slot peaks were sampled lower bounds, not measurements
of this build or total live heap. Confirm the mapped SAL, heap span,
paging, CPU, string operations and document round trips under Solaris.

### 210 — remove duplicate startup instrumentation

Repeat 209 staging with the updated launchers. Exercise runs already
capture vmstat every five seconds for the whole run. The launcher now
skips its separate sleep, two log reads, process tail and vmstat/tee
pipeline when the parent owns sampling. Standalone diagnostics retain
startup.vmstat. Keep per-process watch251, profile, serial phase, UI,
save and error reporting. The exercise requires a live system sampler
and nonempty output. Copy only the requested blank document and none
for reopening.

Run python3 check-launch251.py TREE with the staged tree. The 209
control failed the single-sampler assertion. The 210 host Bash fixture
passed six launch cases, standalone diagnostics and simulated office and
system sampler failures. Stand-ins do not validate Solaris ksh job
handling, actual vmstat buffering, GUI behavior or target savings.
Repeat control and candidate workloads with identical instrumentation
before comparing paging. No guest or hardware measurements in this batch.

Four relocation checks and negative cases, 225-image audit, curl checks
and all 3168 hashes passed. Manifest SHA256
893279e666ab88f9618710eb372241697a77fccf2461e7dd30742a4b66308840.

### 211 — reduce Motif menu and label measurements

Use the C flags from native-gen251.sh with the 185 generated panel and
icon header and 99 focus includes. The original widget object matched
185 byte for byte. Replace native-label251.inc and native-menu251.inc,
recompile the widget, substitute its absolute path in the private native
object list and rerun the 205 font-group recipe with that list. Supply
the resulting shared/libvclplug_genlo.so via --motif-metrics on 210
staging. Verify the provider interface before indexing.

Skip disabled-caption layout when no insensitive non-separator exists.
Reuse measured widths and heights for the first 64 rows within a single
negotiation (256 transient bytes on SPARC). Further rows use their live
font and label metrics. Labels use additive core-font advances instead
of repeatedly measuring growing prefixes. Run python3 check-label-wrap251.py.
The sanitizer test compared 10000 synthetic single-byte strings including
newlines, blanks and negative advances. Wraps matched and width input
fell from 69695355 to 4725108 bytes. This does not measure X server or
guest CPU cost. Repeat actual CDE menu cycles, insensitive accelerators,
page-number traversal, wrapping and font changes during qualification.

The four relocation comparisons and negative cases, 225-image audit,
curl checks, host launcher fixtures and 3168 manifest checks passed.
Manifest SHA256 1bde84838800a24a0e335b99b9749ac1d960da03b7cc4fecb2f60b9b42031822.

### 212. SS2 document rendering checks and installer preparation

Run python3 ss2-16/compare-suite251.py REFERENCE CANDIDATE --check-render
from lo-replay. This adds exact RGB comparisons for settled document
regions after the full-frame report and saved document checks. The two
positions per app come from the 1152 by 900 GX captures of batch 173.
They cover the Writer text on both pages, Calc values and scrolled row
labels, and both Draw pages. The fixed shift on reopen follows the CDE
window placement observed in both runs. Review changes to placement,
fonts or colors against the whole frame before changing these references.
The probes exclude the blinking Writer caret and do not qualify the
surrounding controls or supersede the historical navigation checks.

Host replay of batches 173 and 180 matched all 17 probes in each.
Substituting the down capture for back failed in all three apps.
Full frames matched for 8 of 8 Calc, 5 of 10 Writer and 6 of 7 Draw
captures. These results apply only to the earlier QEMU runs.
The batch 211 ISO passed package-ufs251.py --iso verification for
3168 files including owner execute bits.

### 213 installation and 214 module lookup layout

The 211 installation passed qemu-img check and package-ufs251.py
--installed after extraction and again after a separate b disk -r
boot. The ordinary installation boot had no usable X framebuffer.
The first reconfiguration attempt exited at terminal focus. A fresh
child of the verified installation waited for focus, reached CDE and
reported /dev/fb pointing to cgsix0 and 8 planes at 8 bits per pixel.
Both preparatory boots used 64 MiB. The separate 16 MiB suite run
uses that installation without the following 214 changes.

For 214 add --module-probes to the 211 stage-integrated251.py command
with --compact-names and --definition-index. Group definitions visited
by each module's relocation stream in first probe order, retaining
unvisited symbols in their prior relative order. Preserve version
associations, bucket chain order, relocation targets and addends.
The inverse permutation must reproduce the string-packed image exactly.
Leave libsofficeapp.so unchanged. Its first trial improved the lookup
model but increased misses when also visiting relocation source symbols.

Host model with 8, 32, 64, 128 and 256 file pages covers own requests,
core followed by module requests, all requests including PLT, and
source plus local probes both with and without PLT. Requests are
deduplicated per stream. PLT order is a sensitivity check only. Of
75 comparisons, 67 improved and 8 tied. At 32 pages including source
symbols without PLT, Writer changed from 259 to 73, Calc from 106 to
60 and Draw remained at 49. These estimates exclude other mappings,
real loader scope and runtime call order. No guest saving established.

Only libswlo.so, libsclo.so and libsdlo.so changed against 211.
The 225-image dependency audit, curl staging, six launcher fixtures,
standalone diagnostics, failure propagation and 3168 manifest checks
passed. Manifest SHA256 a4197c3aa814b203d7ff4b9ecd8ae77a84148f20f40a44f20969dbb24d1a9946.

### Integrated 213 results on the 211 image

Solaris 2.5.1 QEMU SS2, 16 MiB total, 1152 by 900 GX 8-bit CDE,
4194304 B/s disk cap, private UFS overlay. Used the 165 workload with
profile reuse, phase marks and read tracing. Calc, Writer and Draw ran
sequentially with a separate process on reopen. The test guest stopped
and its disk passed qemu-img check. Physical qualification remains open.
Module ordering from 214 was absent.

Run suite-traffic251.py MAP VM --split-navigation, phase-cost251.py VM
--marked and compare-suite251.py REFERENCE173 VM --check-render. The
trace matched the disk counters. Each row spans first launch through
second exit and includes system activity during that interval. Swap
reads are included in total reads. Process CPU and faults stop at the
last sample and may miss part of teardown.

| App | Read MiB | Swap read MiB | Write MiB | Peak RSS KiB | CPU s | Major faults |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Calc | 744.82 | 187.03 | 133.62 | 9728 | 55.488 | 98876 |
| Writer | 673.86 | 170.93 | 114.83 | 9732 | 47.311 | 78089 |
| Draw | 720.03 | 197.47 | 137.69 | 9652 | 66.971 | 90308 |

Against 173, total reads fell from 2367.20 to 2138.70 MiB, swap reads
from 606.93 to 555.43 MiB and major faults from 299971 to 267273.
Sampled CPU rose from 168.456 to 169.770 s. Peak RSS increased for
all three. Opens, reopens and exits account for 653.85, 706.73 and
368.98 MiB respectively. The private C++ runtime accounted for 37.06
MiB versus 92.19 previously. This is a combined comparison with changed
sampling and file placement. Individual causes remain unisolated.

Draw save took 15.116 sampled CPU seconds versus 4.277 in 173. Between
samples 401 and 404, user CPU advanced 12.235 seconds in 14 guest
seconds including a 12-second sample gap. Save reads were 49087488
versus 48064512 bytes. Investigate the CPU burst independently of paging.

Saved ODS contains 21, formula A1*2 and value 42. Both ODT paragraphs
and all 24 ODG page texts passed. All 17 content probes matched.
Full-frame equality was 8/8 Calc, 3/10 Writer and 7/7 Draw. Writer
differences were confined to 2 by 16 caret rectangles. The historical
64-pixel navigation threshold was never reached in any direction.
Using visual-nav251.py with --settled, recurring final down/back frames
appeared at 2.542/2.038 s Calc, 0.513/1.018 s Writer and 2.534/2.032 s
Draw. These are sampled visual observations, not input readiness.

### 215 Private component indexes and relocation names

From ss2-16 use SST251_UFS_PREFIX=/export/home/lo37/ with
SST251_BY_SECTION=1 SST251_CUMULATIVE=1 and read-reuse251.py VM MAP TREE
on the stopped 213 workload. Sum rows ending in reopen-exit separately
for each app. The .text rows cover 669.06 MiB read, 61.66 MiB distinct
within those app intervals and 607.41 MiB repeated. The core accounts
for 233.02 MiB of repeated code reads. This counts filesystem read-ahead,
not actual executions. Of the 117 component indexes changed below, 28
libraries had reads in 213. Their hash, symbol and name tables accounted
for 2.37, 5.25 and 11.83 MiB. These are observed costs, not savings.

Add --component-index to the 214 stage command. Run
python3 check-components251.py CONTROL214 INSTALL215 from media251.
The private component pass uses the existing definition-index rules
on lib*lo.so and split libsst*.so components outside the earlier passes.
117 indexes bypassed 32165 import-only entries. Verified exact changed
file set, chain order, non-index bytes, idempotence and rejection of
corrupted buckets, links and symbol attributes. Unused providers remain
on disk until requested. No new loading or registration step is involved.

Four private images also group remaining source names in relocation
order after common lookup names. These are the core, ICU i18n, Motif
plugin and Cairo. Only name offsets and string bytes changed. Modeled
separate app probes and local source plus chain visits with and without
PLT at 8, 32, 64, 128 and 256 pages. No increase across the 100 modeled
comparisons. The 225-image audit, curl staging, launcher fixtures and
3168 manifest entries passed. Two fresh stages reproduced manifest
SHA256 9bebaecf36d0f15ac3a60642f5b7a142353d03b77e1d04f8f0511af8033ca365.
Guest measurements and optional component first-use checks remain open.

### 216 Core text placement by shared execution phases

The 213 core text span matched the raw 204 read-only-frame link
byte for byte. Its map covered 74966 text inputs. Intersecting each
read with those ranges attributed 263402172 bytes across the three
workloads, including read-ahead. The document model sfxbasemodel.o
accounted for 5075828 bytes and motif-builder251.o for 4505784.
Use executed blocks rather than these disk ranges to drive placement.

Inside the cross workspace run the following in an empty directory.
Use the original 204 replay, SAX195 ordering, NSS149 core version map,
169 all-phases.tsv from the 69 block trace, and the shared 198 runtime.

    python3 "$media/phase-link251.py" "$base204" "$sax195/order.ld" \
        "$nss149/candidate/libsofficeapp.so.map" "$ui169/all-phases.tsv" \
        "$shared198/libstdc++.so.6"

Keep the 207 raw modules and replace only the raw core with the resulting
candidate/libsofficeapp.so. Run lookup-layout251.py, lookup-demand251.py,
lookup-reuse251.py in sequence then stage as in 215. The stripped control
must match 204. Two candidate links reproduced the same stripped core.

Ordering by coverage count alone made several navigation phases worse.
The selected order groups equal phase masks and picks the closest
remaining mask by number of differing bits. Original address breaks
ties within each group. 20345 input selectors cover 1522 masks.
The function name and length inventory matched across links. For 26048
unique profiled names, summed 4 KiB entry-page counts fell from 14208
to 11917 and complete function spans from 15137 to 12790. All 31
phases improved under both models. These sums count a page separately
in each phase. The same profile drove placement and scoring, so these
are in-sample estimates. Actual RAM, paging and latency remain untested.

Only the installed core changed from 215. The four relocation checks
and negative cases, 225-image audit, curl staging, launcher fixtures
and 3168 manifest checks passed. Manifest SHA256
d4919c934d380c4b494bb5742bfd6b26deded541a636f20122d4af56fc64401a.

### 217 Application text placement

Use the 69 tags52 and the three NAME.69.matched traces in a profile
directory with unstripped NAME files for libswlo.so, libsclo.so and
libsdlo.so. block-order251.py verifies the text offset, length and digest.
The Writer web93, Calc paint94 and Draw layout91 control links matched.
Restrict each module mask to the intervals for its application. Reused
virtual addresses otherwise assign a few function entries to the wrong
process. Use the 207 Calc input directory with split formula UI.

In empty cross-build scratch run

    python3 "$media/phase-modules251.py" "$profiles" "$view139" "$calc207" \
        "$slides144/images" "$doc124" "$sax195" "$formatter/demand/hint.o" \
        "$shared198/libstdc++.so.6" "$engine204"

The stripped controls must reproduce the original input modules.
Combine raw/ with the 216 raw core and repeat the 216 lookup and stage
steps. Two independent relinks produced byte-identical module outputs.
Only the three module files differed in the staged tree from 216.

| Module | Phase intervals | Unique functions | Entry pages before / after | Full spans before / after |
| --- | ---: | ---: | ---: | ---: |
| Writer | 12 | 5256 | 3576 / 3133 | 4366 / 3837 |
| Calc | 10 | 4692 | 2271 / 1817 | 2642 / 2117 |
| Draw | 9 | 2723 | 1274 / 1079 | 1467 / 1254 |

Every interval improved under both in-sample models. These sums count
the same page again in each phase and exclude unprofiled functions.
Actual reads, peak RSS, CPU and paging remain unmeasured for this build.
All four relocation comparisons and negative cases, 225-image audit,
curl checks, launcher fixtures and 3168 manifest checks passed.
Manifest SHA256 2e042e8dccc7b914e503e356b924a01c220cbf17c4abfbf04146db96c5b23090.

### 218 Combined SS2 run on the 217 image

The 217 ISO and stopped UFS installation passed all 3168 inventory
checks. Installation used a private 64 MiB b disk -r boot. X reported
8 planes. The test used a new child overlay at 16 MiB and 4194304 B/s.
Repeat the 213 measurements with 213 as full-frame reference and 173
as the fixed document probe reference. UFS layout changed. QEMU closed
after all three applications and the image check passed.

| App | Read MiB | Swap read MiB | Write MiB | Peak RSS KiB | CPU s | Major faults |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Calc | 721.23 | 183.26 | 130.79 | 9596 | 53.217 | 95206 |
| Writer | 666.09 | 170.57 | 115.94 | 9716 | 53.470 | 90048 |
| Draw | 709.12 | 196.69 | 138.44 | 9608 | 56.825 | 95367 |

Total reads fell from 2138.70 to 2096.45 MiB and swap reads from
555.43 to 550.52 MiB. Repeating the 215 section analysis, .text reads
fell from 669.06 to 640.82 MiB and repeated .text reads from 607.41 to
581.85 MiB. Of the latter, core repeats fell from 233.02 to 217.02 MiB
and module repeats from 73.95 to 66.54 MiB. Reads include read-ahead.
This combined comparison cannot isolate any individual change.

Sampled CPU fell from 169.770 to 163.512 seconds. Major faults increased
from 267273 to 280621. Without the two exit intervals per app, Writer CPU
fell from 46.162 to 45.519 seconds and faults from 75067 to 74201.
Exit sampling coverage varies. Draw save measured 4.151 seconds after
15.116 in 213 and 4.277 in 173. The cause of the spike remains unknown.

All three saved files, reopening checks and 17 content probes passed.
Full-frame matches were 8/8 Calc, 5/10 Writer and 6/7 Draw. Remaining
differences were confined to caret-sized regions. No historical navigation
reference met tolerance. First recurring exact settled down/back samples
in seconds were 2.543/2.030 Calc, 1.024/1.527 Writer, 2.044/2.029 Draw.
Writer Page Down rose from 0.513 seconds and 1.44 MiB to 1.024 seconds
and 6.00 MiB across its marked interval. The first half-second capture
was unchanged. Recheck navigation and paging before accepting this
layout as a usability improvement. Physical hardware remains untested.

### 219 Verification context lifetime experiment

In 218 the three open phases read libxmlsecurity.so and libxsec_xmlsec.so
even for the blank Calc and Writer workloads. Reads alone cannot identify
a service caller. ImplVerifySignatures initializes the security context
before its existing unsigned-package return. The opt-in trial moves
the upstream storage probe and that return ahead of manager construction.
It does not change the signature formats, PDF handling, verifier calls,
trust rules or linked dependencies. A supplied stream or an OOXML storage
still reaches initialization. If probing throws, initialize as before so
an initialization failure retains priority, otherwise rethrow. An unsigned
package that takes the existing early return no longer requests a context
and therefore cannot report an error from an unused context.

Use the signature-service251.sh dry-run recipe with Library_xmlsecurity
and /src/xmlsecurity/source/component/documentdigitalsignatures.cxx.
In fresh cross-build scratch run

    python3 "$media/check-verify-context251.py" /src/xmlsecurity/source/component/documentdigitalsignatures.cxx
    python3 "$media/verify-context251.py" "$commands" "$shared198/libstdc++.so.6" "$eh205/standard/shared"

The control reproduced both the original SPARC object and 205 client.
The first trial exposed a simultaneous storage and context failure ordering
difference. With the revised exception path the original and candidate
each passed 64 counted host dispatch cases. The stripped library grew
300 bytes. Add --verify-context pointing to this control/candidate pair
to 217 staging. Only libxmlsecurity.so changed. The dependency audit,
curl staging, launcher diagnostics and 3168 manifest checks passed.
Manifest SHA256 05f4126992c21219333af9728e17843aaca1e5a51187e0cb1d33495174c37fe1.

The tests use doubles. Keep this experimental until real unsigned, signed,
malformed and encrypted ODF, macro signatures, OOXML, PDF, absent service
and repeated verification cases agree with the control. No measured
reduction in startup, RAM or paging is established by this build.

### 220 — reject first-touch string placement on the 217 images

Run `python3 lookup-study251.py INSTALL/tree/libreoffice/program` from
lo-replay/media251 on the stage used in 218. The host study repacks
strings in memory using the existing ELF checks. It models both relocation
sections in core then application lookup scope, with 16 through 256
4 KiB LRU pages. The current results reproduced the original page walker.

At 128 pages, the current Writer/Calc/Draw miss counts were 4432/4762/4312.
Ordering by first visit in Writer then Calc then Draw gave 4076/4614/4535.
Interleaving visits gave 5443/4797/3811. Keeping the core untouched gave
4302/4546/4318. All three alternatives regress at least one application.
Keep the current layout. The model excludes OS activity, code, data and
actual runtime binding order. No guest run or measured saving in this step.

### 221 — omit repeated filter and type defaults on fresh set replacements

Repeat 217 staging with --filter-defaults, then run from media251

    python3 check-filter-defaults251.py "$control/tree" "$candidate/tree"

XcuParser's OPERATION_REPLACE clones the set template. Only elide plain
values matching explicit non-nillable schema defaults on those replacements.
Keep merge operations, duplicate properties, localized values, explicit
separators and property attributes intact. Preserve original XML bytes
outside the deleted spans. Any additional root XCD schema layer for these
two components requires review.

Host comparison expanded the template values for 428 replacement entries.
Only nine XCD files differed across 3168 manifest entries. Removed 417
properties (21725 bytes). The 225-image dependency audit, relocation,
curl staging, launcher harness and manifest checks passed. Manifest SHA256
7f3eb5c337f21333101c2b97e9ae7ee889a4590802d93bafc0be7ceb47fb4da1.

Keep opt-in until integrated Solaris checks exercise file detection, filter
enumeration, profile overrides and round trips. Host XML equivalence does
not measure runtime allocation, disk reads, CPU or paging.

### 222 — restore extension-free backup policy in integrated staging

All integrated stages now require --extension-config pointing to the
target build's config_host/config_extensions.h. Supply the same generated
header to both sides of future comparisons. This applies the package.sh
policy to the private copy of sofficerc even when the base predates it.
For 222 repeat 221 with that header. Its SHA256 was
41b9a31403a6a44f6741da6150a3d1753485ee4c3049b690308a87f7bf81b1d9
with HAVE_FEATURE_EXTENSIONS 0. Only SecureUserConfigExtensions changed
from true to false. Regular profile backup, compression and two copies
remain configured. The base remained byte-identical to the 221 control.

Host checks covered enabled, disabled, already applied, duplicate, unknown
and missing settings. Only libreoffice/program/sofficerc differed in 3168
manifest entries. All hashes, relocation and program audits, curl and
launcher checks passed. Manifest SHA256
acd741fb1202567d3bb224f36bee250a6eca48dc2504217d45cb8370dfcdf9ac.

The 218 cumulative UFS trace shows 4259840 bytes for libdeployment.so
across the six exits. No reads attributed to that file through save or
between first exit and reopen. This includes read-ahead and does not
prove service activation or savings. Check regular backup and recovery,
deployment reads, shutdown paging and reopen in the next combined run.

### 223 — concentrate short string reuse by occupied bytes

Repeat 209 with SST251_STRING_BANDS=0 for a byte-identical control and
1 for the new allocator. Use the candidate with --compact-sal in 222.
The four lists per size class track 1024-byte bands within each 4080-byte
chunk. Counting live bytes in the existing 16-bit field permits a shift
to select the band. Allocation may check two more heads. More frequent
list transitions may cost CPU or dirty other pages.

Compile string-pages-test251.cxx with clang++ -std=c++17 -O1 -g -pthread
-fsanitize=address,undefined -fno-sanitize-recover=all -DSST251_COMPACT_STRINGS.
Run all four combinations of defining SST251_STRING_BANDS and
SST251_STRING_STATS or leaving each undefined. Host sanitizer runs passed
including directory growth, concurrent release and empty-list checks.
After draining sparse chunks in a constructed workload the controls held
44 chunks and candidates 32 at each of 16, 32, 64 and 128 bytes per slot.
This is 48960 fewer bytes held by the pool per case. libc may retain
released chunks. Application RSS, paging and speed remain unmeasured.

SPARC size text fell from 445168 to 445032 and data grew from 7176 to
7368 with unchanged BSS. Only pipewake/libuno_sal.so.3 changed against
222. The dependency and relocation audits, curl and launcher harnesses
and 3168 hashes passed. Manifest SHA256
4e0472efece57f8ee48615d36b33c53cd3033384af2c73624674eb2e93db91be.
Confirm mapped SAL and measure the edit, save, exit and reopen phases
in the combined guest run before deciding on adoption.

### 224 — reuse loader-resolved absolute words in private tables

Repeat 216 and 217 with the 134 initializer compilation, first unchanged
then adding -DSST251_REPEAT_WORDS to relative-runs251.c for all four
links. Keep each 216/217 ordering file. All four stripped controls matched
the previous raw inputs byte for byte. Run the same lookup passes and 223
assembly with --relative-runs. The SST2 descriptor selects the new encoding
at packaging time. SST1 retains its original addend format.

For aligned, initially zero, non-exported .data.rel.ro words only, retain
the lowest address R_SPARC_32 per symbol index, addend and 64 KiB region.
A high-bit marker encodes the backward byte distance to this word. Reject
relative addends using that bit. At initialization copy the value resolved
by ld.so, including weak references. Never chain copies. Other relocation
types, GOT, constructors, exported objects and PLT remain with the loader.
This assumes private words are not accessed before the DSO initializer.

| Library | 223 dynamic records | 224 dynamic records | Copies |
| --- | ---: | ---: | ---: |
| Core | 97087 | 55420 | 41667 |
| Writer | 38007 | 19162 | 18845 |
| Calc | 28777 | 13475 | 15302 |
| Draw | 20749 | 9039 | 11710 |

The four libraries together skip 1050288 additional bytes of loader
records. Each process typically uses the core and one application.
Packing preserves file extent and still writes each destination.

On a private copy of each combined lookup directory run the stage function
from relative-runs251.py on the four libraries. Run the following for
both the 217/223 control pair and the 224 candidate pair.

    python3 check-relative-runs251.py "$combined" "$packed" "$install/tree/libreoffice/program"

Host C comparisons passed at three biases with simulated symbol values,
including zero weak resolutions. All 87524 copies had an identical
symbol index and addend in a retained source. Corruptions including
a self-copy were rejected. Final program checks compared text, init,
table bytes, initial data and relocation identities after renumbering.
Only the four suite libraries changed. The 225-image audit, curl checks,
launcher harness and 3168 hashes passed. Manifest SHA256
1788b3342248ae188e02d167a6d924b706ed9a0435467823a152c95be1688528.

Experimental until actual Solaris initialization, document operations,
repeated loading and exit succeed. Measure reads, CPU and paging under
the 16 MiB limit before attributing any net benefit.

### 225 — separate loader and initializer table accesses

Use 224 raw stripped controls with matching GNU ld maps. For each
library run the following commands in media251, relinking with the
new section ordering file before compare and verify.

    python3 loader-pages251.py prepare "$control" "$map" "$text_order" "$new_order"
    python3 loader-pages251.py compare "$control" "$candidate"
    python3 loader-pages251.py verify "$control" "$candidate" "$map" "$new_map"

The text order remains unchanged. Selecting just the sections containing
loader targets increased Draw from 42 to 44 pages. Grouping exported
objects first still gave 44. The selected order groups exports, then
sections with symbol/addend pairs seen at most three times, then the
remaining symbolic references. Rebuild lookup placement and stage as
in 224. The columns count distinct 4 KiB .data.rel.ro target pages.
Shared means both ld.so and the private initializer write the page.

| Image | Loader before / after | Shared before / after | Union both builds | Loader records before / after |
| --- | ---: | ---: | ---: | ---: |
| Core | 292 / 228 | 292 / 200 | 464 | 29087 / 28910 |
| Writer | 81 / 64 | 81 / 57 | 101 | 9818 / 9875 |
| Calc | 61 / 53 | 61 / 49 | 84 | 5575 / 5485 |
| Draw | 42 / 41 | 42 / 38 | 69 | 4763 / 4482 |

Writer adds 57 loader records. The shared core removes 177. There is
no reduction in total touched table pages. Check startup, document
operations and paging for regressions due to changed data locality.

The raw comparison matched input bytes, dynamic symbols and relocation
identities after translating addresses to object, section and offset.
Boundary addresses can also refer one past an array. For example, the
objserv.o SfxObjectShell argument relocation at 0x7ec targets 0x7fc
plus 0x378, the input section end 0xb74. Changed text words were limited
to sethi and xor immediate fields. This does not prove runtime behavior.

The 224 native C checks passed on all four packed images and their final
staged equivalents, including 88015 loader copies. The program audit,
curl staging, launcher harness and 3168 hashes passed. Manifest SHA256
a037f22dbf806e3b3de541379f3fe86a72ff97d923ae2d6a54a69440f6193ee4.
No new guest or hardware measurements.

### 226 — combined 221–225 SS2 run against 218

Installed the 225 tree on a private Solaris 2.5.1 CDE overlay at 64 MiB,
verified root depth 8 and 3168 installed files, then halted the installer.
Repeated 218 at 16 MiB total, 4194304 bytes/s disk cap and 1152 by 900 GX.
The 219 signature experiment was absent. Both QEMU guests stopped and
disk checks passed. Removed this run's temporary ISO and two overlays
after capturing the extent map, traces, measurements and screenshots.
Physical SPARC remains untested.

| App | Read MiB | Swap read MiB | Write MiB | Peak RSS KiB | CPU s | Major faults |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Calc | 717.00 | 186.04 | 128.52 | 9764 | 51.903 | 94559 |
| Writer | 649.67 | 166.29 | 110.02 | 9560 | 50.309 | 87508 |
| Draw | 683.64 | 190.55 | 131.59 | 9808 | 55.230 | 93438 |

The completed suite-traffic251.py intervals include system activity and
swap. The early live sample for Calc open was incomplete. Use 237307904
bytes for Calc open and the closed interval totals below.

| Interval | 218 reads MiB | 226 reads MiB |
| --- | ---: | ---: |
| Open | 634.99 | 648.53 |
| Edit | 166.83 | 168.98 |
| Home / down / back | 75.40 | 76.39 |
| Save | 159.15 | 159.33 |
| Reopen | 691.06 | 693.53 |
| Exit | 366.96 | 302.30 |
| Between | 2.07 | 1.25 |
| Total | 2096.45 | 2050.31 |

Swap reads fell from 550.52 to 542.88 MiB. Excluding exits, swap rose
from 413.93 to 421.58 MiB, sampled CPU from 140.864 to 141.028 s and
major faults from 229693 to 233890. Exit coverage varies. Treat the
overall reduction as shutdown-dominated. No demonstrated interactive
improvement. Repeat 215 section accounting on the final reopen-exit
rows. No reads attributed to libdeployment.so, libloglo.so or
libucpexpand1lo.so. This does not prove service absence or backup recovery.
.rela.dyn reads fell from 37.78 to 31.13 MiB and .dynstr from 177.93
to 172.69 MiB, including read-ahead. Cannot separate individual changes.

All saved document and reopen checks and 17 content probes passed.
Full-frame agreement against 218 was Calc 8/8, Writer 7/10 and Draw 6/7.
Differences were limited to two-pixel-wide caret regions. Historical
navigation references did not establish latency. Using visual-nav251.py
--settled, first recurring final frames down/back were 2.572/2.045 s
Calc, 1.022/0.508 s Writer and 2.046/2.037 s Draw. Writer down visibly
showed the second page. These small documents still incur heavy paging.

### 227 — avoid discarded spelling work at Calc cell commit

In the 226 cumulative UFS trace the first numeric edit read test251.aff,
test251.dic and libspelllo.so. Through formula commit the spell library
accounted for 687104 bytes including read-ahead. The trace cannot tell
whether interactive typing, a timer or final validation triggered the
first use. EnterHandler2 completed online spelling before ignoring formula
errors and suppressing errors for values recognized by the cell formatter.

Generate formula-inputhdl251.cxx with formula-demand251.py in the 66
overlay with SST251_CELL_SPELLING unset for the control and set to 1
for the candidate. Compile both with the inputhdl command from
formula-demand251.sh. Repeat the 206 Calc dialog visibility adjustment
and substitute the resulting object in both the object list and the
225 section ordering file. The original generated source, object and
stripped control matched. The new raw link adds 320 text bytes with
unchanged data and BSS. Repeat 225 lookup passes and staging.

Only skip the final pass for unchanged or discarded input, formula mode,
or nonempty ASCII digits confirmed by the existing number formatter.
Keep the ordinary post-check for other numeric formats. Turning off the
editor's online flag stops the timer and clears wrong lists. StartTable
applies current spelling settings on subsequent edits. No profile changes.

Run python3 check-calc-spelling251.py CONTROL.cxx CANDIDATE.cxx on
the generated input handlers. ASan and UBSan passed 896 combinations
of the extracted commit blocks with mock formatting and spell results,
including missing patterns and follow-up text input with reapplied flags.
This does not exercise actual timer delivery or the real StartTable.
Only libsclo.so changed across 3168 hashes. Relocation and dependency
audits, curl and launcher harnesses passed. Manifest SHA256
bd42e8e9db649ce68553d388242e1466429e32545f0db7f8696b8ffd553b0886.

Keep opt-in for combined guest checks. Compare immediate and paused
numeric entry, formula input, text-formatted digits, mixed text, spelling
on and off, misspelling marks on the next edit, dictionary first use and
reuse, and save/reopen. No measured CPU, paging or RAM saving yet.

### 228 — defer Calc online spelling until editable text needs it

Repeat 227 with SST251_CELL_SPELLING=1 and SST251_LIVE_SPELLING=1.
Without the second switch the generated control and stripped Calc
library matched 227 byte for byte. The raw link grew by 712 text bytes
with unchanged data and BSS. Only libsclo.so changed across 3168 hashes.
Program, relocation, launcher and curl staging checks passed. Manifest
SHA256 a404cbed4d27c785528eef122b28a9c4177197bf5c44015e3de70fd296b5f09b.

StartTable previously set ONLINESPELLING and requested the speller
before filling the editor. ImpEditEngine::SetControlWord stops its
online timer on a spelling flag transition and creates wrong lists
when spelling becomes active. Keep the flag off during initial fill.
Reevaluate on existing cell edits, formula mode updates, preference
changes and changed input before commit. Preserve language and hyphenation
setup. The gate checks the cell formatter for plain digits and treats
multiline text separately. Repeated digit formatting costs CPU and
requires measurement.

Run check-calc-spelling251.py against the original 66 generated source
and each of the 227 and 228 variants. Both sanitizer runs passed 896
commit decisions plus follow-up edits. The additional mock sequence
requested no speller for empty, 2, 21 or =A1*2, acquired it for 21a,
and made no additional request for 21ab. It also exercised transitions
back to formulas, preference changes, formatter rejection, multiline
input and text changed before commit. The mock formatter must return
false for corrected text, otherwise the existing numeric exclusion
correctly discards the mock spelling error.

These checks exercise extracted decision code. The 227 guest matrix
remains pending, including actual timer delivery, reading a dictionary
after a pause, typing latency, missing provider handling and text edits
after cancellation. Other spelling callers can still load dictionaries.

### 229 — direct internal calls in the private graphics libraries

In an empty cross-build directory run bash /path/to/cairo251/local-calls.sh
with the 197 archive and Cairo inputs. Repeat 228 staging with
--graphics-calls DIR pointing to its control and local directories.
Use python3 cairo251/local-calls.py DIR CONTROL_PROGRAM to repeat the
pre-install checks. Only the following four images changed and all
four installed candidates matched their respective stripped relinks.

| Private provider | PLT entries removed | SPARC call sites | File bytes removed |
| --- | ---: | ---: | ---: |
| Fontconfig and FreeType | 465 | 2634 | 15272 |
| Pixman | 68 | 252 | 816 |
| XRender | 4 | 50 | 96 |
| Little CMS | 251 | 2814 | 6032 |

The original links matched the active package byte for byte. The
candidate adds -Bsymbolic-functions only to these links. Require the
same symbol names, types, sizes, bindings, visibility, section indices,
SONAME, imports and dependencies. Each local target has one provider in
the program inventory. Decode the SPARC call displacements against the
original PLT and require matching destinations in the relink. Seven
Fontconfig function addresses moved from symbolic GOT relocations to
relative ones. A duplicate provider count and a changed call displacement
were each rejected for all four images. This private configuration
assumes no external interposition on internal calls. Leave ICU unchanged
because several of its functions have multiple packaged definitions.

The 225-image audit, curl and launcher harnesses, relocation checks and
3168 hashes passed. Manifest SHA256
630b4bd6052beb81b841886d0d323a6041d2e666f8c36ef1b8da8cff0f29cf8d.

Run 226 attributed 34588672 bytes to the shared Fontconfig/FreeType
file, 10489856 to Pixman, 1016832 to XRender and none to Little CMS.
These are whole-file interval totals including read-ahead. The counts
of call sites are static. Check rendering, paging, CPU, scrolling and
actual font use together in the next guest batch. No measured saving
in memory or execution time yet.

## 230–231 Read-only constant placement

Use phase-constants251.py prepare with the GNU link map, run 69
31-phase function masks, existing linker script and output script.
Use the 225 inputs except for Calc (228). Relink with the new script
and run compare on the original and reordered unstripped images and
the generated .masks file. Keep pooled strings and literal pools out
of the named section order. Use prepare-suffix for Calc in 231.
The initial ordering added one loader page in Calc. Sorting equal
ranks by suffix restored the original 53 loader and 50 shared pages.
All four loader profiles now match 228. The selected Calc relink
reproduced byte for byte. Across the four images 38,857 identifiable
constants matched byte for byte.

| Image | Profiled constants | Unique pages | Sum over phases |
| --- | ---: | ---: | ---: |
| Core | 4199 | 205 → 162 | 3589 → 2791 |
| Writer | 3315 | 79 → 71 | 811 → 739 |
| Calc | 2711 | 73 → 61 | 519 → 419 |
| Draw | 1739 | 43 → 37 | 358 → 289 |

No individual modeled phase grew. These counts describe references
inferred from code placement and relocations. They cannot establish
resident memory, paging or runtime savings.

Repeat 229 staging with the four reordered libraries. All 3168 files
verified, as did mixed and repeated staging, launcher checks and
host initializer checks at three load biases including corrupt inputs.
Manifest SHA256 for 231 is
81ce1b40ebfc6cfa8db48aa49a8d50c2f4a6dd0b22458be0532422b964a122e4.
Guest and hardware measurements remain pending.

## 232 Integrated SS2 run after 231

Repeat 226 with 231 media (4d15248a7). Verified all 3168 installed
files after the 64 MiB installation halted. The separate Solaris
2.5.1 QEMU SS2 measurement used 16 MiB, 8-bit X, 4 MiB/s disk cap
and one application at a time. Use suite-traffic251.py with
--split-navigation, phase-cost251.py with --marked and
compare-suite251.py with --check-render against 226.

| App | Guest reads MiB | CPU seconds | Major faults | Peak process RSS KiB |
| --- | ---: | ---: | ---: | ---: |
| Calc | 717.00 → 669.61 | 51.903 → 48.631 | 94559 → 89497 | 9764 → 9940 |
| Writer | 649.67 → 628.43 | 50.309 → 47.773 | 87508 → 85145 | 9560 → 9888 |
| Draw | 683.64 → 675.12 | 55.230 → 54.000 | 93438 → 92062 | 9808 → 9700 |

Guest reads fell from 2050.31 to 1973.16 MiB including swap
542.88 → 523.09 and core 508.18 → 490.80. Excluding exit and
between-process gaps, reads fell from 1746.76 to 1674.82 MiB.
Down navigation improved from 21.00 to 13.71 MiB while back rose
13.95 → 14.53. Initial opens and reopens still cost 1303.41 MiB
including the gaps. At the configured cap even the smallest initial
open (Writer, 183.24 MiB) requires over 45 seconds of reads.

All 17 content probes passed. Formula and values, Writer paragraphs
and 24 Draw paragraphs survived save and reopen. All eight Calc and
seven Draw frames matched 226 exactly. Six of ten Writer frames
matched exactly. Home, save, reopen and end each differed only in
one 2×16 rectangle consistent with a blinking caret. RGB inversion
matched within two levels on home and save and exactly on the rest.

One paired observation cannot isolate individual changes or establish
repeatability. Paging remains severe, two peak RSS values increased
and interactive usability remains unproven. Hardware checks pending.

## 233 Within-launch package reuse in 226 and 232

Run the following from lo-replay/ss2-16 on both completed traces.

    python3 startup-reuse251.py "$map" "$vm"
    python3 startup-reuse251.py "$map" "$vm" --per-launch
    python3 suite-files251.py "$map" "$vm"

Reset seen offsets separately for each app and each open or reopen
interval. Reopen includes End navigation per suite-traffic251.py.
Count a sector by full installed path and 512-byte file offset.
Exclude swap, metadata gaps and files outside the suite prefix.
Run 232 matched every nonzero package path's open plus reopen byte
total in suite-files251.py. Both reports reproduced across runs of
the analysis. A synthetic sector read twice in each of six intervals
gave 6144 bytes, 3072 repeated, 512 unique and 512 common to all six.

| Package reads in MiB | 226 | 232 |
| --- | ---: | ---: |
| Total | 843.979 | 824.895 |
| First per sector per launch | 183.666 | 183.201 |
| Repeated within launch | 660.313 | 641.693 |
| Distinct across six intervals | 46.152 | 46.036 |
| Common to all six | 22.093 | 21.898 |

The shared core accounted for 317448192 repeated bytes in 232.
One core sector was read 23 times within a single interval. Draw
reopen repeats increased from 125409280 to 126070784 bytes. Nearly
all of the aggregate package improvement came from fewer repeats.
Reads include speculative UFS read-ahead. Neither the 21.898 MiB
intersection nor the 29–32 MiB per-launch distinct file traffic
establishes a minimum RAM requirement or an initialization count.

## 234 Shared path settings and load defaults

In the 231 cross environment run from media251

    python3 check-path-storage251.py /src
    SST251_PATH_STORAGE=1 SST251_OBJECTS_ONLY=1 SST251_FUNCTION_SECTIONS=1 bash shared-size251.sh

Replace the three matching object suffixes in both 231 core inputs
and order.ld with their new absolute paths. Keep pathoptions at -O2
and the framework pair at -Os. Repeat the 224 core link and 231
staging with the new core only. A private unused template anchor keeps
the original weak exports available to the linker. Check the anchor
itself is absent from nm on the linked unstripped core. Compare sorted
dynamic symbol names and types, imports and ordered DT_NEEDED entries.
All 17517 exports matched, imports and dependencies unchanged. A second
link from the recipe reproduced the same raw library SHA256
f7e7e79c747a5385997534edd4d0af11b61a725e659201b596ce27c09aeae4c7.

The path service retains one name per four handles alongside the
property helper. The options client drops a temporary hash table,
an enum hash table and a four-name set. LoadEnv skips default UI
handler construction only when both descriptor keys exist. Hidden
mode and update and macro policy are unchanged. Host fixtures exercised
4225 mappings and notification ID lists, plus four descriptor cases.
They do not drive live UNO listeners. Test custom paths, changes,
read-only overrides and missing-file dialogs in the next guest batch.

Only libsofficeapp.so changed, 57468664 → 57461560 bytes installed.
All 3168 checksums, launcher controls, curl staging, relocation checks,
three load biases and corruption cases passed. Manifest SHA256
295dc9c20a7496a23edd0d95d44ff967491cb5db45ecf07980167715f7e45567.
No runtime saving measured yet.

## 235 Bounded officecfg parent cache

Repeat 234 with SST251_ACCESS_CACHE=1 as well. Substitute all four
objects in the 231 input list and ordering file. The added unit is
comphelper/source/misc/configuration. The resulting stripped core
SHA256 is c33ab728c71f4d1de580d30d5cf0d4614916441a722bf3a475d6b2e431ee9b0d.
Compare dynamic exports, imports and ordered dependencies with 231.
All 17517 exports matched and neither template anchor survived GC.
Imports and dependencies matched. The installed core grows by 24
bytes over 234. Its parents symbol occupies 148 bytes of BSS in
nm -S -C core, excluding names and referenced UNO objects.

    c++ -std=c++20 -Wall -Wextra -Werror -fsanitize=address,undefined check-access-cache251.cxx -o "$trial/cache-test"
    "$trial/cache-test"

The host fixture checks resolution against an independent recency
list, live objects after eviction, failed resolution with a full
cache, edits, empty parent paths and final destruction. The 1, 16
and 256 entry variants required 9946, 1816 and 74 successful parent
resolutions respectively in 20000 reads each. Synthetic traffic
cannot select the optimal size. The 16-entry candidate bounds strong
references, compares views directly on hits and releases evicted
parents outside the wrapper mutex. The leaf is always queried.
The localized and write paths are unchanged.

Repeat 231 staging with this core. All 3168 checksums, curl staging,
launcher controls, relocation and corruption checks at three load
biases passed. Manifest SHA256
bfa4921feb50cdc9d4663c773c2e1a04f861a45a711ea4fdc0c6782069f075d4.
Check live overrides, locale, listener lifetime and repeated reads
after eviction in the next combined guest run. No guest RAM, CPU
or paging improvement established by these host results.

## 236 Lazy call lookup order

For 232 use SST251_BY_SECTION=1 and SST251_UFS_PREFIX=/export/home/lo37/
with read-reuse251.py on the 231 installed tree. Summing just the
six open and reopen markers (excluding End), the core saw 174399 KiB
of text, 76829 KiB of dynamic strings and 65412 KiB of read-only data.
Distinct dynamic string ranges summed per marker were 6271 KiB.
This includes read-ahead. Changing bucket counts with new layouts
increased modeled misses for several scopes and was rejected.

Add --lazy-buckets to 235 staging, keeping the existing bucket count,
table sizes, symbols, names and relocation indices. Preserve every
bucket queried by an eager relocation of the core or three engines.
Pin unresolved lazy requests too. Within the rest, move names targeted
by lazy calls to the front with a stable partition. Only the core
had eligible improvements. From media251 run

    python3 check-lookup-buckets251.py "$control/tree/libreoffice/program" "$candidate/tree/libreoffice/program"

Only libsofficeapp.so changed. Checked the 18874 symbol entries,
434 changed buckets, eager probe identity and lazy targets including
missing lookups. Five corruptions were rejected. All 3168 file
checksums, launcher controls, curl staging and four loader bias and
corruption checks passed. Manifest SHA256
501384ae726e9ef015cf9723fba7837cd499c62c08d83c58c9a8097e8aeb1f3e.

Probing the core once per PLT symbol per image takes 20843 comparisons
versus 21761. The 45 eager page models were identical. No regression
in 45 models including PLT across three apps, three lookup scopes
and five capacities. These are synthetic streams. Calls may never
execute or bind earlier in a different library. No measured startup,
CPU or RAM saving. Validate actual first-use paths in the next batch.

## 237 Direct indexed icon decoding

The 231 link map covered 74966 input ranges. Its 39099592-byte .text
matched the installed 232 test image (SHA256
96e500478f63fad4fc35aaab87d06211fa712ac9c7c082791e9546e44964dcc1).
Using text-layout251.py and text-reads251.py on the six open and
reopen intervals, 1381 KiB intersected the 26024 bytes contributed
by ImplImageTree251.o. Includes read-ahead and neighboring functions.

Generate icon-index251.hxx from the installed Colibre ZIP and run
indexed-icons251.py with the original libvcllo.native input. Compile
ImplImageTree251.cxx with the 126 native flags, -ffunction-sections
and -I/src/vcl/source/image. Replace ImplImageTree251.o in the 235
inputs and order.ld and repeat 236 staging. Raw stripped core SHA256
f6e87d2ae401d089e2f6f9e47586e5af375855660d2eb82feaeeb8a6c76c84e8.
Dynamic names and types matched. Only the installed core changed.
All 3168 hashes, launcher controls, curl staging, relocation checks,
load biases and corruption cases passed. Manifest SHA256
d8730c1970af968cff618c69ef924271e7b5c3612c7615bf2507e30d8447edbd.

    python3 check-indexed-icons251.py "$install/tree/libreoffice/share/config/images_colibre.zip"

Host ASan and UBSan exercised the generated lookup and entry reader
with simulated file and UNO types. All 4538 PNGs (2350321 bytes)
matched Python ZIP extraction. Missing and malformed entries, seek,
read, short read and CRC errors were rejected. The indexed decode
path uses a read-only stream over the checked bytes and keeps them
alive through synchronous decoding. The public UNO stream interface
remains available. Only a PNG-only index with no dark conversion or
upscaling skips the persistent variant probe. Check actual rendering,
aliases, localization, variants and paging in the next SS2 batch.

## 238 Group icon records by directory and format

Using the 231 map, intersect the 232 suite UFS reads with the core
entries251 file range [0x02c62150,0x02cae178). The span accounts for
4063096 read bytes including read-ahead. The Colibre ZIP accounts for
724992 bytes in suite-files251.py. These are whole-run observations.

Repeat 237 generation, compile, link and staging. Directory groups
are sorted by record kind, PNG flag and exact prefix including the
last slash. Only the stem is stored in each bucket. An eight-bit
mask rejects some misses before searching the exact bytes. Preserve
non-PNG aliases and distinguish PNG and unsuffixed names. Packed
records fell from 311336 to 233322 bytes, excluding index tables.
The installed core fell from 57461160 to 57394920 bytes. Only this
file changed. Raw stripped core SHA256
343e2c2243c91ff161467758d3b22e80357bf0ed790d3c62513bfa46e09a79ed.

Run check-indexed-icons251.py as in 237. ASan and UBSan checks
matched 2393 aliases and 4538 PNGs and rejected 9076 missing names
and six error cases. Dynamic names and types, all 3168 hashes,
launcher controls, curl staging, relocation, load bias and corruption
checks passed. Manifest SHA256
f4893be5eae0551a7b2c52de2406ba6d9ec108292c511a25d528f706dba50bf2.
Guest traffic, rendering and runtime savings remain unmeasured.

## 239 Failed integrated SS2 run and 240 Writer repaint candidate

Repeat 232 using the integrated 238 image. The 64 MiB installer
halted and all 3168 files verified. The measured Solaris 2.5.1
QEMU SS2 guest used 16 MiB, 8-bit GX, and 4 MiB/s disk cap.
Both guests exited. The saved files passed structural checks.
compare-suite251.py --check-render FAILED. Keep 232 as the last
passing reference.

| App | Guest reads MiB | CPU seconds | Major faults | Peak process RSS KiB |
| --- | ---: | ---: | ---: | ---: |
| Calc | 669.61 → 685.66 | 48.631 → 50.023 | 89497 → 90742 | 9940 → 9612 |
| Writer | 628.43 → 657.70 | 47.773 → 50.067 | 85145 → 89080 | 9888 → 9744 |
| Draw | 675.12 → 738.40 | 54.000 → 58.409 | 92062 → 101415 | 9700 → 9280 |

Guest reads rose from 1973.16 to 2081.75 MiB including swap
523.09 → 554.16. Lower RSS under paging is inconclusive. The
runs differ in multiple components and cannot isolate a cause.

All eight Calc frames matched. Draw differed only in a 2×17
selection area. Writer failed five content probes. Second and Down
showed extra dotted pixels below the word. Home, Back and Save
lost the first-page text entirely. The vertical scrollbar matched
232, but the document region (181,154)-(946,650) remained unchanged
from Second through Back. Reopen and End matched 232 exactly.
Retain the original 17 content probes. The additional margin and
thumb checks in writer_navigation pass 226 and 232 and identify
all three stale 239 frames independently of spelling or cursor state.

For 240 apply drawing-buffers.py viewport to the existing 139
viewsh.cxx once. Use 139 Writer includes before VCL, -Os,
-ffunction-sections and -fdata-sections. Preserve source basename.
The control object matched 139 byte for byte and the control link
matched the raw 231 Writer library. Substitute viewsh.o in both
the Writer list and section ordering. Relink and stage as 238.
Only libswlo.so changed. Its dynamic names and types matched and
the file size remained 18903900 bytes. All 3168 hashes, launcher
controls, curl, relocation and three load bias tests with corruption
checks passed. Manifest SHA256
aa0ad370e8887fd7f0f2ea7b458bc89256b31899e3c6bc1078f1a2b14181791b.
The candidate invalidates the exposed upper strip after the new
origin is installed. Neither the redraw nor the underline is verified
fixed. Keep the guest gate open for the next combined test.

## 241 Demand-driven drawing model

The 239 file trace contained no newly read paths relative to 232.
libspelllo.so was present in both Writer and Draw traces and absent
from Calc in both. This does not identify the cause of the five
failed Writer probes. Run 239 read all seven installed document
theme files in each app. Run 69 execution masks show SdrModel
construction in phases 1,9,11,12,20,23,30, getTheme in 1,7,9,18,
23,28,30 and setTheme in 9,20. No GetChainingOutliner execution
was recorded. The profile cannot establish call order within a phase.

In media251 in the isolated cross environment run

    python3 check-drawing-demand251.py /src
    SST251_DRAWING_DEMAND=1 SST251_OBJECTS_ONLY=1 SST251_FUNCTION_SECTIONS=1 bash shared-size251.sh

Replace svx/source/svdraw/svdmodel.o in both 238 inputs and order.ld
with the resulting -O2 object. Repeat the 224 core link, retaining
the 240 Writer candidate and other 240 inputs for staging. Only the
core changed. The stripped file stayed at 57394920 bytes. Exports,
imports and dependencies matched. Raw SHA256
669f8755bd71b3f7da190a432e43c1dccb58981a5d396550a8435d849a17a932.
All 3168 hashes, launch controls, curl staging, loader bias and
corruption checks passed. Manifest SHA256
49daa2c4ac2c3da20cf60e6c121f7f936f6710487fe15bec62e2e5da343d6f83.

The dedicated overflow editor is created on the first chaining
request with the then-current pool and device settings. Keep the
primary and hit-test editors and TextChain lifetime intact. Resolve
the default document palette at first use. Explicit null and imported
themes bypass default creation. XML diagnostics use the same getter.
The fixture exercised extracted methods with fake dependencies,
including failure, retry, reuse and destruction. Check actual linked
text flow, changed reference devices, imported colors, untouched
defaults, explicit clearing and save/reopen in the next guest batch.
Rendering and resource effects unverified. Keep 232 as the reference.

### 242 Configuration access reuse

Rebuild 241 with the access cache enabled. Compile check-access-cache251.cxx
as C++20 with address and undefined behavior sanitizers. Replay 20,000
reads per capacity. The host fixture passed, including comparisons of
predicted misses with separate smaller caches. The synthetic stream had
1,816 resolutions each at 16, 32 and 64 entries. Earlier symbol profiles
showed 26 to 30 officecfg parent namespaces per launch but cannot measure
reuse distance or account for inlining.

With SST251_PHASE_MARKS=1 look for parents251 at normal exit. Fields
are successful parent requests, projected misses at 16 and 32, actual
misses at 64 and evictions. Failed resolutions leave the order intact.
The byte tag filters candidates before full name equality. No values
or names are logged. Check six reports and compare against 232 and
239 before attributing any paging or CPU change to retention.

The SPARC core retained exports, imports and dependencies. Raw SHA256
49845c8ebd7093f43b6ad8f9b2d1d7bbc235cd299219ca3a7a09249015410535.
Only the core and exercise251.sh changed in the 3168-file manifest
362c33a606360b4f798de15eb4fc38b849fb2e73cd1a143fea9634f1586f27de.
Hash checks, curl staging, launch controls, loader biases, corruption
tests and ISO contents passed. Guest results pending.

### 243 Integrated SS2 guest result for 240–242

QEMU Solaris 2.5.1 SS2, 8 planes, 64 MiB installation then 16 MiB
qualification at 4194304 bytes/s. Verified 3168 installed files.
Use suite-traffic251.py --split-navigation, phase-cost251.py --marked,
suite-files251.py and compare-suite251.py --check-render against 232.
All three saved document checks and 17 content probes passed. Writer
page margin and scrollbar returned correctly through save. Eight of
25 frames differed from 232 only within 2 by 16 or 2 by 17 rectangles
at caret positions. No hardware result.

| App | Guest read MiB | Swap read MiB | Peak sampled RSS KiB | Guest process CPU s | Major faults |
| --- | ---: | ---: | ---: | ---: | ---: |
| Calc | 672.23 | 172.48 | 9580 | 51.619 | 89925 |
| Writer | 646.91 | 167.52 | 9692 | 50.135 | 87867 |
| Draw | 695.58 | 194.55 | 9764 | 58.374 | 94624 |

Six launches including exit read 2014.72 MiB versus 1973.16 in 232.
Swap accounted for 534.56 MiB and libsofficeapp.so for 500.92 MiB.
CPU rose from 150.404 to 160.128 seconds. No speedup established.
The 8707 successful parent requests yielded 229 misses without eviction.
Projected misses at 16 and 32 were 295 and 234. Only Draw used the
extra five resolutions at 32 (three initial, two reopen). Deprioritize
further capacity tuning. The bundled changes cannot isolate timing
effects. Retain 232 as performance reference. Both private guests
stopped and the ISO and two temporary disks were removed.

### 244 Core disk traffic by section and input object

Use the unstripped core and GNU ld map from the exact same link.
For 242 the file offset of .text was 0x60ebc0 and length 0x25494ec.
Check these against readelf -WS for each new build. On the build host
extract the digest and text rows, including relative archive paths.

    {
      dd if=core bs=1M iflag=skip_bytes,count_bytes skip=$((0x60ebc0)) count=$((0x25494ec)) status=none | sha256sum
      sed -n '/^\.text /,/^\.fini /p' core.map | grep -E '0x[0-9a-f]+ +0x[0-9a-f]+ +(/|workdir/)'
    } >full244.txt
    python3 lo-replay/ss2-16/core-traffic251.py ufs243.tsv "$vm" "$install/tree/libreoffice/program/libsofficeapp.so" full244.txt >core244.tsv

The tool checks the extracted digest against installed text and
requires exact contiguous object coverage. It rejected a changed text
byte and a map missing 19 static archive ranges. Each app and phase
matches suite-traffic251.py core bytes and object totals excluding
[outside] equal .text bytes. Section and object rows are alternative
breakdowns. They include read-ahead and do not identify the caller.

For 243, of 500.92 MiB, .text accounted for 233.49, .dynstr 93.88,
.rodata 91.97, .dynsym 34.29 and .hash 14.38 MiB. The largest single
text contributor was motif-builder251.o at 4.32 MiB. Open and reopen
(including End) accounted for 77.69 MiB of dynamic string reads.

### 245 Lazy lookups after eager prefixes

Keep the 242 build inputs and stage again with --lazy-buckets. Preserve
the entire chain for unresolved requests from the four images. For
matched eager requests retain all entries through the last occurrence
of an eager name. Stable partition of the remaining tail preserves
version order. Require two or more saved comparisons per changed mixed
chain across the caller slots. Moving all 208 eligible tails added a
miss in Calc's module-first model at 256 pages (1501 to 1502), so that
candidate was rejected.

Run check-lookup-buckets251.py on the 242 and 245 program directories.
The revised 130 tails reduced modeled PLT comparisons from 20843 to
20451. All 45 eager models matched and 40 of 45 combined models
improved with five unchanged. All 18874 symbols, eager probes, lazy
targets and five corruption cases passed. Only the core changed and
its bytes matched applying the pass directly to 242. All 3168 hashes,
curl staging, launcher controls, loader biases and corruption checks
passed. Manifest SHA256
88b006d1c5fab199ffa1b0eb84ce4362e9a9ddc0812d30f56d2ab8c92e136f3a.
No guest speed or memory change inferred. Batch with later changes.

### 246 XML, compression and shared code placement

From media251 use the 242 unstripped link directory as base and
the 31-phase all-phases.tsv from 69 as trace. Use fresh absolute
directories. Retain the split archives for both links. The link script
is the 224 shared-core command using inputs and order.ld in its cwd.

    python3 archive-placement251.py /tmp/check /src "$base" "$trace" "$split"
    (cd "$split" && bash "$link")
    mkdir "$final"
    cp "$split/inputs" "$final/"
    python3 phase-pairs251.py "$split" "$trace" "$final/order.ld" "$base/core"
    (cd "$final" && bash "$link")
    python3 phase-pairs251.py "$split" "$trace" "$final/order.ld" "$base/core" "$final/core"

GNU Make may remake included dependency files even with -n. The initial
scratch attempt tried to regenerate .d files without concat-deps. The
recipe disables gb_FULLDEPS during command extraction. The source-only
mount emits a Git metadata warning for the unused update target. All
five Expat and eight zlib control objects matched the archive bytes
before adding function and data sections. The isolated split link
reproduced the first stripped image exactly. Selected 145 function and
49 constant sections. Retained archive membership and order.

Phase placement moved a 1916-byte group, rotated adjacent ranges and
traded equal-size functions. The final link matched the planned offsets,
sizes and masks. Substituting a prior layout failed the check. All
26044 distinct observed function names survived. The 4 KiB code page
union changed from 1478 to 1467. Summed over 31 phases, pages changed
from 12893 to 12783 after splitting and 12669 after placement. Every
phase improved relative to 242. These are whole-function estimates
from an earlier workload, not measured disk or RAM reductions.

Core exports, imports and dependencies matched. Stripped bytes fell
from 57394920 to 57377672, SHA256
96e7a6b833926c9c6da27bf201090ac6decb9e7401ccfc5999e8b36db44a5d06.
Repeat 245 staging with this raw core and unchanged engines. Only
libsofficeapp.so changed. The 3168 hashes, launch controls, curl,
relocations, three load biases and corruption cases passed. Manifest
441ccd77637be190f3b8284820d5f3b865c9ecad1fab7f970c4614b17a84d5e4.
Check real startup, XML loading, editing, navigation, compressed ODF
save and reopen, CPU and paging in the next integrated guest run.

### 247 Application engine placement

Use the unstripped Writer 240, Calc 231 and Draw 230 directories with
their corresponding .layout and .ld files and the three 217 phase TSVs.
From media251 prepare a separate output folder with the same link inputs
including the Writer view change and the Calc spelling change.

    python3 phase-pairs251.py modules prepare "$profiles" "$writer" "$calc" "$draw" "$out"
    # Relink the three engines with the generated lib*.so.ld files.
    python3 phase-pairs251.py modules verify "$profiles" "$writer" "$calc" "$draw" "$out"

The new module mode reproduced each standalone link byte for byte and
the 246 shared-core check passed again. Modeled sums of 4 KiB function
pages over phases fell from 3824 to 3803 for Writer, 2127 to 2120 for
Calc and 1254 to 1227 for Draw. No modeled phase increased. File sizes,
dynamic symbol names and binding types, dependencies and profiled
function inventories matched. Linked positions matched all three plans.

Stage with the 246 raw core. Only the three engine files changed.
Verified 3168 hashes, curl staging, launcher controls, relocation
comparisons and negative tests, three load biases and corruption checks.
Manifest SHA256
3664c0242a287f95eb3efcdba55fca758cebc6474d080ff8527f3e4b89819509.
The model counts each touched code page once per phase. It cannot
predict rereads or replace guest measurements.

### 248 Integrated SS2 measurement of 245 through 247

Repeated 243 with the 247 package. All 3168 files verified on the
installed UFS image. The installer used 64 MiB and halted. The separate
QEMU Solaris 2.5.1 SS2 run used 16 MiB total RAM, 8-bit X and a
4194304-byte/s cap. All three documents saved and reopened with the
expected content. All 17 probes and Writer navigation checks passed.
Against 232, all eight Calc frames, five of ten Writer frames and six
of seven Draw frames matched exactly. Differences were limited to
two-pixel-wide rectangles at caret positions.

| App | Guest reads MiB | Peak sampled RSS KiB | CPU s | Major faults |
| --- | ---: | ---: | ---: | ---: |
| Calc | 661.01 | 9892 | 51.338 | 88868 |
| Writer | 636.29 | 9656 | 52.504 | 86407 |
| Draw | 679.87 | 10032 | 57.318 | 91887 |

Across six processes including exit and gaps, suite-traffic251.py
reported 1977.17 MiB of reads, including 519.21 swap, 491.39 core and
141.19 application libraries. The remainder was 825.39 MiB. Excluding
exit and gaps left 1682.95 MiB. Open and reopen including Writer End
accounted for 1302.17 MiB. The Calc phase-only figure of 660.86 MiB
excludes its between-process gap.

Total reads fell by 37.54 MiB against 243 but remained 4.01 MiB above
232. Sampled office CPU totaled 161.160 s versus 160.128 and 150.404.
No demonstrated speedup over 232. Model improvements did not translate
into a material reduction of guest traffic. Prioritize removing work
during startup and reopen. Both guests stopped and the two temporary
disks and installer ISO were removed. Physical qualification pending.

### 249 Calc import compiler and formula configuration

In 248 libanalysislo.so, libdatelo.so and libpricinglo.so together
accounted for 505856 initial open bytes, 518144 reopen bytes and
1429504 total bytes. The earlier Calc phase masks show calls into
ScUnoAddInCollection::Initialize and ScXMLImport::setTargetDocument
during both launches. The latter constructs an ODFF compiler solely
for cached string error detection. Defer it until a potential error
and keep the upstream error lookup, including detailed codes. Release
it on retarget or disposal. Check the upstream ODFF error vocabulary
before applying the overlay. Skip serializing the default OpenCL
opcode set when a configured string is supplied. Keep the original
conversion when extraction fails.

From media251 use the 57 command capture and 247 module link directory.
Relink Calc only with the resulting list and ordering file, using the
247 link settings. Test the generated source on the host.

    python3 calc-import-build251.py "$commands" "$modules247" "$out"
    python3 check-calc-import251.py "$out/fixed"

Both controls matched byte for byte. A repeat candidate matched and
only libsclo.so changed after 247 staging. Dynamic symbol names, types
and dependencies matched. The stripped library grew by 272 bytes,
SHA256 0f2a48ca961349328d529675a26e9f99aefbe085e46155fa194dcaddf01e1b61.
Host ASan and UBSan passed for the extracted methods with fake compiler
and option dependencies. Covered ordinary strings, detailed and named
error delegation, construction failure and retry, reuse, target changes,
empty and invalid options. All 3168 hashes, launcher and curl checks,
relocations, biases and corruptions passed. Manifest SHA256
9a92afd013a8df61ef677c984b143aeac253ae9b1865b67c696836d07ebcad60.

In the next guest batch verify cached spreadsheet errors, normal strings,
formula imports, provider first use, repeat use and document round trips.
Other compiler users may still trigger discovery. No measured saving yet.

## 250 — Language service discovery (host and SPARC cross-build)

The linked manager still used startup mask 10. Its control object
reproduced byte for byte. Use mask 2 in demand mode and discover
thesauri on first request. Skip initial grammar locale discovery only
for an empty configuration with a single registered LanguageTool
factory and disabled LanguageTool. Keep ordinary refresh and explicit
requests. The generator checks the upstream disabled-provider behavior.

    python3 lingu-demand251.py "$candidate"
    python3 check-lingu-demand251.py "$candidate/lngsvcmgr.cxx"

Apply the existing listener policy before compiling the manager and
substitute the object in both core link inputs and ordering from 246.
Keep the 249 Calc and 247 Writer and Draw libraries. The stripped core
grew 888 bytes with unchanged dynamic symbol names, types and dependencies.
Only libsofficeapp.so changed in the staged tree. All 3168 hashes,
launcher, curl staging, relocation comparisons, three load biases and
corruption checks passed. Manifest SHA256
4433768100f537290047653e3c20d96aea9fbed2cd4cbf78af66e8ae1381b247.

Host ASan and UBSan checks with simulated providers covered 128
discovery combinations, missing and unknown factories, retry and reuse.
Guest checks remain for disabled, enabled and missing providers, multiple
locales, explicit refresh, first and repeat use and startup traffic.
No measured RAM or disk savings yet.

## 251 — Deferred default RDF graph

Generate from the matching sfx2 source. Reuse the shared-size251.sh
command capture with -ffunction-sections -Os. Check the unmodified
control object against the linked input, then replace that object in
both core input lists from 250 and repeat its link and staging.

    python3 rdf-demand251.py /src/sfx2/source/doc/DocumentMetadataAccess.cxx DocumentMetadataAccess.cxx
    python3 check-rdf-demand251.py DocumentMetadataAccess.cxx

The control matched byte for byte. The stripped SPARC core grew 1464
bytes with unchanged dynamic names, types and dependencies. No other
staged file changed. All 3168 hashes, launcher checks, curl staging,
relocation comparisons, biases and corruptions passed. Manifest SHA256
5d03de15297e387365fc73ba947d1907149f11a140d3fe756a04eb5f39ef0e01.

Host ASan and UBSan exercised generated dispatch and initialization
with simulated storage and providers. All 16 combinations passed for
content and styles membership, factory failure, recursion and partial
initialization failure with retry. Saved Writer and Calc fixtures from
232 and 248 passed the updated compare-suite251.py metadata checks.
Five manipulated packages failed as expected. This checks the fixture
serializer's RDF/XML structure, not general RDF equivalence.

Pending guest checks include URI-only access, initial and repeated graph
requests, missing and existing manifests, malformed streams, save and
reopen, provider errors and changes in paging. No runtime savings measured.

## 252 — Combined SS2 qualification

Stage 251 with --verify-context using the 219 control/candidate pair.
The source matched the 219 capture and both dispatch checks passed
64 simulated cases. Only libxmlsecurity.so changed. Manifest SHA256
e663f91c723fd643b869b8d3a75c4e34dd6870755c2005c46bd3927ecea48a2e.
All 3168 hashes and installed files passed. Repeat the 248 procedure.
The 64 MiB installer confirmed 8 planes. The separate QEMU SS2
qualification guest reported 16 MiB and 4194304 bytes/s on that image.
Depth was not independently queried in the qualification process.

| App | Guest read MiB | Write MiB | Peak RSS KiB | CPU s | Major faults |
|---|---:|---:|---:|---:|---:|
| Calc | 701.72 | 125.93 | 9628 | 50.071 | 92699 |
| Writer | 640.07 | 110.56 | 9576 | 64.226 | 86155 |
| Draw | 682.68 | 135.40 | 10068 | 120.686 | 91897 |

All 17 content probes and saved document checks passed, including
Writer and Calc RDF. Against 232 all Calc and Draw frames matched.
Seven Writer frames differed only in 2 by 16 pixel rectangles at
caret positions. Early navigation captures missed transitions. Do
not infer latency from the settled frames.

Against 248, total workflow reads rose from 1977.17 to 2024.47 MiB.
Swap rose from 519.21 to 539.04 MiB and core from 491.39 to 503.14.
The two language libraries went from 2.65 MiB combined to zero reads.
RDF plus Raptor went from 5.21 to 5.35 MiB. NSS3 and xsec_xmlsec
fell from 7.10 to 4.11 MiB. These are file reads, not proof of service
lifetimes. Draw reopen before exit rose from 20.363 to 62.634 CPU s
despite fewer major faults. Four sampler gaps of 8, 13, 15 and 12
guest seconds occurred during reopen. Cause unresolved. Keep 232 as
performance reference. No signed-document or physical qualification.
Both guests stopped and the private disks and ISO were removed.

### Host timing control after 252

Draw reopen including exit in 248 and 252 recorded 39251 and 38696
major faults, respectively. CPU rose from 23471 to 72015 ms. In 252
the four consecutive-sample intervals exceeding 3 guest seconds total
48 guest seconds, 23437 process CPU ms and 12531 major faults. They
account for only part of the increase. Even the first 55.87 host seconds
from draw-reopen-start saw just 20.20 MiB read versus 66.29 in 56.41
seconds in 248. Host resource contention cannot be reconstructed from
the guest trace. Do not subtract the gaps or assume a host cause.

In the macOS driver after QEMU exec and monitor readiness, before
driving the GUI, use the foreground emulator PID (not a parent shell).

    python3 "$MEDIA251/../ss2-16/host-watch251.py" "$pid" "$vm/host-vm.tsv" &
    watchpid=$!

After shutting down and reaping QEMU, wait "$watchpid". The recorder
samples every four seconds and exits when the emulator exits. Compare
wall_ns with symbol-io.tsv host stamps. Use mono_ns for elapsed time
and cost_ns to identify slow observations. CPU and pageins are cumulative
process counters. All host_* paging and compression counts are global
pages, not attributable to the VM. Use host_page_B to convert units.
The host smoke check used real macOS ps and vm_stat output with simulated
emulator identity, exit and PID replacement. Live QEMU validation pending.

### 253–254 Shared literal placement

In ss2-16 use the 252 UFS map, trace and installed tree. Generate
one profile per image. From media251 use each image's matching raw
link directory as base (core 251, Calc 249, Writer and Draw 247).
Keep the earlier input lists, flags and version scripts unchanged.

    SST251_LITERAL_DIR="$profiles" SST251_UFS_PREFIX=/export/home/lo37/ python3 literal-profile251.py "$vm" "$map" "$stage"
    python3 literal-order251.py --image "$name" "$base" "$out" "$profiles/$name.tsv"
    # Repeat the corresponding SPARC link with the generated ordering file.
    python3 literal-order251.py --verify --image "$name" "$base" "$out"

Count occurrences of named RTL template parameters and RTTI names
in the link map including discarded copies. Append previously unordered
owners with at least three occurrences on a page receiving at least
64 KiB of reads. These counts include read-ahead and adjacent data.
Compare owners, literal bytes and order against the linked output.

| Image | Objects verified | Selected | Bytes | Before pages | After pages |
|---|---:|---:|---:|---:|---:|
| Core | 18121 | 685 | 28140 | 109 | 8 |
| Writer | 6510 | 108 | 3999 | 18 | 2 |
| Calc | 5637 | 65 | 3496 | 11 | 2 |
| Draw | 3397 | 61 | 3358 | 13 | 2 |

All three engine control links reproduced byte for byte. Reversed
selection, duplicate entries and a changed literal were rejected for
each engine. Dynamic names, binding types and dependencies matched.
The raw stripped core shrank by 16 bytes, Calc and Draw grew by 16
bytes each and Writer size was unchanged. Pages count the selected
objects only. Other data may still require the same pages.

Stage as 252 with the four raw candidates. Only those four libraries
changed. All 3168 hashes, launch and curl controls, relocation checks,
three load biases and corruption checks passed. Manifest SHA256
4f94732867b7058009fc47d5ca70e5f43167b9522cc6f1c7dca0587c962ff4af.
Runtime measurements pending.

### 255 — SS2 operation and file comparison

Run from ss2-16 with the reference and candidate's own UFS maps.
Use a new report directory. Each map must come from the corresponding
installed image. Counter totals alone cannot establish map identity.

    bash report-suite251.sh "$reference" "$refmap" "$vm" "$map" "$newdir"

The command requires both 16 MiB qualification records at 4 MiB/s,
saved-document and render checks, marked process samples and complete
guest traces. Read and write totals cover the guest. CPU, major faults,
resident and break peaks cover the application. Swap reads are already
included in total reads. Reopen-start records traffic between processes
and contributes no process samples. Per-file values include read-ahead.
The suite peak is the largest individual sample.

Replayed archived 232, 248 and 252. Matched 93 process phases and
1029 file rows. All six 252 process marker rejection checks passed.
Using the 248 map with 252's archived file report failed as expected.
The combined command reproduced 252 phase, traffic and file reports
byte for byte. Compared with 232, 252 added 51.308 MiB of reads,
including 32.109 MiB in Calc. Compared with 248, 252 added 47.297 MiB
overall. Calc open, formula and reopen added 13.607, 9.340 and
9.968 MiB respectively. These deltas locate the changes in the workflow.
They do not isolate a particular source change.

### 256 — Calc built-in function text

From an empty cross-build directory use the operation provider tree
from 130, command capture and split controls from 57, Calc dialog
visibility controls from 206 and the ordered module directory from 254.

    python3 "$media/calc-function-build251.py" "$ops" "$modules" "$dialogs" "$base"
    # Repeat the 249 Calc link with local runs.o, list and ld inputs.
    python3 "$media/check-calc-function-text251.py" "$original/funcdesc.cxx" "$fixed/funcdesc.cxx"

Defer translation of descriptions and parameter strings for fixed-arity
built-ins until a description, parameter, signature or explicit argument
request. Keep opcode, category, optional flags and names available.
Initialize the cell shell before inserting parameter names. Variable
argument functions still inspect translated strings for repeated groups.
The function pane and UNO descriptor reader already initialize details.
Keep add-in dispatch intact. No descriptor layout changes.

Both SPARC controls matched including visibility edits. The generator
reproduced both candidates and the linked library in fresh scratch.
Dynamic names, binding types and dependencies matched. Stripped Calc
grew by 3424 bytes, SHA256
5db34d07295397a9f1c3d738c24c9d9de466b26ffafd84d787683e27e8693136.
Host ASan and UBSan compared the extracted resource paths for 99
arity and resource combinations with simulated translations, including
failure and retry. Add-in isolation and missing entry rejection passed.

Pending combined guest checks include ordinary arithmetic, insertion,
localized tips, the function pane, repeated calls, add-ins and UNO data.
No measured memory or timing savings.

### 257 — Calc desktop suggestion lifetime

Use a fresh directory with the 228 live spelling generator output, 206
dialog visibility tools and 256 link directory. Keep the 256 function
text and 254 placement changes. From the cross-build directory run

    python3 "$media/calc-suggestions-build251.py" "$live" "$dialog" "$base"
    # Repeat the Calc link with the local list, ordering and runs object.
    python3 "$media/check-calc-suggestions251.py" fixed/formula-inputhdl251.cxx

The desktop input handler keeps document entries and recent functions
locally. It copies standard entries matching the current prefix from
the shared catalogue, excluding promoted entries, and releases both
suggestion sets and character nodes on all four formula mode exits.
LOK retains the complete index. The shared catalogue still exists.
Both 252 and 254 launchers enable on-demand argument signatures.

The control reproduced the linked input handler including visibility.
The new object appears in the link map. Dynamic names, binding types,
dependencies and stripped length matched 256. Calc SHA256
b64df33f6dee3672420c587597907774a313f93fa410b44b4e0c7ed47cb66c0f.
The host ASan and UBSan run compared the extracted upstream search
routine on complete and filtered sets with simulated transliteration.
All 12288 selections and result vectors agreed across prefix changes,
collisions, MRU, document entries and forward and reverse cycling.

Check actual locale collation, cancel, commit, focus transfer, repeated
entry, named ranges and function tips in the combined guest run.
A broad prefix incurs additional matching and insertion work. Freeing
the nodes need not reduce the heap break. No measured guest savings.

### 258 — Shared configuration node storage

The actual 254 provider matched the 128 library, not the 176 experiment.
Use the 128 private tree and original native-ui251.sh flags in the
cross-build. Recompile every private object against the changed header.

    bash "$media/config-node-build251.sh" "$base128" "$newdir"
    python3 "$media/check-config-node-flags251.py" "$newdir/configmgr/source"

The control link matched 128 byte for byte. All 31 candidate units
compiled and two complete candidate builds matched. Dynamic contract
unchanged. The stripped library grew from 498968 to 504528 bytes,
SHA256 7f39caa2bf84f8feb05b6eea9a409a6ee4addc2abb75426fc2e4aba5eddcfb59.

Measure with SPARC char arrays of sizeof(T) and readelf -s. Pages251
uses 4000/sizeof(Slot) per allocator block. The following figures do
not include the allocator header, reserved slots or optional metadata.

| Node | Old bytes | New bytes | Old slots | New slots |
|---|---:|---:|---:|---:|
| Property | 32 | 28 | 125 | 142 |
| Localized value | 32 | 28 | 125 | 142 |
| Localized property | 52 | 48 | 76 | 83 |
| Group | 60 | 56 | 66 | 71 |

Node and SetNode remain 16 and 76 bytes. Metadata grows by one int
when present. Layers 0 through 65533 and INT_MAX fit inline. Other
values use metadata and survive metadata cleanup and cloning. Host
ASan and UBSan checked 1248 layer transitions including boundaries,
all 16 combinations of four flags, independent clones,
finalization, description and external descriptor handling with stand-ins.

Stage 254 with the 257 Calc image and a private copy of the 185 program
directory containing the new configuration provider. Only libsclo.so
and libconfigmgrlo.so changed. All 3168 hashes, launcher diagnostics,
curl staging, relocation comparisons, three biases and corruptions passed.
Manifest SHA256 e7d2f60b066b104f945e1896a386a46df248ad75da7e87236d8d64ed36c9e09a.
Pending guest checks include user overrides across process restart,
localized values, configuration loading, CPU, RSS and paging.

### 259 — combined registry layout and integrated SS2 run

Pass compact as the third argument of config-node-build251.sh to apply
the compact map to the packed node build. The standard layout remains
the default. Rebuild all 31 objects together. SPARC sizes in bytes
for 128, 258 and 259 respectively were Group 60/56/48, LocalizedProperty
52/48/40, Set 76/76/68 and Property 32/28/28. Map entries measured
24/24/20. The host tree check passed 50000 mixed operations under
ASan and UBSan. The library grew 736 bytes from 258 to 505264.
Only libconfigmgrlo.so changed from 258. The dynamic contract,
relocation and corruption checks passed. All 3168 installed files
verified. SHA256 of SHA256SUMS was
40898618c673bb28ebb25a9dde5e451f844b4a002d0f167ec39af10f600158d0.

After installation at 64 MiB, set SST251_CHECK_DEPTH=1 for the first
paired-ufs251.sh invocation. The fresh serial record confirmed 8 planes
in the 16 MiB QEMU SS2 desktop shared by all three sequential tests.
Disk limit 4194304 B/s. Run report-suite251.sh against 232 and
compare-cost251.py against 252. All 31 phases, 341 file records and
17 content probes matched expectations. Saved values, formula, paragraphs
and Writer page navigation passed. Against 232 all Calc and Draw frames
matched. Four Writer frames differed within 2 by 16 pixel boxes consistent
with caret blink. Unmatched timed scroll probes do not establish latency.

| Application including reopen | Read MiB | Peak RSS KiB | CPU seconds | Major faults |
|---|---:|---:|---:|---:|
| Calc | 680.40 | 9844 | 50.023 | 89412 |
| Writer | 623.26 | 9924 | 50.283 | 83886 |
| Draw | 666.47 | 9744 | 55.814 | 90783 |

Guest reads totalled 1970.13 MiB including 515.56 swap and 493.57 core.
Compared with 252 reads fell 54.338 MiB and swap reads fell 23.477 MiB.
Against 232 reads fell only 3.030 MiB and swap reads fell 7.531 MiB
while CPU increased 5.716 seconds. These are single combined runs.
Host VM samples showed system-wide swap activity during the runs.
The QEMU process page-in counter stayed at zero across the six launch
intervals. Neither observation establishes the cause of guest timing
variation. Keep the layout experimental pending repeatability, override
and localized configuration checks. Heavy paging remains unresolved.
No physical hardware result.

### 260 — named filter and type lookups

With the 123 replay directory and the strict desktop251 linker directory,
run in the cross-build environment from media251

    python3 filter-named-build251.py "$series123" "$new" "$replay"
    python3 check-filter-named251.py "$new/candidate"

Keep filter-storage.py in the parent directory. Both variants rebuild the
four cache translation units using the filtercache compile recipe. The
control matched the deployed 391008-byte library byte for byte before
staging. The 394712-byte candidate preserved dynamic symbol names and
kinds, dependencies and SONAME. It leaves the initial standard type
index intact. Named reads can request optional fields for one type or a
single filter. Service enumeration explicitly requests all filters.
Private edit snapshots continue to use the complete set.

Host ASan and UBSan exercised the generated method with stand-in providers
for repeat reads, type updates, old and overridden entries, missing names,
complete caches, empty sets, failed provider access and callback deletion.
These checks do not cover live UNO callbacks or document detection.
Repeat 259 packaging with the candidate in a private program tree.
Only libfilterconfiglo.so changed. All 3168 hashes, relocation and
negative checks, curl staging and launcher checks passed. Manifest SHA256
62c2cfca992bf1c99aec8f5b7957e91b9c5bf8c53ea21e2e70514fdd423787fa.

Pending integrated checks include unused startup, first and repeat named
reads, full enumeration after partial reads, localized descriptors,
edited registrations and failed providers. Compare actual filter loads,
RSS and paging before attributing savings. No guest run for 260 alone.

### 261 — separate detection index from filter container construction

Repeat 260 with the updated overlay and provider check. Construction
initializes the locale and old-format registrations. URL detection,
general descriptor detection, type lookups, frame loader creation and
complete catalogue requests still ensure the standard index. An explicit
valid filter can return before general detection. For a complete type
request on a cold cache, read all fields together. For a warm standard
index, retain the optional update pass. On validation failure restore the
previous fill flags and propagate the error.

The generated load, impl_load and prepareNamed251 methods passed host
ASan and UBSan with provider stand-ins. Two metadata requests and two
identical named filter lookups used one metadata initialization, one
descriptor read and zero set enumerations. The first cold complete type
request read the set once. The warm path read standard then optional
fields. Two forced validation failures followed by retry rebuilt the
index each time. These are isolated call counts. Staged top-level XCD
files contain 185 distinct type names and 243 filter names before
runtime overrides.

The strict control reproduced 123. The candidate retained the 260 size
of 394712 bytes and passed the dynamic contract comparison. Only the
filter library changed in staging. All 3168 file hashes, relocation
checks, negative cases, curl staging and launcher diagnostics passed.
Manifest SHA256 abda92815027ac95b0e44de44fe7d34cce804cce1b708e4f447b133985bb2f53.
No separate guest qualification. Include URL patterns, preferred
extensions, explicitly selected and invalid filters, frame loading,
cold and warm enumeration and provider failure in integrated checks.
Actual startup demand and memory impact remain unmeasured.

### 262 and 263 — filter discovery and property queries

Repeat 260 using the current overlay, check and 123 control. The combined
263 variant extends 262 discovery to property queries. Detection, service
listing and filter queries use Type, FilterService, DocumentService and
Flags. Keep Flags last for conversion. Each reduced record uses the map
key as its name. Full and legacy records carry an explicit Name. Preserve
existing complete current entries during discovery. A named descriptor
request or factory creation must materialize the remaining properties,
including UI names. Recheck the record before UNO packing. Complete
catalogue reads and configuration edits retain their previous semantics.

The frame loader and Save As query DocumentService. Match type and filter
properties against the actual standard field arrays. Request complete
data for fields outside those arrays, including filter UIName and type
MediaType. Existing matching still determines which records satisfy the
requested values. Enumeration through getByName yields full descriptors.

The host sanitizer check exercised generated methods and the discovery
skip predicate using stand-in providers. Two service queries shared one
filter scan without loading the URL index. Checks covered mixed properties,
promotion, stale partial removal, legacy records, complete entries loaded
before discovery, an empty provider followed by retry and full enumeration.
Live UNO changes, ordering, saved filter options and real file detection
remain pending integrated guest checks.

Strict control reproduced 391008 bytes. The combined 396600-byte library
passed the symbol and dependency check. Only libfilterconfiglo.so changed
from 261 in staging. All 3168 hashes, relocation and negative cases,
curl staging and launcher diagnostics passed. Manifest SHA256
cdda5f5c046ba04a6534b421fd32c8b49abb5f176948bf4bcefd10bde9ed10ef.
No new guest measurements. Earlier 259 recorded 10559488 bytes of reads
from this library, excluding allocated data and configuration providers.

### 264 — repeated reads and client lookup placement

Repeat 244 on the 259 trace using the 254 core map with .text offset
0x60e9c8 and length 0x2547088. Add --repeat to core-traffic251.py to
count the first 512 bytes for each file sector in each app and phase
separately from subsequent reads. All 325 section rows reconciled to
517550080 bytes. Default output reproduced the earlier analysis exactly.
Exit combines two process exits. Reopen includes End. Read-ahead counts
as traffic and repeated sector reads do not establish a page fault count.

| Core section | Read MiB | Repeated MiB |
|---|---:|---:|
| .text | 232.03 | 181.41 |
| .rodata | 91.55 | 69.61 |
| .dynstr | 90.66 | 77.27 |
| .dynsym | 33.11 | 28.62 |
| .hash | 13.60 | 11.36 |
| All sections and gaps | 493.57 | 379.77 |

Repeat 263 with --client-layout after --lazy-buckets. Model the engine
probes and import streams from staged libraries. Keep earlier core probe
and source ordering, seed with the first additional eager client probe,
then place engine and remaining client names in first-visit order.
A client-first variant hurt module calls. Reject regressions at 8, 32,
64, 128 and 256 pages for each of ten streams. At 32 pages modeled
client eager misses fell from 6790 to 6158 and all-call misses from
65742 to 63435. Engine eager and core counts stayed unchanged. Also
concatenated eager imports from 55 libraries in 259 files.tsv order
and reverse order. At 32 pages misses changed from 812 to 796 and 804
to 787. The trace defines this subset only. Neither sequence represents
observed loader order or actual RAM savings.

9869 symbol offsets changed. Repacking produced identical bytes. The
existing pack check preserved names, attributes, pinned strings and
bytes outside the offsets and string table. Only libsofficeapp.so
changed from 263. Its staged digest matched the independently packed
candidate. All 3168 hashes, launcher, relocation, corruption and curl
checks passed. Manifest SHA256
893ff7d62614c76117ee068c44c8f104904458eff066d6bcb17a352a921db50f.
Keep optional pending combined SPARC measurements.

### 265 — exchange groups of neighboring SPARC functions

Use the 254 unstripped core directory, the same application phase
masks from 69 used for 216 and an empty output directory. From media251

    python3 check-phase-groups251.py
    python3 phase-groups251.py "$base" "$trace" "$out/order.ld"
    cp "$base/inputs" "$out/"
    (cd "$out" && bash "$link224")
    python3 phase-groups251.py "$base" "$trace" "$out/order.ld" "$out/core"

Use the 224 candidate link.sh with its shared unwind library and
original version map. Only swap explicitly placed contiguous sections
of equal aggregate byte length inside two distinct 4 KiB pages. No page
can participate twice in one pass. Include fixed occupants and reject
any increase in a phase. The synthetic tests include two-for-one
exchanges, fixed occupants and 100 deterministic randomized cases.

The 18936 movable selectors matched the linked addresses and all
146226 function symbol names and sizes matched as a multiset. 1354
symbol positions changed. The 31 phase counts fell from 12741 to 12591
in aggregate with reductions of 1 to 10 pages per phase. This counts
whole profiled functions and does not measure resident pages. Engine
planning yielded only 1 fewer page for Writer and 4 for Calc across
their respective phases. Draw had no gain and the tool rejected the
plan. Retain all three existing engines.

The raw stripped core SHA256 was
d3d2a220b9a03ca60547a39d7bf5574a1eed9ea795c80e089c07b4441e3d1492.
Dynamic symbol names, binding types, dependencies and SONAME matched.
Reapply lookup-layout, lookup-demand and lookup-reuse then stage as
264. Only libsofficeapp.so changed. All 3168 hashes, relocation and
corruption checks, launcher and curl diagnostics passed. Manifest SHA256
0688da58594750745bdb6ba2b829d9bf0cdb85ea3857af121e3fae9b3cb66349.
Guest performance and rendering remain pending combined qualification.

### 266 — live owners of shared constants

The earlier phase rules sometimes selected a discarded definition. Use
230 masks to combine the profiles for every copy of each named string
literal or RTTI name, then select its actual surviving linker input.
Use the core from 265, Writer and Draw from 254 and Calc from 257.
For each image run from media251 with a fresh output directory

    python3 literal-owners251.py prepare "$image" "$base" "$masks" "$out"
    # Repeat the corresponding link with the new ordering file.
    python3 literal-owners251.py verify "$image" "$base" "$masks" "$out"

Retain the same input lists, version scripts and hint objects. For the
core use order.masks, for each engine use the image name plus .masks.
The second page comparison covers all matched constants, including
additional named data. It counts full referenced objects in each phase,
without observing actual memory accesses.

| Image | New selectors | Selected | Selected pages | Phase page sum |
|---|---:|---:|---:|---:|
| Core | 800 | 4147 | 149 to 48 | 2664 to 914 |
| Writer | 309 | 3190 | 67 to 34 | 732 to 393 |
| Calc | 191 | 2683 | 58 to 30 | 407 to 185 |
| Draw | 88 | 1709 | 38 to 19 | 302 to 162 |

No modeled phase increased. All 33665 named literals retained their
owners and bytes. Negative controls rejected a reversed selection and
a changed byte for each image. Dynamic symbol names, binding types,
SONAME and dependencies matched. The raw stripped core grew by 96
bytes and Draw by 32. Writer and Calc sizes stayed unchanged. Reapply
the three lookup passes and stage as 265. Only the four images changed.
All relocation checks, negative cases, launcher and curl checks and
3168 hashes passed. Manifest SHA256
02c9338d190b062abf3ab62f4c20413b691071f76b3cf53e3b819e48a16a66e2.

Run 259 procedures on the combined 260 through 266 package. QEMU SS2
qualification used 16 MiB, 8 planes and 4194304 bytes/s. The separate
64 MiB installation guest was stopped before qualification. Installed
files, disk images, 31 phases, 339 file rows and all 17 content probes
passed. Relative to 259, all eight Calc and seven Draw frames matched.
Six Writer frames differed only within 2 by 16 pixel boxes consistent
with cursor blink. Page navigation, saved contents and reopen passed.
Timed visual probes did not establish scroll latency.

| Application | Read MiB | Write MiB | Peak RSS KiB | CPU seconds | Major faults |
|---|---:|---:|---:|---:|---:|
| Calc | 658.04 | 116.77 | 9492 | 51.931 | 86422 |
| Writer | 609.09 | 106.76 | 9608 | 53.679 | 81382 |
| Draw | 658.55 | 126.92 | 9328 | 73.468 | 87783 |

Total guest reads fell 44.440 MiB from 259 to 1925.69 MiB. Of that
reduction 6.40 MiB occurred during exit and 24.32 during reopen.
Swap reads fell 7.223 MiB to 508.34 MiB. Reads from the shared core
fell from 493.57 to 470.25 MiB. Repeat 264 with this link's map and
digest. Of 493096960 bytes, repeated sector reads within app and phase
accounted for 359.85 MiB. Core .rodata reads fell from 91.55 to 79.28
MiB and .text from 232.03 to 223.31 MiB. These are combined changes
in one run and cannot establish causality.

Application CPU rose 22.958 seconds to 179.078 seconds. Draw save
rose from 3.485 to 15.520 seconds despite 212 fewer major faults.
Samples 527 to 528 span 12 guest seconds and add 7872 user ms.
Samples 528 to 532 add another 4005 user ms without any additional
minor or major faults. Identify the executing code before assigning
the regression to paging or a specific optimization. Host swap was
active, and sampled QEMU host page-ins remained zero. Both guests
stopped and the private overlays and installation ISO were removed.
Usable performance remains unproven. No physical SPARC measurements.

### 267. Compare CPU bursts across recorded SS2 runs

Run `python3 lo-replay/media251/cpu-bursts251.py RUN_ROOT phases.log`
from sunstorm/solaris with the matching phase report. The host tool
reconciles per-phase CPU and fault counters across six watch251 logs
before printing intervals with at least 3000 user ms or at least 800
user ms without faults. Sample numbers identify the interval ending
at that row. Elapsed time uses guest epoch seconds. A long sample gap
does not demonstrate uninterrupted execution.

Checked runs 173, 180, 213, 218, 226, 232, 239, 243, 248, 252, 259
and 266. Raising reported Draw save CPU by 1 ms in a copy of 266
rejected the report without output. Only 213 and 266 had qualifying
fault-free intervals, both during Draw save. Sample 402 in 213 added
10239 user ms in 12 seconds followed by 1007 user ms without faults.
Sample 528 in 266 added 7872 user ms in 12 seconds followed by 4005
user ms without faults. Draw save CPU was 15116 and 15520 ms
respectively, versus 3475 to 5783 ms in the other ten runs. The
pattern predates 260 through 266. Neither its cause nor the executing
function can be inferred from counter samples. No new guest or
hardware run.

### 268. Recover visual timing without relaxing the capture threshold

Run `python3 lo-replay/ss2-16/replay-nav251.py RUN266 RUN259` with
the two validated run directories. This supersedes the missing visual
timing observation in 266. The historical live comparison timed out
on stale references. The hashes show exact matches to independently
checked viewports, including both Writer caret states (2 by 16).
Require the local settled hash to recur, two successive accepted
frames and the live 2.5 second minimum for stopping. The first
frame column gives the end of capture of the first frame in a pair.
Sampling is roughly every 0.5 seconds of host time, from key dispatch.
This measures visible results in QEMU, not input readiness or hardware
latency.

| Application | Page Down s | Return s |
|---|---:|---:|
| Calc | 2.5609 | 2.5441 |
| Writer | 1.0293 | 0.5234 |
| Draw | 2.5436 | 2.0415 |

Across six probes 522.231 seconds of recorded capture followed the
first qualifying stops. For future runs set SST251_NAV_REFERENCE to
the validated run 266 root for all three apps, including warm Draw.
Keep the separate settled screen and content checks. Shorter waits
may affect paging and CPU totals. Establish a new comparison baseline
before crediting application changes.

Replayed the other eleven runs in 267 against 266 with
`--alternate-caret RUN259`. Ten passed. Run 239 was excluded because
Writer down and back differed by 109 and 27432 pixels respectively.
The stale Calc reference also failed as expected. No guest launched.

### 269. Private SysV lookup priorities

Repeat 266 with --lookup-priority after --client-layout. Use
`python3 check-lookup-priority251.py CONTROL CANDIDATE` from media251
on the package directories containing SHA256SUMS. Only reorder entries
within each hash chain, keeping all names, same-name order and indices.
Prioritize names from the library's own relocations and other bundled
libraries' imports. A dynamic lookup absent from these inputs can still
resolve but may visit more entries. No system library changes.

Compare eager and all relocation streams, with and without unresolved
probes, at 8, 32, 64, 128 and 256 modeled symbol and string pages.
Exclude ICU because the eight-page mixed probe model regressed for
both ICU images. Draw already had the requested order. Across the
eight changed images, successful all-stream visits fell from 79011
to 75343, including 11432 to 9026 in the C++ runtime. At 32 pages
modeled misses fell only from 43640 to 43615. These synthetic streams
do not predict actual loading order, CPU or guest reads.

Both 3168-file manifests, expected changed set, repeat application,
24 corruptions, relocation comparisons and negative cases, launcher
and curl checks passed. Candidate manifest SHA256
f9673fbc75a989d2d86aa0b11d8faeba7fd4c6160866a37f2f88ccf345c5b989.
Pending combined QEMU qualification and physical SPARC tests.

### 270. Shared configuration arguments and history operations

Run `python3 history-demand251.py /src TRIAL` from media251 with an
existing trial directory. Repeat the 266 core link replacing the
comphelper/source/misc/configurationhelper and unotools/source/config/historyoptions
objects in both inputs and order.ld. Use the stock verbose commands
with -Os -ffunction-sections appended. Require byte-identical original
objects first. Keep the 269 lookup pass for subsequent combined staging.

Build the one or two UNO arguments in the final sequence. Preserve
nodepath, optional all-locales argument and requested access mode.
Open the history capacity settings read-only. Keep the writable
history separate. Read capacity once per operation, reuse the item
and order containers and recount after a truncation flush. Avoid
reordering a newly inserted sole entry. Stop before unsigned wrap
when removing all entries at capacity zero.

Run `python3 check-history-demand251.py TRIAL/historyoptions.cxx`.
The host harness compiled the generated truncation function with
test doubles. All 16899 length/capacity combinations passed, checking
descending references, both removals, enumeration and flush counts.
The SPARC controls matched. Object sizes decreased by 644 and 215
bytes. The stripped core fell from 57380104 to 57379368 bytes with
unchanged dynamic exports, SONAME and dependencies. SHA256
92b7cb75b6bfa95ee22057a331e862dbfb78fb610a28c078f14eac08836be746.

Still check configuration access in both locale modes, overrides,
pinned and recent document order, disabled history, profile persistence,
startup and close traffic with the combined guest. No runtime saving
or physical hardware result inferred.

### 271. On-demand default font properties

Run 266 read the 61786-byte DefaultFonts set on each launch (374784
guest bytes total). Keep locale enumeration and language-tag selection
in unotools. Defer each locale's property children in configmgr. The
empty extensible LocalizedDefaultFonts template and original replace
operations create the index. Each payload modifies the corresponding
existing group. Detach the pending owner before recursive parsing.
Materialize before cloning or applying a higher-layer set operation.
Clear partial properties on failure and retain the URL for retry.
Reuse the existing map owner slot and optional descriptor in dormant
groups. The group member map is only exposed after detaching its owner.

Repeat 259 using font-groups as the third config-node-build251.sh
argument. All 31 objects rebuilt, 128 control matched and dynamic
contract passed. Stripped provider 505392 bytes versus 505264 in 259.
Run `python3 check-font-groups251.py TRIAL/configmgr/source` with the
generated sources. The host test compiles the actual group loading
and access methods with a reentrant test parser. It passed missing,
empty, partial, retry, repeated, modified and nonempty group cases.
This test does not run the Solaris XML parser or UNO.

Restage 269 using the 270 raw core and 271 candidate provider in the
private library directory. Repeat the three layout passes first.
stage-integrated251.py identifies the provider by its index filename.
Run `python3 check-font-index251.py OLD_REGISTRY NEW_REGISTRY` with
the installed share/registry directories. All 33 groups and 256
properties round-tripped, with 34 missing files and three corruptions
rejected. The index occupies 1801 bytes and English 4878. All files
total 73922 bytes before filesystem overhead. Only the core and
provider changed among common paths. The original set was replaced
by 34 files. Both package inventories, 3201 candidate hashes,
relocation checks, launcher diagnostics and curl staging passed.
Manifest SHA256
024b19a0b51de5c62725a0856e8da75c235dc7451296895dca367504684ec9ab.

For the combined guest inspect SST251_UI_TRACE font251 records with
Latin and non-Latin text, first/repeat lookups and user overrides.
Compare eager SST251_EAGER_KEYS against ordinary access separately.
Verify actual property values, missing files, rendering and paging.
No runtime or physical hardware savings inferred.

### 272 and 273. Font discovery and cached rendering options

Run 266 recorded the same six regular Fontconfig cache files across
the six launches. Matching metadata alone cannot prove a cache hit.
The 29581312 guest bytes attributed to the combined Fontconfig and
FreeType provider include rendering and read-ahead.

Repeat the 123 fontconfig.cxx build at -O2 with function sections.
Check the prior control object byte for byte. Apply font-demand.py
to upstream as in 123. For the 272 intermediate comparison use only
compare_faces on the old 123 source. For 273 include render_options.
Repeat 271 replacing this object in both the input list and order
file. Stage with --font-iterators. Require the five public iterator
symbols from the existing shared font provider and removal of the
FcPatternEqual import. No additional shared library is required.

The comparison skips the same seven discovery attributes as the
copy-and-delete implementation and retains family and version order.
The Cairo-only rendering copy drops discovery fields after matching
and before LRU insertion. SyncPattern supplies the selected file,
face index, emboldening and variations. Do not apply this projection
to the match pool, substitution inputs or another rendering backend.

From media251 run check-font-demand251.py. With host Fontconfig and
Cairo development files and pkg-config, run check-font-faces251.py
and check-font-options251.py with the source root and installed
truetype directory as arguments. Control and candidate passed 4096
font sets each and cache reset. The host differential test passed
65562 comparisons. Two listings of 13 bundled faces took 93 temporary
pattern copies before and zero after. This is a fixture, not a count
of duplicate fonts on Solaris. Across 78 prepared patterns, attribute
counts fell from 3060 to 2052. All 156 A8 image pairs matched with
three sizes, antialiasing off/on and direct and cached bold draws.

The installed core measured 57379368, 57379976 and 57380296 bytes
in 271, 272 and 273. Only this file changed. Both candidate inventories,
3201 hashes each, launcher, curl staging and relocation tests passed.
273 SHA256SUMS digest
61a14b91dbc489108f59fc838207be5849fffbd6102d82c83227f274ac1a1090.
Check actual Solaris font selection, variable fonts, 8-bit output,
CPU, heap and paging during combined qualification. No guest speed
or memory savings inferred from host attribute counts.

### 274–275. Correct the cached face comparator

Run 274 installed the 273 package. The 16 MiB QEMU SS2 run failed at
Calc startup, status 134. Discard performance numbers from this run.
The application log showed the DefaultFonts index and English payload
before the abort. A separate 64 MiB diagnostic guest using the same
installed image reproduced the abort. Its SPARC stack returned to
libsofficeapp.so offset 0x799b54 in countFontconfigFonts. Disassembly
identifies the call to FcPatternIterEqual. The bundled fcpat.c passes
raw value list entries to FcValueEqual there. Serialized cache entries
may hold offsets, whereas FcPatternIterGetValue canonicalizes them.

Extend the 272 comparison fixture with a private cache directory.
Force a write, unload, reload from disk and compare the cache-backed
set and both orders of cache-backed and duplicated faces. The new test
reproduced SIGSEGV with the 273 implementation. Use the public value
accessor and FcValueEqual in 275. Check the six corresponding imports
in place of the previous five. This leaves the original font library
and read-only pattern ownership intact. All 65601 comparisons and 156
A8 render pairs passed on the build host.

Repeat 273 from the same 270 inputs. With the new symbol positions the
old lazy bucket pass raised Writer core-first 256-page modeled misses
from 889 to 890. Preserve chains containing dynamic UNO factories in
both private ordering passes. Verify every entry in such chains including
unreferenced ones. The 529 changed chains saved 1226 PLT comparisons,
with 18879 symbols and five corruption cases checked. Combined model,
relocations, 3201 file hashes, curl staging and launcher checks passed.
Manifest SHA256
83d98fabb7e63874ee0cdfb8423c457aa2a362b25ed253d82e5f057f83ef7d1f.
These host checks alone do not qualify this package on Solaris.

### Run 275 on QEMU SS2 at c9e59ba46

Solaris 2.5.1, CDE, 8-bit X, 4 MiB/s storage. Installation used 64 MiB.
The separate test guest had 16 MiB total. Each application ran alone
and reopened its saved file. All 17 content checks passed, including
Calc's 21 and 42 with formula, Writer's two paragraphs across pages
and Draw's 24 paragraphs. Against run 266 all 8 Calc and 7 Draw frames
matched. Four of ten Writer frames differed within 2 by 16 pixels,
consistent with a blinking caret. Physical qualification remains pending.

| Application | Guest reads MiB | Writes MiB | Peak sampled app RSS KiB | CPU s | Major faults |
|---|---:|---:|---:|---:|---:|
| Calc | 676.59 | 118.40 | 9636 | 53.368 | 89808 |
| Writer | 643.63 | 109.00 | 9580 | 52.823 | 86448 |
| Draw | 704.04 | 133.04 | 9396 | 60.653 | 95879 |

Across six launches, guest reads rose from 1925.69 to 2024.27 MiB
and major faults from 255587 to 272135. Opening and reopening accounted
for 84.12 MiB of the 98.58 MiB increase, including 60.00 MiB on reopen.
Swap reads rose from 508.34 to 537.11 MiB and libsofficeapp.so reads
from 470.25 to 498.55 MiB. Of 387.66 MiB of repeated core reads,
309.31 MiB occurred during opens and reopens. Font defaults fell from
366 to 84 KiB, including the index and en, zh-cn, hi and ar payloads.
File traffic alone cannot establish which locales were parsed.

Peak sampled RSS rose 28 KiB. CPU fell from 179.078 to 166.844 s,
including 11.596 s less on Draw save, which has varied across runs.
The updated visual references reduced six capture waits from about
539 to 17 seconds in aggregate. This changes guest idle time and
precludes attributing the paired differences to code changes alone.
Page down and return showed recurring target frames after approximately
3.06/2.04 s for Calc, 0.52/0.52 s for Writer and 2.54/2.02 s for Draw.
Sampling was roughly half-secondly and measures screen appearance only.
Sustained usability at 16 MiB remains unproven.

### Private C++ name model on the run 275 tree

Run `python3 lo-replay/media251/model-private-names251.py "$tree/libreoffice"`
from sunstorm/solaris with the staged tree. This host experiment changes
only in-memory copies. Seven-letter spellings retain the SysV hash, so
all bucket counts can use their original chains. The candidate set
uses selected class and namespace prefixes, unique strong core functions,
plain unversioned imports, and exclusions for literal names and collisions.

The run scanned 238 ELF images. The 4233 names involved 93 images and
preserved 32275 modeled core probes. All 15 combined core plus application
symbol and string page models improved at capacities 8, 32, 64, 128 and
256. At 64 pages Writer changed from 399 to 323 misses, Calc from 500
to 419 and Draw from 563 to 486. These exclude client-side cache effects,
other loader traffic, and application execution.

Keep this out of shipping packages. Changing private C++ spellings breaks
callers using the old names, including possible external modules or
computed runtime requests. The packaged scan cannot prove their absence.
No RAM, speed or physical storage saving has been established.

### Solaris history row reuse after run 275

Generate with history-demand251.py as in the run 270 overlay and run
`python3 check-history-demand251.py "$out/historyoptions.cxx"`.
The generated shifts reuse adjacent property sets only within the current
operation. Append passes the current order length to both movement helpers.
Toggle reads its own length. The unpinned movement loops remain unchanged.

Host checks passed 16899 truncation cases and 8512 insertion, prepend and
missing-item cases. The latter check distinct rows, ordering, lookup counts
and prepend flush counts. For a new list length n the insertion shift uses
n order lookups instead of 2n-1. Moving a pinned item from index i to the
front takes 2i+1 instead of 3i+2 including the search.

Cross-compiled with the existing SPARC history recipe. Both baseline
controls matched. The history object changed from 30744 to 30452 text
bytes and 1580 to 1604 data bytes with 118 BSS bytes unchanged. This
does not establish resident savings. Include mixed pinned and unpinned
lists, capacity changes, close and reopen in the next integrated guest
test. No new guest run or physical qualification for this change.

### Registry string reuse before decoding

Use the private run 128 inputs and the shared-text variant of the full
configuration build. This includes the compact map and font group changes.
Use its candidate/libconfigmgrlo.so as the configmgr input before component
indexing in the combined stage.

    bash "$media/config-node-build251.sh" "$base128" "$out" shared-text
    cd "$tree/libreoffice/share/registry"
    python3 "$media/check-config-text251.py" main.xcd writer.xcd calc.xcd draw.xcd
    python3 "$media/check-config-text251.py" GenericCommands.lazy WriterCommands.lazy CalcCommands.lazy DrawImpressCommands.lazy

The 31-unit SPARC builds matched byte for byte. The control link and
dynamic contract checks passed. Before staging the stripped candidate
was 505400 bytes versus 505392 for the previous font-groups input.
SHA256 e8dd04838148768a742749bd989f293daf8d80c4c15708b4515982dd37178d16.

The generated helper uses the existing per-parser arrays. It compares all
ASCII bytes with the cached UTF-16 units before sharing a reference.
Non-ASCII requests still pass through the XML decoder. The host test uses
a stand-in decoder and samples XML names and leaf values regardless of
schema type, resetting per component. It checks collisions, eviction,
embedded zero, lengths, multibyte inputs and decoder errors with ASan
and UBSan. In the run 275 XML samples the helper avoided 2186/5448 name
and 1106/2591 value conversions. Separate optional command samples avoided
4393/6818 and 1748/4570 respectively. These are synthetic conversion
counts. The application may never request some of these inputs.

Check real XML parsing, locale overrides, startup, edit, save, reopening,
first and repeat menu visits, CPU and paging in the next combined guest
run. No measured heap benefit or physical result yet.

### Private copies on first access to filter defaults

    bash "$media/config-node-build251.sh" "$base128" "$out" filter-leaves
    python3 "$media/check-filter-leaves251.py" "$out/configmgr/source"
    CPLUS_INCLUDE_PATH="$boost" python3 "$media/check-filter-leaves251.py" "$out/configmgr/source" --boost

This option includes shared-text. Each XCU parser retains at most one
private template snapshot for TypeDetection Filter and Types groups.
Only plain property leaves are shared. Access through a map cursor or
subscript takes a private copy before exposing a reference. Group copies
retain independent maps. Staticized configurations keep their original
clone behavior. No file, format registration or locale overlay is removed.

The SPARC control link and dynamic contract checks passed. Candidate
SHA256 ff802a276daa3df03c94d5d285cd69d9abcf78f6f5a834c0af6327c8b239fd04
is 505936 bytes, 536 above shared-text before staging. SPARC object size
probes confirmed unchanged node sizes of 16, 28, 28, 40, 48 and 68 bytes
for base, property, localized value, localized property, group and set.
Host ASan and UBSan tests used the generated map and snapshot code with
stand-in nodes and both standard and Boost containers. They exercised
isolation after parser destruction, mutation, failed cloning and retry,
iterators, insertion, erase, cached lookup and non-target templates.

In the staged 275 XML, 243 filters omit 854 ordinary template fields
and 185 types omit 529. This is a structural count. Discovery and later
reads can materialize them. Check configuration overrides, first and
repeat filter access, enumeration, format discovery, editing and saving
in the combined guest run. Cursor overhead, actual live objects and net
paging effects remain unmeasured.

### Run 282 on QEMU SS2 at 7c82e1822

Relink run 275 with the recent-list row reuse historyoptions.o in both
the inputs and link order. Use the filter-leaves configuration build,
including shared-text. Only libsofficeapp.so and libconfigmgrlo.so
changed in the 3201-file package. SPARC core input SHA256
7312cb2aaaea21bc7fb76e4ec5bd976081b655b7281e86a4b42a1bdd0dfde9cf.
Staged manifest SHA256
641fa09954f28cabc5e5c3daa0a6f04b6b2991b1aeb6afcaa0d62b05b79f5aa3.

Verified the installed tree after shutting down the 64 MiB installer.
Ran one application at a time on a separate 16 MiB Solaris 2.5.1 SS2
guest with 8-bit CDE and a 4194304 B/s cap. Retained the same screen
references as run 275. All 17 content checks passed. All 8 Calc and
7 Draw frames matched. Four of 10 Writer frames differed in 2 by 16
pixel regions consistent with caret blink. All 31 phases reconciled
against 342 file records.

| App | Guest read MiB | Write MiB | Peak sampled app RSS KiB | CPU s | Major faults |
|---|---:|---:|---:|---:|---:|
| Calc | 663.90 | 115.86 | 9828 | 53.600 | 86819 |
| Writer | 615.50 | 105.04 | 9676 | 54.053 | 83008 |
| Draw | 664.01 | 126.11 | 9796 | 60.632 | 88811 |

Versus 275, reads fell 80.857 MiB to 1943.41 MiB, including 26.836
less swap and 20.809 less core traffic. Opening and reopening accounted
for 49.24 MiB of the decline and scrolling for 12.79 MiB. Major faults
fell 13497 to 258638. CPU rose 1.441 s to 168.285 s and peak RSS rose
192 KiB. Peak brk fell 32 KiB to 7304 KiB. Read volume still exceeded
run 266. A single comparison cannot isolate individual changes.

Guest marker intervals for open/reopen were 132/140 s Calc, 152/128 s
Writer and 144/200 s Draw. These include harness waits. They do not
establish input readiness or hardware speed. The paired scrolling
capture windows ended at 2.54/2.03 s, 0.52/0.52 s and 2.05/2.03 s
respectively. High paging remains unresolved. This run did not exercise
mixed pinning, all filters, locale overrides or missing providers.
Physical checks remain pending. Both private overlays checked clean and
were removed with the ISO after shutdown.

### Cairo glyph scratch storage and font cache ownership

The run 282 map uses text-read251.o. Apply glyph-run251.py to the
generated text-read251.cxx after the 8-bit synchronization overlay as in
text-read251.sh. Compile with the same native-ui251 flags. Replace only
that object in both the run 282 inputs and order script, then relink.

    c++ -std=c++17 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all \
        check-glyph-run251.cxx $(pkg-config --cflags --libs cairo fontconfig) -o test-run
    ./test-run
    python3 check-cairo-faces251.py text-read251.cxx

With Cairo 1.18.4 on the host, 65536 direction masks, 252 length and
selection tests and 240 A8 raster pairs passed. Check array allocation
counts through 16 glyphs and horizontal runs through 64. A diagnostic
test teardown initially retained Fontconfig globals. The test now
finalizes Fontconfig after releasing Cairo state and passes leak checks.
The extracted renderer cache retained eight references on clear using
the control. The candidate released all eight while preserving the live
context and released a subsequent entry on destruction.

The SPARC control matched text-read251.o byte for byte. The candidate
replaces the unconditional 256-glyph reservation with 16 inline slots.
The compiler reports 832 versus 448 bytes of static stack for this
function. Object text, data and BSS total 6705 versus 6526 bytes.
The combined core linked with unchanged dynamic contract and SHA256
f008a48f8bd6fd047711eda6b4dcdd44747c56d8da96ffdea1536ff7cd6dc60f.
No guest or hardware result yet. Check real font faces, cache clear,
vertical layout, long selections, scrolling, shutdown and paging with
the other rendering changes. Host A8 checks cover batching and positions
and cannot qualify X output or imply a reduction in resident memory.

### Build 284 private Cairo budgets

In an empty host scratch directory use the same unpacked Cairo input as
the cross-build. The diagnostic script temporarily edits this private
copy, restores it and rebuilds. Use the project's pinned Ninja target.

    mkdir source
    cp -R "$c"/{src,meson.build,meson.options,version.py,meson-cc-tests,util,boilerplate} source/
    mkdir source/subprojects
    cp source/src/cairo-scaled-font.c original.c
    meson setup native source --wrap-mode=nofallback --buildtype=release -Dtests=disabled \
        -Dglib=disabled -Dxlib=disabled -Dxcb=disabled -Dfontconfig=enabled -Dfreetype=enabled
    ninja -C native src/libcairo-lo.so.2.11804.4
    python3 "$media/cairo251/check-glyph-budget251.py"

Each triple reports pages, idle scaled fonts and cumulative glyph slot
allocations. All six alternate settings reproduced the original A8
pixels over three passes of 95 positioned glyphs at 8, 16, 24, 32 and
96 sizes. Select 96 pages and 32 idle scaled fonts. This kept all 3040
slots across three passes at 32 sizes. With only 24 idle fonts all 3040
slots were rebuilt on every pass. At 96 sizes the chosen setting kept
96 pages and 32 idle fonts versus 288 and 94 originally. It allocated
27360 slots versus 9120 over those three passes. This is a CPU risk for
large font working sets. Live referenced fonts are outside the idle limit.

Run one-font.sh in separate clean cross-build directories with the same
flat X11 inputs and banded compositor as 197, first without options and
then with --bounded-glyphs following the two paths. The original shared
Cairo matched 197 byte for byte. The scaled-font object control matched
the original compiler input to the link. The candidate preserved its
dynamic interface and the private Fontconfig library matched. The SPARC
size object reported 208 bytes per glyph, 6680 per 32-glyph page and
448 for the base scaled font. Nominal page storage drops from 3420160
to 641280 bytes. This excludes image data, paths and other allocations.
Cairo cache freezes may allow temporary growth. No measured RSS saving.

For the run 282 staging command use the c2124619a renderer core and
replace only shared/libcairo-lo.so.2 in a private copy of the shared
font inputs with the bounded build. Before staging its SHA256 was
3cc17b78634344df80badf5694be743df51bbffd988e6c68a1400b9b23d14381.
Only Cairo and the core changed across the 3201 final files. Relocation,
dependency, curl, launcher and manifest checks passed. Manifest SHA256
9b2533b9252e0fe247e4d892e1cf2aa9f051e10e287ee84bf9f5d803da38385d.
Check repeated redraws, font switching, cache release, CPU, heap and
paging in combined emulation. Hardware verification is outstanding.

### Run 284 on QEMU SS2 at cb45a87e8

Verified the 284 manifest and all 3201 installed files. The 64 MiB
installation guest shut down before starting the independent 16 MiB test
guest on Solaris 2.5.1 with 8-bit CDE and 4194304 B/s storage. Used the
same navigation references as 282. Both images checked clean and were
removed with the ISO. Retained traces and application captures.

All 17 content probes passed. Reconciled 31 phases and 343 file records.
Against 282 all eight Calc captures matched. Six Writer and one Draw
capture differed only within 2 by 16 or 2 by 17 pixel rectangles,
consistent with blinking carets. Draw reopened showing page 1 of 24.

| App | Guest read MiB | Write MiB | Peak sampled app RSS KiB | Sampled CPU s | Major faults |
|---|---:|---:|---:|---:|---:|
| Calc | 649.57 | 115.57 | 9368 | 50.545 | 77098 |
| Writer | 605.52 | 103.69 | 9588 | 50.010 | 73725 |
| Draw | 664.64 | 129.67 | 9556 | 70.173 | 89104 |

Guest reads fell 23.677 MiB to 1919.734 MiB including 503.590 MiB swap
and 467.535 MiB core. Cairo, Pixman and Fontconfig together changed from
69.527 to 69.473 MiB. Editing and scrolling combined rose from 206.519
to 214.051 MiB. Peak sampled RSS fell 240 KiB while peak brk stayed at
7304 KiB. Opens and reopens took 160 to 201 seconds between harness
markers, including waits. Page down and return visual sample windows ended
at 2.55/2.55 s Calc, 0.53/0.53 s Writer and 2.54/2.05 s Draw.

Use report phases excluding both exit labels for each app to check the
shutdown sensitivity. Exit samples fell from 116 to 76, accounting for
15595 of the 18711 fewer sampled major faults. Excluding exits, CPU
rose from 150.921 to 160.270 s and faults fell from 220372 to 217256.
Draw save changed from 3.935 to 10.272 s CPU. cpu-bursts251.py flagged
12-second sampling gaps at Draw save sample 405 and Writer save sample
427. Save variability predates this build. No isolated causal attribution
or demonstrated speed gain. Actual cache occupancy, diverse font sizes,
vertical text and explicit cache eviction remain untested in the guest.
Physical performance and comfortable 16 MiB operation remain unproven.

### Batch 285, UNO discovery on SPARC

Apply service-storage.py and service-names.py in that order to a fresh
cppuhelper/source tree. Rebuild servicemanager, defaultbootstrap and
shlib at -Os with function sections as in batch 123. Substitute those
objects in both split and order.ld for the batch 147 registry provider link.
The control reproduced the batch 147 helper byte for byte. Run 284's
installed helper differs from that control at 304 bytes within the first
5676 bytes. Use the normal staging process for the next integrated run.

Both links passed -z defs and -z text. Dynamic exports matched, and
the staged SAL defines all three additional UDK_3_0_0 imports
(rtl_string_acquire, rtl_string_new and rtl_string_newFromStr_WithLength).
The stripped helper changed from 1051768 to 1051760 bytes.
Parsing both staged services.rdb files with ElementTree found 799 ASCII
constructor names totaling 43753 bytes. The new reader avoids temporary
UTF-16 copies for these symbols and shares literal loader and environment
strings. Check non-ASCII, empty and malformed attributes, service resolution,
first use and repeated startup paging in the combined qualification.
No guest or physical RAM or latency improvement measured yet.

### Batch 286, shared component registration

Repeat the batch 285 build with the new service-storage.py. The three
SPARC objects and ordered registry-provider link succeeded. Dynamic
exports matched 285, the rtl_string_acquire import disappeared and
the stripped helper grew from 1051760 to 1051832 bytes. The initial
post-link reporting shell had an unmatched quote after the link.
Rechecked the completed library and class dumps separately.

SPARC GCC -fdump-lang-class shows Implementation shrinking from 64
to 40 bytes and its make_shared allocation from 104 to 80 bytes.
The shared immutable Registration is 32 bytes. For 871 implementations
in 128 XML components in the two run 284 registries, the model saves
16808 bytes excluding allocator overhead. Legacy and dynamic entries
with private registrations can cost 8 more bytes each. Neither the
model nor the host checks establish an RSS saving.

Run python3 media251/check-service-names251.py from lo-replay.
The generated name container passed repeat enumeration, duplicates
and empty entries. The host probe uses stand-ins for references and
the decoder to check registration identity, source lifetime, ASCII
ownership, empty input, decoder selection and exception propagation.
Exercise actual RTL reference lifetimes, legacy registration, removal,
first use and reloading in the integrated Solaris evaluation.

### Core read concentration on the archived 284 workload

Run core-traffic251.py with the same arguments as 264 and --heat
in place of --repeat. Count reads per file-aligned 8192-byte range
within each section. Split boundaries exactly. Exclude unassigned
bytes from the ranked rows after checking them against the section
accounting. Ranges may contain parts of more than one section.

For section-only analysis here the link input contained one range
covering .text with its SHA256, without individual object attribution.
The original --repeat output reproduced byte for byte after adding
--heat. A host fixture split a section across ranges with an intervening
gap before the next section and recovered 36 and 165 bytes respectively.

| Section | Ranges read | Bytes | Busiest 64 ranges in bytes |
|---|---:|---:|---:|
| .text | 926 | 234713812 | 52240384 |
| .dynstr | 131 | 90361024 | 55885824 |
| .rodata | 287 | 83446880 | 46977024 |
| .dynsym | 38 | 33708168 | 33708168 |
| .hash | 18 | 14107056 | 14107056 |

Of 490246144 core bytes, 372887552 were repeated sector reads within
the same application and phase. These include read-ahead. The three
lookup tables account for 138176248 bytes overall. This does not
measure how often ld.so.1 actually consulted them.

A scratch dynstr experiment moved strings off 4096-byte boundaries by
filling gaps with whole names from the following page. Moving all 155
eligible strings regressed some client models. Restricting to frequently
visited names and checking all ten lookup-clients251.py streams at five
capacities left six accepted moves with at most 13 misses saved per
model. Leave the current layout unchanged.

### Batch 288, reuse successful local component handles

Repeat the ordered 286 link with service-storage.py applied before
service-names.py as in replay.sh. Apply to a fresh cppuhelper/source
including shlib.cxx and loadsharedlibcomponentfactory.hxx. SPARC builds
of servicemanager, defaultbootstrap and shlib succeeded. The linked
helper grew by 24 bytes to 1051856 bytes, with matching dynamic exports
and no new imports. Both OSL symbol APIs are defined in the staged SAL.
The registration now holds two additional target pointers (8 bytes),
1024 additional bytes across 128 components before allocator overhead
and storage for the expanded paths of components actually loaded.

Keep successful module handles for the same process lifetime as the
upstream release() call. Reuse requires a matching expanded URI within
one registration. A concurrent first load may still repeat the open.
Do not hold the manager mutex during loading, lookup or environment mapping.
Each new constructor still requires its own symbol and mapping. Use the
ordinary OSL UTF-16 path for non-ASCII or embedded NUL. No preloading.

Run python3 media251/check-service-names251.py from lo-replay. Host
stand-ins exercised the generated loader with two symbols on one handle,
failed open, mapping failure, missing symbols on borrowed and owned
modules and non-ASCII and embedded-NUL dispatch. Actual Solaris concurrent
first use, registry removal, path changes and paging remain unqualified.

Refresh the replay manifest for this script and the already committed
drawing-buffers.py (3619e7348), font-demand.py (c9e59ba46) and
xml-stream.py (e553f5d47). The original verifier stopped at the drawing
digest. Run python3 verify-source.py from sunstorm/solaris on the source
snapshot with the updated inputs. This verifies recipe integrity and
syntax only.

### Batch 289, separate creation of interaction handlers from dialog loading

Use bash interaction-demand251.sh OUT CORE with a fresh absolute output
directory and the 283 SPARC libsofficeapp.so. The generated class uses
the upstream UUI interface, service information, argument parsing and
property names. It retains the parent and context locally. On first
request it loads the adjacent libuuilo.so and constructs the actual
handler. It delegates both request methods and subsequent initialization
and property updates. A missing module or entry raises a runtime error
at first request. The module stays loaded on success. Other UUI services
retain their original registrations and can independently load libuuilo.so.

For the integrated tree repeat 284 with 288's helper in the libraries
directory and --interaction-handler OUT/libsstinteraction.so. Only that
new library, the helper and services/services.rdb changed. The 64532-byte
entry exports sst_interaction_handler_v1 and has no link dependency on
the 277960-byte dialog provider. Read traffic in 284 included 2572 KiB
for libuuilo.so across the three initial open phases. This does not show
whether each caller requested a prompt or another UUI service.

Run python3 check-interaction-demand251.py /src/uui/source/interactionhandler.cxx
with the 284 and 289 program/services/services.rdb paths as the next
two arguments. One implementation moved, preserving all three aliases
and registration order. Three malformed inputs were rejected. The host
test uses doubles for UNO and module loading with the generated dispatch
code. It covered absent module and symbol, initialization failure and
retry, two request methods, separate handlers and repeated use.
The SPARC link, 226 office and 16 SDK image audit, transfer bridge,
3202 installed file hashes, six host launcher cases and source checks
passed. Manifest SHA256
36a9394b8419ee7b0eae95e23a0fb8be0cd8acc487680d70f77e3ff359546f58.

Pending integrated Solaris checks include actual provider mappings on
unused and repeated paths, prompt parenting and changes of parent,
request exceptions and cancellation, missing provider, document operations,
RAM, first-use latency, paging and CPU. No guest or hardware gain claimed.

### Batch 290, XML security backend on first operation

In an empty cross-build directory run python3 "$media/xml-operations251.py"
with the absolute 219 laboratory directory (commands, desktop251.py,
readonly-frames251.ld and second/candidate) and the absolute shared
198 libstdc++.so.6. The stock xsecctl object and 219 service both
reproduced byte for byte. Keep 219's signed, supplied stream, PDF and
OOXML handling. Move the XML wrapper allocation itself to the provider.
Use the original C++ declarations for the other five operations and
keep the client dispatch symbols local. The new 4632-byte provider
imports all six functions from libxsec_xmlsec.so. Only the versioned
entry is exported. A missing module or incomplete table raises a UNO
runtime exception at first use. Keep the module through shutdown for
wrapper lifetimes and the existing deInitXmlSec call.

Stage 289 with --xml-operations pointing at that build directory.
The installed libxmlsecurity.so and libsstxmlops.so were the only
manifest changes. Following DT_NEEDED from libxmlsecurity.so dropped
libxsec_xmlsec.so, libnss3.so, libsmime3.so, libnspr4.so, libplc4.so,
libplds4.so and libnssutil3.so. Including the 2992-byte service growth,
the sum of reachable suite file sizes decreased by 2551764 bytes.
This describes one loader path. Other users can still require those
libraries. The package itself grew. Do not count this as resident memory.

Run python3 check-xml-operations251.py from media251. Host doubles
checked nine unavailable or incomplete provider cases, retry, all
operations and exception propagation. Repeat 219's check-verify-context251.py
on the upstream documentdigitalsignatures.cxx (64 control and 64
candidate cases passed). The staged audit rejected both removal of
libsstxmlops.so and substitution of libsstinteraction.so in a private
copy. The full 227 office and 16 SDK image audit, all 3203 hashes,
transfer, launcher and source checks passed. Manifest SHA256
37376c199b22696c67d053f2d20ebf8ca9ab66e184ab28a88d3ac06f2fbbb0a8.

Pending integrated checks include actual mappings and cost before use,
first and repeated certificate and signature requests, missing provider,
signed and unsigned ODF, invalid signatures, scripts, encrypted packages,
OOXML and PDF, exception presentation and teardown. No signature validity,
guest performance or physical hardware result follows from these host tests.

### Run 290 on QEMU SS2 at f23dd048b

Installed the combined 290 package on Solaris 2.5.1 in a private 64 MiB
guest and checked all 3203 files before and after installation. Halted
the installer before the 16 MiB run with a 4194304 B/s disk limit.
Both sessions reported 8 planes. Repeated 284's workload and navigation
references. Compared 31 phases and 335 file records with the archived
traces. Both disks checked clean and were removed along with the ISO.

| Application | Guest read MiB | Write MiB | Peak sampled app RSS KiB | Sampled CPU s | Major faults |
|---|---:|---:|---:|---:|---:|
| Calc | 667.36 | 117.67 | 9824 | 54.737 | 88007 |
| Writer | 635.02 | 108.50 | 9516 | 54.236 | 85500 |
| Draw | 659.00 | 127.96 | 9512 | 61.467 | 85489 |

All 17 content probes passed including Calc's 21 and 42 and formula
of:=[.A1]*2, two Writer paragraphs and 24 Draw paragraphs. Pixel
comparisons against 284 matched 8/8 Calc and 7/7 Draw frames. The only
differences in 5 of 10 Writer frames were 2 by 16 pixel inversions
consistent with a blinking caret. The down and return observation
windows ended at 2.54/2.03 s Calc, 0.52/0.51 s Writer and 2.06/1.54 s
Draw. Open/reopen marker intervals including harness waits were
176/164, 124/156 and 188/209 seconds respectively. QEMU host page-ins
were zero, with host swap activity in both runs.

No reads attributed to libuuilo.so, libsstxmlops.so, libxsec_xmlsec.so
or the private NSS stack. The new interaction entry read 2719744 bytes
and the signature service 2674688. This cannot prove unmapped status
or certify first-use functionality. Separate actual prompts, certificate
operations, signed documents and provider failures still need testing.

Relative to 284, total guest reads rose 41.652 MiB including 18.766 MiB
more swap reads. Active reads rose 38.305 MiB, including 16.109 more
from swap and 11.992 more from libsofficeapp.so. Startup alone rose
38.921 MiB. Interaction reads fell 1.937 MiB. Active CPU fell 6.687 s
but Draw save alone fell 6.183 s and has varied before. Including exits,
CPU fell only 0.288 s. Of 19069 additional major faults, 12353 occurred
during shutdown. Peak sampled application RSS rose 236 KiB on Calc
save. The sampled brk peak rose 64 to 96 KiB on every open and reopen,
and the suite peak rose from 7304 to 7384 KiB. Investigate the common
heap increase before attributing these changes to any individual patch.
Sustained usability at 16 MiB and physical performance remain unproven.

### Repeated text reads by object for QEMU SS2 run 290

Use the run 244 map extraction with the glyph283 core.map and matching
libsofficeapp.so, text offset 0x60eb8c and size 0x2546ff8. The text SHA256
is a47841289a7176d4a80b01103a01edc7b6e2d88129ff1a260c87bd8e045c3625.

    python3 lo-replay/ss2-16/core-traffic251.py ufs290.tsv "$vm" "$install/tree/libreoffice/program/libsofficeapp.so" full290.txt --repeat-objects >objects290.tsv

Exclude [outside] when summing code. First reads count each sector once
per application and phase. The tool checks first and total object bytes
against .text independently. The previous --repeat report matched byte
for byte. Of 388911104 repeated core bytes, 189754560 overlapped text.
Open and reopen accounted for 152512316 repeated text bytes across 1584
object paths. The largest ten together accounted for 16010348 bytes,
led by sfxbasemodel.o (2627368), motif-builder251.o (2367668) and
window.o (1795720). Includes read-ahead. These are file overlaps and
cannot establish which functions executed or predict savings from
moving any one object. No new guest run or runtime changes.

### Parser-local registry string reuse after run 290

Build with config-node-build251.sh using the 128 inputs and filter-leaves.
Only generated valueparser.cxx changed against the 281 build. The 31-unit
SPARC rebuild reproduced the 498968-byte control and passed the dynamic
contract check. Before staging the candidate is 506240 bytes (+304),
SHA256 4e48b3dc9601ca534703cfa41808d10d66150a142ba3c766f36977c721976eb7.

Run check-config-text251.py from media251 against the following globs
expanded in run 290 share/registry. The host ASan and UBSan harness resets
per component, validates returned strings against independent decoding,
and checks malformed input, exact hash collisions and eviction order.

| Input | Prior name hits | New name hits | Prior value hits | New value hits |
|---|---:|---:|---:|---:|
| *.xcd res/*.xcd | 3557/7627 | 3950/7627 | 1495/3814 | 1559/3814 |
| *.xcd res/*.xcd *.lazy | 10077/17663 | 10620/17663 | 4548/10698 | 4731/10698 |

Four-way buckets use the same 64 name and 128 value slots. The second
row includes optional files regardless of application. These synthetic
streams count avoided conversions, not retained heap bytes. Additional
probes and reference moves have a CPU cost. Compare startup, overrides,
first and repeat filter access, paging and CPU in combined qualification.

### Sparse window state, UI labels and application factories

The filter-leaves build from 128 now includes the parser cache and
shares untouched ordinary defaults for three more template families.
Use check-filter-leaves251.py on generated configmgr/source with and
without --boost. Both host ASan and UBSan runs passed for all five
families including switches between distinct schemas with the same
qualified name. The initial extended test renamed a cached stand-in in
place and failed its unrelated-template copy count. GroupNode sets its
name at construction or copy. The test now supplies a distinct unrelated
object and retains the original expected copy count.

The 31-unit SPARC build reproduced the 498968-byte control and passed
the dynamic contract check. The combined library is 506640 bytes before
staging (+400 from parser-only), SHA256
4ee85a8e9b2d655299eb776fe2aafb23fa8d453a08699d2d95a5f1c176e94a27.

Count direct ordinary template properties absent from each replacement
entry in the run 290 registry. WindowStateType has 17 such properties.
Writer omits 1019 across 70 entries, Calc 828 across 56 and Draw 1075
across 72. Setup Factories omit 100 across 21 entries. GenericCommands,
WriterCommands, CalcCommands and DrawImpressCommands together omit 4932
LabelType properties across 2231 entries. These optional command files
had no attributed reads in run 290. Do not count them as startup savings.

Property access still detaches shared defaults. Snapshot construction
and small sets may cost more than eager copies. Check toolbar visibility,
window state persistence, first and repeat command access, factory
overrides, heap and paging during integrated guest qualification.

### UNO constructor name storage after run 290

Regenerate service-storage.py then service-names.py on the upstream
cppuhelper sources. Rebuild the three units and link as for 288. The
regenerated sources matched the compile inputs. Both SPARC class dumps
show 40 bytes for Implementation. The stripped library grew by 168 bytes
to 1052024, SHA256
d52ea175f0df0e440a2606d92138cd57ac7f994329eedb02454effaf29a5357f.
Defined exports matched. The three additional rtl_string imports
(acquire, ensureCapacity, newReplace) have matching versions in SAL.

Run check-constructor-names251.py with the staged program directory.
On run 290 inputs the host ASan and UBSan probe checked 871 registrations
twice including absent constructors. Of 799 symbols, 459 matched the
ASCII stem exactly, with or without _get_implementation. Their 27323
payload bytes need no retained symbol string. All other names keep their
original bytes. check-service-names251.py passed the registration, loader,
missing symbol, mapping failure and enumeration probes. Source digests
and script syntax passed on the combined recipe snapshot.

The payload count excludes headers and allocation rounding. Parsing
still creates temporary strings and first lookup reconstructs compact
symbols. Measure startup, first and repeat provider use, missing providers,
CPU, heap and paging together with the configuration changes.

### Single-provider storage and parser reuse

Rebuild the three cppuhelper units and link as for 288 after applying
service-storage.py then service-names.py. The candidate SHA256 is
9991ba7f96aa60a37d8b3b45735afc8bc1426d9d1a80871a39cc4f6465b3ac34
(1052816 bytes, +792 over the compact constructor build). Using a
standard vector for multiple providers removed four Boost exception
symbols. Using boost::container::vector preserved all defined exports
and introduced no new imports.

SPARC class dumps give 12 bytes per Providers value versus 20 for
small_vector with one inline entry. Across both staged run 290 RDBs,
706 of 738 distinct (element kind, name) pairs have one provider.
The 5904-byte difference in map value sizes excludes allocator rounding
and separate vectors for the 32 multiple-provider names. For 138 child
names identical to the implementation name the ASCII span comparison
also avoids temporary decoding. Other names use the existing decoder.

Run check-providers251.py with Boost on the host include path. ASan and
UBSan passed for 35 combinations of ordered append, duplicates, copied
snapshots, removal down to empty and final reference release. The
service-name and loader checks, recipe digests and syntax passed.
Exercise dynamic registration, enumeration and disposal in the combined
guest campaign. Net RAM, paging and CPU effects remain unmeasured.

### Repack SPARC text across page boundaries after 290

Use the unstripped glyph283 renderer core with its map, order.ld and
inputs, and the same all-phases.tsv masks as 265. From media251 run

    python3 check-phase-boundaries251.py
    python3 check-phase-groups251.py
    python3 phase-boundaries251.py "$base" "$trace" "$out/order.ld"
    cp "$base/inputs" "$out/"
    (cd "$out" && bash "$base/link.sh")
    python3 phase-boundaries251.py "$base" "$trace" "$out/order.ld" "$out/core"

Alternate disjoint adjacent 4 KiB page pairs. Exchange or rotate variable
length sections through a contiguous run crossing the pair boundary.
The union of phase masks in each pair is fixed. Reject any new phase
in the intersection, including occupants outside the movable interval.
Then repeat the equal-length group exchanges from 265.

Both synthetic suites passed including 100 randomized boundary cases.
The first boundary pass sequence removed 59 modeled phase pages and
group exchanges another 45. Subsequent cycles made no changes. The
31-phase sum fell from 12717 to 12613 with no phase increase. This
counts pages overlapping profiled functions once per phase, without
measuring repeated reads, CPU time, peak residency or actual savings.

The combined link matched planned addresses, selectors and function
inventory. All 18876 dynamic symbol entries, dependencies and SONAME
matched. Both stripped files were 57380472 bytes. Candidate SHA256
676283665415bbfdd9c9ab1e83b30458dd4efd4a2788582c2d3023888ce82a7a
before the usual lookup layout and staging. Include with configuration
and service changes in the next integrated measurement.

### Run 297 on QEMU SS2 at 49e38c439

Stage as 290 with the combined filter-leaves library, compact provider
index and repacked core from the preceding sections. Repeat lookup-layout,
lookup-demand and lookup-reuse on the new raw core. Only libconfigmgrlo.so,
libuno_cppuhelpergcc3.so.3 and libsofficeapp.so changed (+1664 bytes
combined). Manifest SHA256
4de7f86c4f309cdc77be5807f1c89a0f06b052001ea0c87b806d78f004d53d95.
All 3203 hashes, relocation checks, loader, launch and curl checks passed.
Verified files and execute bits on disk after the 64 MiB installer halted.

Separate 16 MiB Solaris 2.5.1 SS2 guest, 8-bit CDE, 4194304 B/s cap,
one application at a time. Compare with 290 using report-suite251.sh.
Guest I/O and application CPU, peak RSS and major faults cover the full
open, edit, navigation, save, exit, reopen and exit workload.

| Application | Read MiB | Write MiB | RSS KiB | CPU seconds | Major faults |
|---|---:|---:|---:|---:|---:|
| Calc | 674.68 | 120.26 | 9536 | 55.032 | 88815 |
| Writer | 613.66 | 105.19 | 9768 | 51.985 | 82467 |
| Draw | 645.69 | 125.38 | 9564 | 60.230 | 87521 |

All 17 content probes passed. Pixel comparisons matched 8/8 Calc, 8/10
Writer and 6/7 Draw. Three differences were two pixels wide and 16 or
17 high, consistent with blinking carets. Down/back visual observation
windows were about 1.5-2.1 seconds in Calc, 0-0.53 in Writer and 2.0-2.55
in Draw. No reads attributed to libuuilo, libsstxmlops or libxsec_xmlsec.

Against 290 the suite read 27.359 MiB less including 6.043 MiB less swap.
CPU decreased 3.193 seconds but major faults decreased by only 193.
Peak brk fell by 72 KiB for Calc and Writer and 64 KiB for Draw. Calc
reads increased 7.318 MiB. Shutdown major faults rose by 3362, offsetting
most of the active reduction of 3555. This single comparison does not
isolate any patch. Sustained 16 MiB usability remains unproven. Both
private disks checked clean and were removed along with the ISO.

### Shutdown sample coverage for 290 and 297

Run check-phase-cost251.py with the 297 guest results and repeat
report-suite251.sh with 290 and 297. All six process streams passed
synthetic checkpoint and rejection checks. File, phase, traffic and
original comparison rows reproduced byte for byte. The comparison now
appends coverage for each exit. Host intervals include automation waits.
Guest spans use the sample preceding shutdown and the last successful
poll. Neither clock is used to estimate missing process counters.

Draw reopen exit accounts for 3203 of the 3362 additional sampled major
faults. The 290 reference has 12 exit samples over 12 guest seconds,
zero virtual size change, and 571 faults in the final sampled interval.
297 has 20 over 20 seconds, -3712 KiB and 274 faults in the last interval.
All other exits in both runs recorded virtual size reductions of 3476
to 3716 KiB. Host checkpoint intervals for these two Draw exits were
23.56 and 23.64 seconds. Guest reads fell from 49524736 to 49492992
bytes. The earlier process sample may have missed late teardown. Do
not infer a shutdown regression or extrapolate the absent tail.

Against 284, 297 active guest reads increased 15.479 MiB including
11.309 MiB of swap, while sampled active CPU fell 10.384 seconds.
The improvement versus 290 does not establish a sustained paging gain.

### Width-aware 8-bit compositor strips after 297

Use the run 284 flat X11 directory and original bands251.o as the
control. To regenerate that object use bands251.py and paint-bands251.inc
from 635d09ef6. In a fresh directory with an empty shared build folder:

    python3 "$media/check-paint-bands251.py"
    (cd "$cairo/builddir" && python3 "$media/bands251.py" "$scratch")
    (cd "$scratch/shared" && bash "$media/cairo251/one-font.sh" "$flat" "$control" --bounded-glyphs "$scratch/bands251.o")

The first link supplied the candidate object to both builds, correctly
failing the flat.so control comparison. The fourth argument substitutes
the new object only for the shared build. The original control then
matched, the candidate reproduced, and the 284 Fontconfig file matched.
SPARC Cairo dynamic symbols, dependencies and size (1086592 bytes)
were unchanged. Shared candidate SHA256
a7237e302b7010b7ad38acf0b92ba9b3b87c38b9e036d952729a2f02964dd120.

For the five existing solid drawing paths and eligible paired paints,
use 8 to 64 rows, targeting up to 96 KiB per converted surface through
3072 pixels. At 1152 pixels the paired RGB payload drops from 576 to
144 KiB for a full strip. This excludes X images and other allocations.
A 900-row paired repaint now takes 57 strips instead of 15. Check CPU
and X traffic as well as peak heap, paging, clip edges and text on the
next combined guest run. The host ASan/UBSan check covered widths
1 through 32767 and matched 13 clipped, translated Cairo image pairs.
It does not exercise the Solaris Xlib backend.

### Full-coverage 8-bit strip uploads

Repeat the width-aware SPARC build using the same original compositor
object in the control. Run check-paint-upload251.py and
check-paint-bands251.py from media251. The new shared Cairo file has
SHA256 7af686b356a99f54adc98ba4b4134b62f03883c1c2c694a407214d763666cb40.
Control, Fontconfig, dynamic symbols, dependencies and library size
matched. The compositor references the private Cairo clip containment
and Xlib image upload functions.

The direct upload requires the existing distinct 8-bit drawable,
integer translation and bounds checks plus a non-SHM PseudoColor
destination, matching opaque RGB24 image dimensions, SOURCE or OVER
and full clip coverage of the strip. Keep the destination palette
conversion. Upload errors release the source and propagate without retry.

The host sanitizer probe ran the actual strip loop with instrumented
mapping and clip stand-ins. Both full replacement cases at 1152 by 900
used 57 source mappings and zero destination mappings. Clipping the
first strip required one destination mapping. SHM, other visuals,
non-RGB24 and other operators required all 57. Upload and release
errors stopped on the first strip. The 13 native image comparisons
also passed. These checks do not measure X server traffic or verify
Solaris pixels. Check partial redraws, source retention, CPU and paging
with the next combined SS2 workload.

### Convert only the requested Xlib upload rectangle

Run flat-upload251.sh in fresh scratch with the original /tmp/bands251.o
from the 635d09ef6 recipe. Use this scratch directory as the flat input
to one-font.sh with the original compositor control, --bounded-glyphs
and the opaque strip candidate object from 520dc461f. Both controls
passed. The shared SPARC Cairo file has SHA256
d3e329d749fc55839777bf3e3c48f67b3b82944b8ab06907d519f9a542e730d2.
Fontconfig bytes, dynamic symbols, dependencies and stripped Cairo size
(1086592 bytes) matched the previous combined link.

For in-bounds native RGB24 and ARGB32 to 8-bit PseudoColor, convert
the requested rectangle into a padded ZPixmap and reset XPutImage's
source origin. Keep destination placement and flat palette lookup.
The shared cleanup now returns the existing status on allocation,
visual and GC failures. An earlier version emitted a SPARC memcpy per
pixel. The final object has none in draw_image, and preprocessing under
the real Ninja flags selected big-endian RGB offsets 1, 2 and 3.

Run check-flat251.py, check-flat-rect251.py, check-paint-bands251.py and
check-paint-upload251.py. The host palette probe compared 522 clipped
rectangles per byte order with an independent linear scan including
duplicates, negative strides, unaligned data and zero row padding.
The full strip still requires its complete index buffer. Only partial
uploads reduce that allocation. Actual Xlib traffic, visual equivalence,
CPU and paging remain for combined guest measurement.

### Packed 8-bit Xlib palette readback

Repeat the rectangle upload build with flat-read251.inc alongside
flat-upload251.py. In the visual conversion branch read zero-offset
8-bit ZPixmap indices directly using the actual padded row pitch.
Use the current visual colors without a second table or per-pixel
XGetPixel calls. Other layouts retain the original conversion.

Run check-flat-read251.py using native libX11. ASan and UBSan passed
72 XInitImage cases with XPutPixel inputs and XGetPixel references.
Both byte orders, three padding sizes, unaligned data and independent
output strides matched. Unsupported layouts, short strides and absent
visual data were rejected. The rectangle and palette probes also passed.

Control links, Fontconfig bytes, dynamic symbols, dependencies and size
matched. Raw shared Cairo SHA256
61268e4c7555a43a2dc079952ca0a145ab7d8392fecc1c1f31dfc4607df66671.
Repeat 297 staging with this shared Cairo. Only libcairo-lo.so.2 changed
in the 3203-file installation. Manifest SHA256
9eabd9ac59fcd07e6e16f5412b3cffb7dcc96466047e0e82d5e237ae80b24cae.
Source digests, script syntax, package hashes, launch controls and
mixed-client checks passed. The XImage probe uses host Xlib without a
display. Solaris frame equivalence, CPU and paging remain unmeasured.

### Run 302 on QEMU SS2 at 8a378c884

Use the 3203-file packed readback package above. Installed execute bits
and hashes matched on the halted 64 MiB installer disk. Use the same
separate Solaris 2.5.1 SS2 guest configuration as 297, 16 MiB physical,
8-bit CDE, 4194304 B/s, one application at a time. Compare with 297
using report-suite251.sh. All 31 phases and 337 file records reconciled.
Both guests exited and their checked overlays and ISO were removed.

| Application | Guest read MiB | Guest write MiB | RSS KiB | CPU seconds | Major faults |
|---|---:|---:|---:|---:|---:|
| Calc | 666.44 | 119.10 | 9680 | 55.301 | 87183 |
| Writer | 613.12 | 104.27 | 9788 | 55.517 | 82239 |
| Draw | 653.83 | 125.51 | 9764 | 60.718 | 88191 |

The last three columns use process samples through the final poll.
All 17 content checks passed. Identical frames were 8/8 Calc, 5/10
Writer and 6/7 Draw. Each remaining comparison differed only in a
2x16 or 2x17 rectangle with inverted colors within two channel values,
consistent with caret blinking.

The six down/back phases used 3.321 CPU seconds versus 4.373, but read
21438464 guest bytes versus 19834880. Draw down/back visual windows
were 1.52-2.04 and 1.02-1.54 seconds versus about 2.03-2.55 for both.
Writer down moved from 0-0.52 to 0.50-1.03 seconds. Calc opening brk
fell 256 KiB, the Calc peak fell 208 KiB and the suite peak stayed at
7312 KiB. Guest reads fell 0.632 MiB including 0.723 MiB less swap.
Sampled CPU rose 4.289 seconds, including 3.094 more at startup. All
six exits recorded virtual size decreases in both runs. The combined
rendering changes do not demonstrate a material paging reduction.

### Indexed TypeDetection records and private runtime bindings (304)

The 302 SS2 UFS trace includes the same writer.xcd, calc.xcd,
graphicfilter.xcd and impress.xcd read volumes for every application.
Registry metadata remains available without constructing all property
maps. The filter-records variant retains each participating XML reader
while there are outstanding records. It saves ranges in the mapped file,
including subsequent language updates, and applies the original XCU
parser to a detached template on first member access or clone. An error
leaves the record pending. Existing eager updates follow normal layer
rules. This may retain mappings and file handles longer. Check those
costs as well as heap and first-use latency.

Run config-node-build251.sh with the 293 filter-leaves build as control,
a new output directory and filter-records as the third argument.
The cross-link reproduced the 506640-byte control and kept the exact
dynamic contract of libconfigmgrlo.so. The candidate is 515120 bytes,
SHA256 29cf1780bbbbe7b6ee12d1a0b701b702e10ef13294d1f3f17267b5aeff3cdfa4.
Use its candidate library in the program inputs. The integrated stage
indexes only the record-aware build, after filter-defaults. Run
check-filter-records251.py on the 302 and candidate share/registry
directories. Verified 243 filters, 185 types and 238 modify operations,
including standalone fragment parsing, identical XML after removing
markers, and negative checks for missing, damaged and mistargeted ranges.

Run private-tables251.py on the 302 installation tree and an empty
output path. Use private-types251.py maps with the resulting plan and
the existing linker scripts named LIBRARY.map. Repeat the four 297
links with those scripts, keeping the input objects and section orders
unchanged. Only package-unique weak name storage, construction tables
and virtual tables are eligible. Preserve typeinfo identities. The new
raw links removed 1042 core, 171 Writer, 24 Calc and 30 Draw exports.
They removed 1571 symbolic relocation references and 72808 file bytes
in total. The input is a closed package, with no third-party plugin ABI
guarantee. Recompute this plan for every change in the package inventory.

Repeat lookup-layout251.py, lookup-demand251.py and lookup-reuse251.py
on the raw links. Repeat 302 staging with these raw and placed libraries,
the new configuration manager and --private-tables CONTROL_TREE CONTROL_RAW
using the 302 tree and 297 raw control. The option checks every changed
export and dependency, requires multiple saved comparisons per reordered
lazy chain, and places two external probes before the module tail.
Preserving startup miss chains in libstdc++ kept the 32-page model
at 10440 misses. Unrestricted frequency ordering had raised it to 10441.

Source verification, relocation tests, lookup models, 227 office images,
16 SDK dependencies, mixed transfer clients, launch controls and 3203
installed file hashes passed on the host. Manifest SHA256
4af820902981ee8ebf41a9362301011daf8a2b0a8d4468b373d3ae38354573b4.
This is a development package. Solaris runtime and savings remain open.
Check SST251_UI_TRACE record251 events on enumeration, named filter
access and repeat access. Exercise language overrides, missing providers,
open/edit/save/reopen and compare against 302 at 16 MiB. Keep emulation
and physical hardware qualification separate.

### Deferred UI defaults, merged UNO registrations and SS2 banks (305)

Use the 293 filter-leaves base with config-node-build251.sh and the
native-panels variant. This applies the 304 record changes first. The
522432-byte candidate libconfigmgrlo.so retains the dynamic contract.
Its SHA256 is e75eccd3e51a4ac33bb5080780e1f1e76aa642759871e35aabb8382a26e789c0.
Repeat the 304 integrated stage with this library and --direct-registrations.
The resulting 3203-file manifest has SHA256
2d5555133d67106f693241e8fba8ab8d6cbe4e1c2215d1faa12d6e61f195ff4e.

A status-bar lookup in a native menu and toolbar session used to parse
the module's whole WindowState component. The stage validates 19 files
containing 559 toolbar or popup replacements. While the set is pending,
an unrelated name can miss without building its map. A matching name,
mutation, clone or enumeration still gets the normal parser. Check
first and repeat access, user overrides and failure recovery on target.
Run check-panel-state251.py with the 304 and 305 share/registry paths.
The files matched byte for byte. The check rejected a status-bar entry,
an unsupported operation and an unexpected ancestor.

The direct registration pass follows only verified empty ELF forwarders
to libsofficeapp.so. All constructors must be defined there. Keep legacy
factories on their original paths. Run check-direct-registrations251.py
with the 304 and 305 program directories. This checked 296 registrations
across 16 providers, registry order, a legacy factory and rejection of a
missing constructor. Repeat check-filter-records251.py against 302.
Host image, dependency, manifest, launcher, ISO and stopped UFS inventory
checks passed. The combined package still needs runtime verification.

An experimental link omitting isolated recovery, toolbox, recorder, tree
and help objects changed the core size from 57317808 to 57008960 bytes.
The number of 4 KiB pages targeted by non-JMP_SLOT relocations fell from
502 to 497, with eleven exports lost and one gained. This counts target
pages only. It excludes the cost of new providers. Keep the original
core until a split has a defensible working-set benefit.

#### SS2 memory-pressure comparison

The [Sun SPARCstation 2 Field Service Manual, pp. 46–47](https://docs.oracle.com/cd/E19127-01/sparc2.ws/800-5166-10/800-5166-10.pdf#page=62)
specifies complete banks of four 4 MiB SIMMs. The 24 MiB attempt stopped
before Solaris. A separate diskless POST diagnostic reported a failed
access at 0x01fff000 in bank 1. Use 16, 32, 48 and 64 MiB onboard.
Only 16 MiB qualifies for the low-memory target.

Use package-ufs251.py to verify the stopped backing image. Generate one
ufs-map251.py map with SST251_UFS_PREFIX=/export/home/lo37/ and --qcow2.
For each size use an independent fresh overlay on that same backing image,
SS2_TEST_RAM and SST251_CURVE_RAM set to the size, SS2_DISK_CAP=4,
SS2_READ_TRACE=1 and SST251_PHASE_MARKS=1. Run paired-ufs251.sh with
SST251_CHECK_DEPTH=1 for Calc, then Writer and Draw in the same CDE session
without remounting. Keep the same reference for visual-nav251.py. Record
the following with the overlay stopped. Use absolute disk paths.

```sh
qemu-img info --output=json "$vm/root.qcow2" >"$vm/disk305.json"
shasum -a 256 "$package/SHA256SUMS" "$map" "$disk" >"$vm/provenance305.txt"
```

Run pressure-curve251.py with the package, map, backing disk and the four
run directories in ascending memory order. Require Solaris prtconf RAM,
8 planes, matching backing and hashes, the saved documents, the 17 render
probes and consistent disk counters. Also run report-suite251.sh and
compare-suite251.py --check-render for the 16 MiB comparison against 302.
The launch table includes only /export/home/lo37/libreoffice/ in open and
reopen intervals. Count repeat bytes separately inside each launch, with
read-ahead. Lookup covers .dynsym, .dynstr, .hash, .gnu.version and
.gnu.version_r. Guest totals cover the full workload including swap and
other processes. CPU, major faults, RSS and brk are sampled office process
metrics. Do not infer latency from driver waits or interpret brk as total
heap consumption.

#### SS2 pressure results for 473322861

One QEMU Solaris 2.5.1 GX 8-plane session per size, 4 MiB/s disk cap.
All four passed pressure-curve251.py with the same manifest, backing
image and UFS map. The host wrapper omitted the package variable while
recording checksums after shutdown on the first three runs. Recomputed
their receipts from the stopped images before verification. No runs
were spliced. All 17 content probes per session matched. Calc retained
21, the doubling formula and 42. Writer preserved both paragraphs and
Draw preserved the page-one edit and the other 23 pages. The 16 MiB
comparison against 302 matched 21 of 25 full frames. Three Writer
differences occupy 2 by 16 caret rectangles and the Draw difference
shows a changed coordinate in the status bar.

| RAM MiB | Guest reads MiB | Swap reads MiB | Writes MiB | Office major faults | Peak RSS KiB | Peak brk KiB | CPU s |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 16 | 1934.485 | 505.027 | 360.320 | 252346 | 9848 | 7360 | 233.063 |
| 32 | 397.417 | 71.789 | 100.821 | 45871 | 22504 | 7368 | 162.982 |
| 48 | 194.972 | 19.176 | 60.777 | 19617 | 32776 | 7368 | 87.748 |
| 64 | 75.290 | 3.730 | 41.476 | 8605 | 37792 | 7368 | 74.044 |

The following MiB counts are confined to the installed LibreOffice
directory during six launches. Rereads are included in the read column.
Each launch has an independent history. A cache hit across launches
can reduce reads without changing the within-launch repeat count.

| RAM MiB | Reads | Rereads | Repeated code | Repeated lookup | Repeated constants | Other repeats |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 16 | 779.372 | 602.777 | 312.447 | 157.930 | 77.469 | 54.932 |
| 32 | 197.455 | 41.665 | 24.173 | 3.987 | 6.519 | 6.986 |
| 48 | 121.197 | 0.530 | 0.311 | 0.043 | 0.099 | 0.077 |
| 64 | 47.717 | 1.520 | 0.653 | 0.509 | 0.086 | 0.272 |

At 16 MiB the 302 reference read 1933.396 MiB including 515.590 MiB
from swap. It recorded 606.333 MiB of repeated launch traffic, 257613
major faults and 171.536 office CPU seconds. The combined 305 changes
show no clear overall read reduction. The CPU increase needs isolated
replication. Up to two guests ran concurrently. Host swap counters
advanced during the 16 and 32 MiB runs and remained flat in the reference
workload. Keep the 16 MiB target open. These fixtures exercise normal
documents. Separate provider activation, override and error-path checks
and physical SPARC validation remain outstanding.

### Fixed-address desktop and on-demand clients (307)

This SS2 experiment moves the shared desktop into the non-PIE SPARC
executable. It does not pin pages in RAM. Keep all five binaries as a
single unit during staging, installation and updates. The three modules
remain shared objects. Their read-only function tables include addresses
from the matching executable. Never mix a module with another link or
install these libraries as general-purpose UNO providers.

Run resident-core251.sh in the same cross-build directory layout used for
the 305 desktop. Supply the merged link directory with inputs, order.ld
and maps, the staged 305 program directory with services/services.rdb,
the directory holding readonly-frames251.ld and a new output directory.
Repeat the 305 stage with --resident-core pointing to that output.
Run check-resident-core251.py with the control and candidate program
directories before generating the ISO. This compares each bound slot,
rejects shifted addresses and checks the remaining relocations and
untouched sections. Repeat the package, filter, cURL, launcher and UFS
checks from 305. Manifest SHA256 for 3203 files follows.

    047df8b30456acb80fc94419e81292726cf8883d65a4064033b7b01e572050a7

The module adapter exposes the 302 constructors, svt_component_getFactory
and CreateUnoWrapper. VCL resolves the latter through the libtklo.so
handle outside the registry. The earlier 306 package omitted that export
and exited before a Calc sheet appeared. Discard that run. Check all
three document windows and saved content even on exit status zero.

Compared with 305, desktop writes outside the PLT including the private
relative initializer changed from 398302 slots on 503 pages to 8452
slots on 175 pages. The stage also bound 3225 Writer, 2013 Calc and
1898 Draw function references. These are static counts. The 4 KiB page
counts exclude PLT work and do not establish a resident size reduction.

Use the 305 workload at 16 MiB. Run report-suite251.sh and
compare-suite251.py --check-render with both 16 MiB runs. Use soffice.bin
and the exec.map text rows for core-traffic251.py on 307. Keep the
libsofficeapp.so map for 305. The suite report counts both files as core
in both runs. The individual map reports cover only their named binary.

#### QEMU measurements

Solaris 2.5.1 reported 16 MiB with 8 display planes. The 4 MiB/s disk
limit applied to one application at a time in one CDE session. All
17 content probes and all three saved-document checks passed. Of 25
frames compared, 19 were identical. Differences in the other six were
confined to 2 by 16 or 2 by 17 pixel rectangles at the insertion caret.

| Measurement | 305 | 307 |
| --- | ---: | ---: |
| Total guest reads, MiB | 1934.485 | 1881.571 |
| Swap reads included above, MiB | 505.027 | 463.027 |
| Guest writes, MiB | 360.320 | 343.637 |
| Guest reads for six launches, MiB | 1282.953 | 1228.833 |
| Guest reads during shutdown, MiB | 279.429 | 285.353 |
| Desktop pair, full run, MiB | 465.416 | 469.488 |
| Office launch reads, MiB | 779.372 | 762.306 |
| Repeated office launch reads, MiB | 602.777 | 591.322 |
| Repeated code, MiB | 312.447 | 303.928 |
| Repeated symbol tables, MiB | 157.930 | 146.574 |
| Repeated read-only constants, MiB | 77.469 | 74.710 |
| Other repeated launch reads, MiB | 54.932 | 66.111 |
| Sampled office major faults | 252346 | 246284 |
| Peak office RSS, KiB | 9848 | 9776 |
| Peak brk, KiB | 7360 | 7360 |
| Sampled office CPU, seconds | 233.063 | 144.437 |

One run per build. The host paged during both tests and 305 had
concurrent guest activity. Do not attribute the CPU difference to this
change alone. Most of the decrease in total reads came from swap.
The combined desktop pair read more over the full run. The application
still paged heavily. No physical hardware qualification or new memory
curve is implied. Optional provider activation and updates that replace
only part of a matched install still need separate coverage.

### Indexed XML registrations and native font setup on SS2 (308–310)

Use service-storage.py, service-names.py and service-catalog.py in replay
order. Rebuild the three cppuhelper units and ordered link as for 295.
The library still uses the upstream XML parser, loader and factory code.
Bootstrap records share spelling bytes. Singleton context entries need
their metadata immediately. Lookups materialize other records by name or
by service in registration order under the existing manager lock.
Later registrations use the mutable maps. Service lookup takes priority
over an implementation name, including when a later service hides an
indexed implementation. Removal retires indexed aliases, leaves existing
snapshots valid and supports reuse of a name. A binary registry at
bootstrap or an explicit full preload needs the complete maps.

The 308 helper compiled and linked with the original exported interface.
The 309 test package added font setup to that helper. All six ordinary
launches passed the standard document and render tests, but expanded the
entire directory after opening only 61 records in Calc and Draw and 64
in Writer. The initial index contained 871 implementations, including
29 singleton owners for 30 singleton registrations. Reject 309 for
on-demand registration. In 310 the indexed directory and runtime maps
coexist. The final helper SHA256 is
6b86212a0114f9c32da92e3469c6550f353791f536c0c69a3deb4d1f4860fe52.

Run the host probes from lo-replay/media251 with Boost on the C++ include
path. Supply the installed program directory to check-service-catalog251.py
and check-constructor-names251.py. Run check-providers251.py without
arguments. The catalog harness exercises the actual directory code with
host stand-ins, including forced collisions, lookup priority, changed
registrations, enumeration order, missing names, Unicode, removal, repeat
access, explicit expansion and stable references. The two XML files have
1963 name entries occupying 59271 distinct ASCII bytes. A materialized
record counts metadata only. It does not imply a DSO was loaded or a
service instance was created.

Build the cache tool with bash font-cache251.sh PROGRAM OUTPUT in the
cross-build using the 307 Fontconfig and libsolcompat. Add --font-cache
OUTPUT to the 307 stage. This adds two files and puts /var/lo37-fc
before the per-user cache in the private media configuration. No client
launches the tool. It uses the target Fontconfig API and keeps the
original outlines. This cache stores font metadata. Glyph rasterization still runs at use.
Run check-font-cache251.py with the staged tree. It uses isolated host
paths and checks missing and stale files, unmodified warm reads and
refresh after installing an extra font.

With the target installation mounted read-only at /mnt, run
`/bin/ksh /mnt/font-setup251.sh install` once during setup. Use update
after installing fonts and verify for a read-only check in a new process.
On the 64 MiB QEMU installation guest, setup including a second process
verification took 1.1 seconds elapsed, 0.6 user and 0.3 system. Five
caches held 43 records, including 13 bundled records. Solaris du -sk
reported 83 KiB. Keep these generated files outside the immutable package.

Repeat the 307 16 MiB workload with fresh profiles. Run
check-service-startup251.py with the staged tree, cache installation
guest directory, measurement guest directory and UFS extent map.
Require the cache setup transcript, mapped cache reads, no setup
executable reads and an init/dispose pair for each launch. A target
extension install/remove exercise is separate from the host tests.

#### Results on QEMU SS2, Solaris 2.5.1, 8-bit GX

Installed the updated helper in a fresh child of the stopped 309 disk.
The first attempt with a short CD image did not reach the login screen.
The retry used the prior full CD capacity with byte-identical update tar.
The 310 cache verify command reported the same files and took 0.1 guest
seconds. Checked all 3205 files on the stopped disk, regenerated the
extent map and ran the suite in another private child. Manifest SHA256
9bc5939063a226260c4a764c36a8f726a4d09bc781a2df3e10ba8a158eca82dd.

All six 310 launches remained indexed, with six service keys in the
mutable map at disposal. The check rejected the 309 expansion trace.
The second and third columns below count distinct implementation records
materialized, including singleton owners. All 17 graphical probes and
the three saved-document checks passed. Of 25 frames, 19 matched 307
exactly. Six differences were confined to 2 by 16 or 2 by 17 pixel
caret rectangles. Downward navigation first appeared within 0.52 seconds
for Writer, 1.52–2.03 seconds for Calc and 1.02–1.53 seconds for Draw
with roughly half-second observation intervals.

| Application | Open through save and exit | Reopen through exit | Peak RSS KiB | Peak brk KiB | CPU seconds | Major faults |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Calc | 101 | 93 | 9768 | 6280 | 44.681 | 81357 |
| Writer | 105 | 102 | 9472 | 7216 | 45.394 | 77469 |
| Draw | 105 | 96 | 9752 | 6896 | 50.155 | 82612 |

| 16 MiB total guest memory, 4 MiB/s disk | 307 | 309 | 310 |
| --- | ---: | ---: | ---: |
| Guest read MiB | 1881.571 | 1861.313 | 1835.469 |
| Swap read MiB, included above | 463.027 | 462.660 | 449.707 |
| Guest write MiB | 343.637 | 338.523 | 328.120 |
| Launch read MiB within LibreOffice | 762.306 | 753.212 | 748.574 |
| Repeated launch MiB within LibreOffice | 591.322 | 592.579 | 588.193 |
| TTF and PFA read MiB | 29.730 | 11.475 | 11.532 |
| Native cache read MiB | 0 | 0.387 | 0.387 |
| UNO helper read MiB | 40.457 | 39.453 | 41.896 |
| Sampled office major faults | 246284 | 244681 | 241438 |
| Sampled office CPU seconds | 144.437 | 138.737 | 140.230 |
| Peak RSS KiB | 9776 | 9764 | 9768 |
| Peak brk KiB | 7360 | 7376 | 7216 |

One observation per build. The host swapped during the tests. The 309 and
310 manifests differ only in the UNO helper. Its own disk traffic rose.
The reduced brk span does not establish a live heap count. The setup
utility had no reads during the workload. Both cached runs touched six
font files versus 31 before setup. Check performance on larger documents,
target-side missing providers, changed font installations and physical
hardware separately. The 16 MiB responsiveness target remains open.


### SS2 allocation lifetimes across all three applications (311–313)

Use a private copy of the 310 development package. Keep heap251.so and
the instrumented launcher outside the normal installation. Commands below
use the media251 and ss2-16 directories as `$m` and `$u` respectively.

Cross-build the helper in the 2.5.1 SDK environment. Bring only the
resulting shared object back to the Mac.

    bash "$m/heap251.sh" "$work/heap251.so"

From the Mac, make a separate stage, validate the marker and the entire
input inventory, then create the usual UFS install medium.

    python3 "$u/heap-stage251.py" "$stage310" "$work/heap251.so" "$work/diagnostic"
    python3 "$u/package-ufs251.py" "$work/diagnostic" --iso "$work/suite.iso"
    python3 "$u/check-heap-report251.py"
    clang -Wall -Wextra -Werror -O2 -bundle -undefined dynamic_lookup \
        -I"$QEMU_SRC/include/plugins" $(pkg-config --cflags --libs glib-2.0) \
        "$u/heap-events251.c" -o "$work/heap-events251.dylib"
    clang -Wall -Wextra -Werror -O2 -Wl,-dead_strip -Wl,-undefined,dynamic_lookup \
        -I"$QEMU_SRC/include/plugins" $(pkg-config --cflags --libs glib-2.0) \
        "$u/check-heap-events251.c" -o "$work/check-events"
    "$work/check-events"

Install on a new SS2 disk, run the 310 font setup and verify the stopped
installation with package-ufs251.py. Run paired-ufs251.sh on a fresh
child, in Calc, Writer, Draw order. Use 64 MiB, the 4 MiB/s cap, 8 planes,
fresh profiles, SST251_EXECUTED=1, SST251_PHASE_MARKS=1 and
SST251_CURVE_RAM=64. Pass the following plugin option only to this
single-vCPU diagnostic guest in its private working directory.

    -plugin "$work/heap-events251.dylib,out=heap-events.log,phase=phase52"

The preload library resolves malloc, free and realloc in Solaris libc.
The 2.5.1 calloc path uses the malloc PLT entry. Exercise calloc, resize
and free on every launch and reject a failed probe. Capture up to ten
saved SPARC call PCs after flushing register windows. The host callback
reads only the marked stack record. Keep pointer tracking on the host
and omit heap addresses and payloads from the output. Closing the
single-CPU emulator cleanly writes the final record.

    python3 "$u/heap-report251.py" "$vm" "$work/diagnostic/tree/libreoffice/program" \
        "$link307" "$vm/heap-events.log" "$report" >"$work/summary.tsv"

The optional --symbols argument takes unstripped SPARC shared objects
with their original basenames. Relink the 305 configuration, 310 UNO
helper and 223 string builds before stripping. Use the read-only frame
layout for SAL. Require the same .text bytes and positions as the
installed images. The private launcher selects pipewake/libuno_sal.so.3.
Include the three 303 application libraries and the matching
UNO core library for module-level symbols. Use the 307 executable map only with its checked text digest.

The host records the state at the end of each interval before applying
the first event of the next one. The 31 markers include six launch
starts and 25 graphical checkpoints. A new process starts a new history.
An in-place or moved resize begins a new allocation lifetime. A failed
nonzero resize preserves the old lifetime. A missing free or a reused
address can distort totals. Report unmatched releases and replaced
addresses separately. Unobserved or internal allocator paths, stack,
mapped files and allocator bookkeeping are outside this measurement.
The running peak covers each interval, including its starting balance.

The group table reports the first non-runtime caller in each sampled
stack where available. The table separates 4080-byte SAL page requests
from their callers. A pooled page can serve many subsequent clients.
The size buckets count requests up to 64 bytes and at least 16 KiB.
Roundup8 is a model of padding to an eight-byte boundary. Never use
these diagnostics for timing or assign the entire heap break to
observed live requests.

In 311 the first Calc launch produced three starts at phase one.
The probe inherited by child processes reset the host history. Reject
that run. In 312 check the Solaris process name at initialization and
the process ID on every allocator callback. The host rejects extra
starts, broken phase sequences, malformed records, incorrect live
balances, missing maps and incomplete termination. The diagnostic
manifest SHA256 is
57f61cae00ef8c87a7d1d68cebc84ad11f528ad3a30d52df24eb9b6778f54db1.
In 312 the launcher used grep -q, which failed on the guest. In 313
redirect the matching grep output to /dev/null and check its status.
The private 3,206-file manifest SHA256 is
2670d3d3047b0095377d313a19a32adf6154879decef731866611d1412924da2.

Validate the three saved files with saved(), both sample sequences
per application with samples(), and the 17 content probes with
check_render() from compare-suite251.py. Keep its 16 MiB counter gate
intact. Only compare images between this 64 MiB SS2 and the 310 16 MiB
reference. Twenty of 25 full frames matched exactly. The other four
Writer frames and one Draw frame differed in 2 by 16 or 2 by 17 pixel
rectangles at the insertion point. All 17 content probes matched.
The sheet retained 21 and its doubled result, the two paragraphs in
Writer persisted and the drawing retained all 24 page labels.

| 313 QEMU SS2 | Open B | At save B | Open B surviving to save | Reopen B | Reopen blocks |
| --- | ---: | ---: | ---: | ---: | ---: |
| Calc | 4343122 | 5235807 | 4276049 | 5449039 | 65534 |
| Writer | 4165840 | 6134707 | 4098379 | 4548094 | 34321 |
| Draw | 5523158 | 6076227 | 5393389 | 5571143 | 38524 |

Each row spans two independent processes. Between 97.65% and 98.46%
of the initially live requested bytes survived to save. The final
graphical checkpoints recorded 2 to 5 unmatched releases and 50 to
161 replacements per process. Do not infer leaks or add the three
applications together. Each open has 922080 to 962880 bytes of SAL
chunks, 628928 to 666028 attributed to configuration management and
552004 to 645094 to the UNO core. At Writer save, 18169 EditEngine
requests account for 794612 live bytes, only 7948 of them from startup.

The second launch, phase 9, has 21399 row and 2340 column tree nodes
of 20 requested bytes each. Both stacks pass through
ScTable::UpdatePageBreaks and ScGridWindow::InitiatePageBreaksTimer.
The 474780 bytes exclude allocator overhead. This identifies an
automatic pagination cost on a two-cell sheet. Manual page breaks
and printing still need their original semantics.

### Initial string capacity in private SAL (314)

The diagnostic identified retained 4106-byte bootstrap buffers and
522-byte URI buffers. Reserve for the input length with bounded
initial sizes. Keep normal growth and the existing page allocator.
Use the same control library and combined link inputs as the 223
read-only frame build. Include bootstrap and uri when generating
the compiler command list.

    export SST251_COMPACT_STRINGS=1 SST251_STRING_BANDS=1 SST251_READONLY_FRAMES=1
    export SST251_CONTROL="$control" SST251_LIBS=/out/media251/combined
    SST251_SIZED_BUFFERS=1 bash "$m/string-pages251.sh"
    SST251_SIZED_BUFFERS=0 bash "$m/string-pages251.sh"
    bash "$m/check-string-capacity251.sh" "$staged_sal_directory" "$work/check-strings"

The disabled build reproduced the original 456500-byte library with
SHA256 dd060123355abe48f80c24df758cbd3ace34e137250a2d45c93d7cc4faeb43e2.
The five shared string objects matched. The new 450812-byte library
has SHA256 73bae004ffe44a928ab2f462fa56b759ebd6e86e9456db4b0e0a7e00a66fb1fd.
The two additional translation units use the replay size optimization
flags. Repeat the 310 stage with only --compact-sal changed. Verify
the unchanged ABI and dependencies, launcher, relocations, all 228
images, 16 SDK dependencies and 3205 files. The only changed path is
pipewake/libuno_sal.so.3. The manifest SHA256 is
ff4a31fdb3b14ae023495f63ff28642f6310c74df0d44c79da6f9c4fa3b769af.

Use a separate private test directory on a fresh 64 MiB 8-plane SS2.
Run the same SPARC consumer twice, selecting the control directory
then the candidate pipewake directory first in LD_LIBRARY_PATH,
followed by the installed program directory, /usr/openwin/lib and
/usr/dt/lib. Both passed 19 lengths, five reference cases and a long
expansion. Font setup and the offline UFS comparison passed.
This exercises the SAL API only. The graphical trace above uses the
previous library. No new 16 MiB paging or hardware result is claimed.

### Compact automatic spreadsheet breaks (315)

The Calc reopening trace from 313 suggested storing equal intervals
as runs. Keep one run inline, then use a sorted vector for irregular
spacing. Do not change the manual sets, page sizes, scaling, hidden
row logic, print ranges or grid timer. Only expand positions to a
set when a caller explicitly needs one. The print iterator reads the
runs directly. Automatic break removal still uses inclusive endpoints.

Generate the overlay from the matching original sources. Apply the
two headers together across Calc and rebuild consumers. In particular
table1 owns construction and destruction and document constructs the
print iterator. The two generated source units are mandatory.

    python3 "$m/calc-breaks251.py" /src/sc "$work/overlay"
    clang++ -std=c++17 -O2 -Wall -Wextra -Werror -fsanitize=address,undefined \
        "$m/check-calc-breaks251.cxx" -o "$work/check-breaks"
    "$work/check-breaks"

The host test compares against ordered sets and counts C++ allocations
during insertion. It covered 2340 breaks at stride 7, 21399 at stride
49 and 32767 consecutive positions without any new allocation during
these three insertion loops. It also exercised partial replacement,
gaps, duplicate inserts, inclusive deletion, iteration, endpoints and
120000 random edits. The two regular patterns match trace counts.
The trace did not collect actual cell coordinates.

The diagnostic replay used the 303 Calc input list and regenerated
the four changed SPARC objects from matching original compiles. Reuse
the module-split251.sh flags and apply the 206 dialog visibility edits
to document.o. Substitute the new paths in both the response file and
the section order. Update the row iterator constructor section from
_ZN18ScRowBreakIteratorC2ERSt3setIlSt4lessIlESaIlEE to
_ZN18ScRowBreakIteratorC2ERK13SstPageBreaksIlE. Preserve the other
entries. Compile-time checks require the original size and alignment
of both automatic break fields on SPARC.

Of 77 selected Calc compilation units, 75 reproduced the earlier object
before the header change. The two customized source files from 138
and 146, table3 and docsh, did not reproduce their original builds.
Compiling each with identical comparison flags before and after the
header change gave identical bytes. Retain their original objects in
this diagnostic. The four changed units were table1, table5, dociter
and document. A clean source rebuild across consumers including the
external filter modules is still pending.

Reproduce both 297 and 303 Calc links with their original scripts.
The two controls were byte identical. Repeat with the changed objects
in both links. Check the complete 302 control package for consumers
of the one removed weak standard library range erase. The stripped
private link grew from 16953164 to 16958012 bytes.

    python3 "$m/check-calc-breaks-link251.py" "$tree302" "$raw297" "$before315" \
        "$raw303" "$raw315"

In a private copy of the 302 unpacked inventory replace only libsclo.so
with the new pre-binding link from before315. Recompute private-tables251.py
and compare all four name lists with 303. They matched. Repeat the
three lookup layout passes from 304 on raw315. Use the new control
tree and before315 as the --private-tables inputs.

The old placement failed the Calc module-first comparison at 256
pages by one modeled miss. Requiring three saved lazy probes per
reordered chain passed this comparison but raised the Writer client
count at eight pages from 7034 to 7040. With five external client
seeds all 50 client comparisons passed and 24 improved. Keep the
complete combined module and client gates. These are layout models.

Repeat the 314 stage with --calc-breaks for this link, once without
--resident-core and once with it. Compare those two program trees
with check-resident-core251.py. The old 305 client control rejected
the changed Calc table offsets as expected. The matching control must
verify all rewritten slots and reject incorrect addresses.

The paired audit verified 3225 Writer, 2013 Calc and 1898 Draw
references and the mismatched executable rejection tests. All 3205
files verified, with only libreoffice/program/libsclo.so changed
relative to 314. The candidate manifest SHA256 is
9b524128e02708289846d7ad400780e9edc05f519183a8fbe41cd498b0d94e67.

The host results do not establish RAM savings. Exercise grid breaks,
manual breaks, print ranges, repeated rows, hidden rows, print preview,
page data export, the two-cell sheet and mixed-size sheets in the
next integrated guest run. Keep the matched 16 MiB workload separate
from instrumented allocation diagnostics and physical qualification.

### Writer export and shared command lookup (316–319)

Use the 313 allocation diagnostic on the 316 tree for comparison 317.
Keep the identical tracing library, launcher, scripts, 64 MiB SS2, Solaris
2.5.1, 8-bit GX and 4194304 byte/s disk limit. The only package differences
between 313 and 317 are private SAL, Calc and Writer. The private 317
manifest SHA256 is
15a7828c372f40d6ac11d226c0234c2846863c4dc24ee5e80379342da54eee52.
The 316 application manifest SHA256 is
40ab8e8fe87159600291127d110fd476f52841557e783b321e91f40f331bfc68.

Run heap-report251.py for both captures with the executable map from
307 and the unstripped symbols matching each module. Add these arguments
to the 313 procedure to report inclusive stack matches in frames.tsv.

    --frame libsclo.so=UpdatePageBreaks \
    --frame svx/source/table/tablestylesparser.o \
    --frame svx/source/items/autoformathelper.o \
    --frame command-cache251.o --frame libconfigmgrlo.so --frame libuno_cppu.so.3

Count each allocation once per selector across the recorded stack.
Selectors can overlap. Object names match exactly. Symbol fragments
require a matching library in --symbols. A zero counts only the observed
frames. The reader test covers repeated frames, nested matches, zero
matches, invalid selectors and symbol qualification. Reprocessing 313
reproduced summary.tsv, groups.tsv and paths.tsv byte for byte.

#### Why the first Writer change missed

The diagnostic 316 guarded XMLTableExport::exportTableStyles only.
At Writer save both traces still included 20405 blocks and 1014844
bytes through tablestylesparser.o. One shorter call chain exposed
SwDoc::GetTableStyles through SwXStyleFamily::getCount, xmlexp.o and
SwXMLExport::ExportStyles_. The earlier collectDataStyles(true) also
enumerates CellStyles. It populated the catalog before the guard.
Credit no reduction to the first Writer change.

The corrected 319 checks for a prior catalog, standalone cell styles
or registered table formats before either enumeration. Keep the normal
path if getDoc() is null. Always call exportDataStyles for number
formats registered elsewhere. In a clean replay apply writer-table-demand.py
and media251/calc-breaks251.py before compiling dependent units.
For an existing tree use the original 57 command listing and 303
module list. Require a byte-identical original control before relinking.

    python3 "$m/check-writer-table251.py" /src/sw/source/filter/xml/xmlfmte.cxx
    python3 "$m/writer-table-build251.py" "$commands57" "$base303" "$fixed"

The host test compiles both export bodies with a counting substitute
that materializes the catalog when collecting number formats. It checks
all eight combinations, repeat calls, an added and removed table,
independent styles, null document and error propagation with retry.
The SPARC control matched at 18648 bytes. The changed object was 18932
bytes. Repeat both 297 and 303 links with the private Writer list and
order file. Original controls matched. Dependencies and exports stayed
identical. Regenerate the 303 private name lists and all three 304
placement passes. All lists and layout results matched 315.

#### Indexed command catalogs (318)

Generate the original and indexed catalogs from the four installed
en-US Commands.lazy inputs. The build helper validates the prior table
and original framework object. Supply a new work directory.

    bash "$m/command-index-build251.sh" "$base303" "$registry" "$work"
    clang++ -std=c++20 -O1 -fsanitize=address,undefined -Wall -Wextra -Werror \
        -I"$work" "$m/check-command-index251.cxx" -o "$work/check"
    "$work/check"

Compare all five strings, flags, properties, lookups and ordered lists
with the sequential catalog. The 997 generic, 543 Writer, 380 Calc and
311 Draw records passed. The repeated Draw key retains its first value.
Normal lookups now materialize only requested records. Image enumeration
reads keys and flags separately from labels. Preserve the existing
non-indexed configuration provider path. Oversized catalogs fail generation.

Use the generated inputs, order.ld and export map in the 307 fixed
desktop link. Verify an unchanged control first. The indexed SPARC
object and generated inputs reproduced. The stripped executable grew
from 52642248 to 52650536 bytes. The 75337 nonempty mapped contributions
cover all 39087488 text bytes. Recompute the text digest and object map
before attributing further traces. Rebind all three module clients
when changing the executable. Relative to 316 only soffice.bin and
the three rebound modules changed. The 318 manifest SHA256 is
6dba843e6baf86262e7f1942d39078e0b0c4a6678727158ce806cb29149713db.

#### QEMU diagnostic results for 317

All six launches completed. The three saved files retained the Calc
values 21 and 42 and the doubling formula, both Writer paragraphs and
all 24 Draw labels. All 17 render probes and Writer navigation passed.
Of the 25 RGB frames compared against 313, 23 were identical. Writer
open and save differed in a 2 by 16 caret rectangle. All 25 samples
showed lower tracked live requests. Values are bytes at the marker.
Do not sum separate checkpoints or interpret them as RSS.

| Point | 313 | 317 | Reduction |
| --- | ---: | ---: | ---: |
| Calc open | 4343122 | 4143398 | 199724 |
| Calc save | 5235807 | 5015999 | 219808 |
| Calc reopen | 5449039 | 4746479 | 702560 |
| Writer open | 4165840 | 3982232 | 183608 |
| Writer save | 6134707 | 5952131 | 182576 |
| Writer reopen | 4548094 | 4363986 | 184108 |
| Draw open | 5523158 | 5316342 | 206816 |
| Draw save | 6076227 | 5869163 | 207064 |
| Draw reopen | 5571143 | 5359871 | 211272 |

Calc reopen lost 23739 live blocks totalling 474780 bytes with
UpdatePageBreaks in the stack. Total blocks went from 65534 to 41666.
The remainder of the change is shared across the batch. Recheck the
print range and break cases from 315 separately. The command-cache251.o
startup stack covered 251604 bytes in Calc, 272026 in Writer and 215502
in Draw before indexing. These are overlapping attribution counts,
not predictions of the saving.

#### Integrated host verification for 319

Stage with the 318 executable and corrected Writer twice, with and
without --resident-core. The resident-core check verified all 7136
references. File checks, launcher, font cache and filter checks passed.
Only libswlo.so changed from 318. All 3205 files verified against the
manifest with SHA256
cab873d2bb9b6a7a1791282a82a55d2eaae9f6a13b14082a761c2a07e293e898.

The 317 diagnostic excludes the indexed command catalog and the
corrected Writer guard. Check both in the next integrated run. Include
first and repeated menu access, command lists, plain text with number
formats, tables with custom cell formats and save after deleting the
last table. A full clean rebuild across consumers, uninstrumented
16 MiB paging measurements and physical SPARC checks remain pending.

### UNO inheritance, deferred defaults and linker writes (320–324)

#### Reproduce the helper and configuration changes

Run media251/check-query-bases251.py with the UnoApiHeadersTarget
directory and the original cppuhelper/source. It extracts both original
walks and compares their interface offsets with the sparse base lookup
under AddressSanitizer and UndefinedBehaviorSanitizer. The run covered
1725 interfaces including 103 with multiple inheritance, 2973900 pairs
and 1229 inherited matches. Check the diamond, cycle, missing type,
retry and concurrent cold queries too.

Use media251/query-bases-build251.py with the recorded compile commands,
the 310 helper link directory, a private source root and control. Verify
the four objects against the originals. Apply query-bases.py to the
private source root, repeat with trial and check dynamic symbols. The
SPARC library retained 638 exports and 16 dependencies and imported
__dynamic_cast. The only changed file against 319 was
libuno_cppuhelpergcc3.so.3. The 320 application manifest SHA256 is
48edce688fe3ea79ab21c337653a07a15a850e03333e5d3cd604f31e547c06dd.

The local manager reads ordered mandatory bases from the registry on
first use without constructing full method descriptions. Keep registered
type descriptions and external provider chains under their existing
rules. A local lookup error must propagate. Verify that manager disposal
retires its cache.

#### SS2 private allocation diagnostic 321

Repeat 317 on the 320 tree. The instrumented manifest SHA256 is
9bc80ad5d483c816bd78063a7c910e156b602a3a1a9614e5e70be4b0aaf4c2d5.
Use the 318 executable map and matching unstripped helper symbols.
Retain the 317 selectors and add the following to both reports.

    --frame command-index251.new.o \
    --frame libuno_cppu.so.3=typelib_typedescription_newMIInterface \
    --frame libuno_cppuhelpergcc3.so.3=sst_query251 \
    --frame libuno_cppuhelpergcc3.so.3=queryDeepNoXInterface

This 64 MiB QEMU comparison combines the 318 command index, corrected
319 Writer guard and 320 helper. Report live requested bytes at driver
markers. Allocation stacks overlap. Exclude allocator overhead and do
not infer resident memory, latency or paging from this trace.

| Marker | 317 bytes | 321 bytes | Reduction |
| --- | ---: | ---: | ---: |
| calc-open | 4143398 | 3664896 | 478502 |
| calc-save | 5015999 | 4421495 | 594504 |
| calc-reopen | 4746479 | 4212363 | 534116 |
| writer-open | 3982232 | 3405774 | 576458 |
| writer-save | 5952131 | 4181869 | 1770262 |
| writer-reopen | 4363986 | 3765840 | 598146 |
| draw-open | 5316342 | 4816008 | 500334 |
| draw-save | 5869163 | 5301993 | 567170 |
| draw-reopen | 5359871 | 4863263 | 496608 |

Writer plain-text save dropped 29071 live blocks in total. Stacks through
tablestylesparser.o fell from 20405 blocks and 1014844 bytes to 49
blocks and 1176 bytes, the same as at open. Calc open stacks through
newMIInterface dropped from 325107 to 104987 bytes. The corresponding
new base lookup accounted for 18784 bytes in Calc open.

All 17 settled content checks passed. Of 25 full frames, 22 matched
exactly. Writer open, edit and reopen each differed in one 2 by 16
pixel rectangle consistent with caret timing. Verify the Calc formula
and values 21 and 42, two Writer paragraphs, and all 24 Draw pages.
Each saved styles.xml matched 317 byte for byte. Calc and Draw
content.xml also matched. Writer revision metadata changed.

#### Deferred configuration and executable layout

Build config-node-build251.sh with demand-trees on the 293 inputs.
Retain the earlier native panel changes. Stage with the revised
libconfigmgrlo.so. Run check-demand-trees251.py on the 320 and new
share/registry directories. Verify the exact order and values of the
16 component files and four nested sets, including cross-module
Embedding entries. The check rejected seven malformed inputs. The
71741 bytes of deferred XML describe file contents only. Recheck the
666 filter and type records against a reference with the same tree
split applied.

Give resident-core251.sh the matching unclustered 318 executable link
directory as argument five. Check the reference ordering and compare
both links with cluster-writes251.py verify. The 14174 contributions
and all 7090 external writes in .data.rel.ro retained their sizes,
relative write offsets, symbols and addends. Grouping 6005 inputs
reduced the targeted 4 KiB pages in that section from 148 to 62 and
across non-PLT executable relocations from 175 to 89. The 344 KiB
difference is a potential reduction in dirty pages. Verify actual
paging separately.

The second link reproduced soffice.bin and libsofficeapp.so byte for
byte. All 7136 direct references passed. The executable map covers all
39087488 text bytes in 75337 contributions. The 323 and 324 stages
matched on all 3225 payloads after making registry output order
deterministic. The 324 manifest SHA256 is
e10db55d9080781dbc0fd909c8d8f9eabaaf2f889466b88a61840530ec283f5c.
Launcher, dependency, source, font cache and installation media
checks passed.

The private trace excludes the new registry and linker layout. Exercise
324 uninstrumented at 16 MiB on 8-bit GX with the 4194304 byte/s cap.
Compare all six launches against 310 using identical phase boundaries.
Keep first and repeat feature checks, missing providers, overrides,
custom table formats, clean cross-build and physical SPARC validation
separate from this diagnostic.

#### 324 at 16 MiB

Run the uninstrumented 324 tree directly from a verified UFS installation
on a private SS2 overlay with Solaris 2.5.1, CDE, 8-bit GX and a disk cap
of 4194304 bytes/s. Verify all 3225 payloads and owner execute bits on
the installed disk. Use the 310 workload, matching marked phases, separate
UFS maps and the new executable map. Use report-suite251.sh,
compare-suite251.py --check-render, check-service-startup251.py and the
pressure-curve251.py counters. The later drawing container experiment is
excluded.

Compare 310 to 324 over one six-launch run each. Read and write amounts
are guest disk traffic in MiB. Swap reads are included in reads. Peak
brk is the sampled process heap segment in KiB. CPU is guest process
time in seconds.

| App | Reads | Swap reads | Writes | Peak brk | CPU |
| --- | ---: | ---: | ---: | ---: | ---: |
| Calc | 625.31 to 617.58 | 146.50 to 134.20 | 109.10 to 96.96 | 6280 to 5064 | 44.681 to 45.427 |
| Writer | 585.71 to 574.60 | 141.81 to 124.26 | 100.35 to 84.73 | 7216 to 4664 | 45.394 to 41.499 |
| Draw | 624.45 to 639.07 | 161.39 to 156.30 | 118.67 to 111.94 | 6896 to 6064 | 50.155 to 48.452 |
| Suite | 1835.47 to 1831.25 | 449.71 to 414.77 | 328.12 to 293.63 | 7216 to 6064 | 140.230 to 135.378 |

Major faults fell from 241438 to 236879. Peak application RSS fell from
9768 to 9616 KiB. Active reads up to and including save and reopen grew
17.64 MiB. Shutdown reads fell 21.97 MiB. Across all phases soffice.bin
reads increased 20.19 MiB, including 10.37 MiB in Draw. Launch reads
within the installation grew from 748.57 to 771.15 MiB. Within-launch
rereads grew from 588.19 to 613.74 MiB, including code from 302.32 to
313.99 and lookup tables from 145.25 to 150.11. These figures include
read-ahead. No individual change can be assigned the aggregate effect.

All six sessions passed the service and font cache checks. The saved
Calc file retained 21, the formula and 42. Writer retained both
paragraphs and Draw retained all 24 pages. All three styles.xml files
matched. All 17 settled content probes matched. The eight Calc and
seven Draw frames matched 310 exactly. Six of ten Writer frames differed
only in a 2 by 16 pixel rectangle consistent with caret timing.

The host recorded more swap traffic during 324. A separate low-priority
cross-compile overlapped part of the Calc run. Both emulator processes
reported zero host page-ins. Avoid wall-clock speed claims from these
runs. This verifies the scripted graphical paths under emulation.
Interactive usability at 16 MiB and physical hardware remain unverified.

### Fixed desktop calls and remaining loader probes (326–327)

Use the 324 integrated recipe with the same inputs and --resident-core.
Keep this set private and inseparable. Changing the executable requires
restaging every client. Do not install any module independently.

The new pass starts with Writer, Calc and Draw and walks the reverse
DT_NEEDED closure. The matched package has 12 such images. Restrict
the pass to plain unversioned function imports that have one strong,
default-visible, unversioned definition in executable text and no
other packaged DSO definition. Keep external, weak, versioned and
ambiguous requests under loader control. No service or optional
provider is opened at run time by the new staging passes.

Follow the [32-bit SPARC procedure linkage table example](https://docs.oracle.com/cd/E26502_01/html/E26507/chapter6-1235.html)
in the Solaris Linkers and Libraries Guide. Keep the first four slots,
the first instruction of every slot, the final delay instruction and
the complete loader relocation stream. Encode the fixed high and low
address instructions only in eligible entries. The normal lazy loader
can reach these targets without resolving their names on first call.
An eager loader still has the original relocation records.

Use the existing check-resident-core251.py with the matched nonresident
control. It decodes and reverses the fixed calls before verifying the
7136 earlier direct references. Also run the following against the
324 and new installed program directories and a new scratch directory.

    python3 media251/check-resident-calls251.py "$control" "$candidate" "$asm"
    cd "$asm"
    sparc-sun-solaris2.7-as -32 -Av7 --fatal-warnings -o calls.o calls.s
    sparc-sun-solaris2.7-objcopy -O binary -j .text calls.o actual
    cmp expected actual

Of 14373 fixed entries, Writer accounts for 4408, Calc 3574 and Draw
3290. The assembler reproduced all 7111 distinct destinations.
The audit checks all other bytes of each module against the control,
rejects mismatched addresses, invalid instructions, changed dynamic
slots, damaged indices, relocations and repeated application. Only
those 12 clients changed in 326.

327 repacks the executable symbol and string tables after accounting
for the calls still using dynamic lookup. Keep names, versions, hash
chains and relocation identities. Compare with the 326 executable
at 8, 32, 64, 128 and 256 pages. No increase was observed in any of
50 model comparisons. At 32 pages the common dependency model
decreased from 444 to 166 misses. Application eager requests stayed
at 236, 254 and 264. This models symbol and string page visits in
relocation order. It excludes hash pages, competing traffic, actual
lazy call order and disk read-ahead.

Both stages verified all 3225 payloads, 228 office images, 16 SDK
dependencies, launcher failure propagation and font caches. Manifest
SHA256 for 327 is
42a20ffe0a1fce8f87806f0400328ede291efb299093bddca7a627a3ea964558.

#### Fixed-executable interval trace

Build executed251.c using the earlier matching QEMU header command.
Keep out=blocks52,phase=phase52 and append the optional arguments
windows=visits327,low=19a93c,high=26e16bc for this exact executable.
Derive the hexadecimal bounds from the virtual address and length of
.text in executed251.py for any other image. Use one CPU. Preserve
the per-phase tags52. Use windows251.py with the installed executable,
blocks52, visits327 and tags52. The optional file contains big-endian
block IDs from the fingerprint table, grouped by phase and intervals
of 32768 block entries in the address range. Retain the first visit
to each block per interval. Verify the instruction fingerprints offline.
The address range alone cannot identify a process. A block entry does
not establish execution of every instruction in that block.

The 327 diagnostic used a private 64 MiB QEMU SS2, Solaris 2.5.1,
8-plane CDE and a 4 MiB/s disk limit. All 3225 installed files passed
verification. Both launches of each app completed. The saved spreadsheet
retained 21, the formula and 42. Writer retained both paragraphs and
Draw retained all 24 pages. All 17 content probes matched. Against the
16 MiB 324 reference, 20 of 25 full frames matched. Four Writer differences
were 2 by 16 pixels and one Draw difference was 2 by 17, consistent with
caret timing. No time or memory comparison between these runs is valid.

Run check-windows251.py on the staged executable and check-plt-visits251.py
on the program directory and blocks52. The former accepted the synthetic
trace and rejected ten invalid streams. The plugin recorded 967154 distinct
entries with no reported drops. Address and instruction matches covered
1247 distinct fixed call slots in Calc, 1117 in Writer and 1066 in Draw,
with matches on both launches of each application. This confirms use of
those locations. It cannot count avoided symbol lookups or prove the
source of each instruction in a system-wide trace. The fixed executable
matched 211032 blocks in 7277 intervals. The 16 MiB effect of this change
and physical SPARC behavior remain unmeasured.

### SPARC desktop text placement (328)

Use only with a matching executable, linker map, order file and complete
327 execution trace. Keep the original link directory. From lo-replay run

    python3 media251/check-window-order251.py
    python3 media251/window-order251.py "$installed/soffice.bin" \
        "$link/exec.map" "$link/order.ld" "$run" "$scratch/order.ld"
    bash media251/resident-core251.sh "$merged" "$registry" "$frames" \
        "$trial" "$unclustered" "$link" "$scratch/order.ld"

The first five link arguments are unchanged from 324. The sixth is the
matched original resident link directory with clustered relocation targets.
The seventh supplies the generated section order. Rebuild all clients
through the same integrated staging pass as 327. For the independent
call check, make the control using resident-stage251.py prepare and verify
with the new link, before the fixed-call and symbol passes.

The host test compares all page counters with explicit sets, including
unaligned page boundaries and instructions within large inputs. The trace
covered 21525 of 75337 linker inputs with 12737850 matching first entries
across 7277 intervals. The model counts each code page once per interval
using the address of each entered block. Keep the total interval count,
total per-phase count and individual launch and reopen counts from
increasing for each app at both 4 and 8 KiB. Choose the lowest combined
interval byte count among the qualifying orders. The selected shared
order groups inputs by matching phase sets, orders neighboring groups
by the number of differing phases and splits large groups by interval
co-occurrence. Cold inputs retain their relative order.

| Application | Page KiB | Interval sum before and after | Launch | Reopen |
| --- | ---: | ---: | ---: | ---: |
| Calc | 4 | 123475 to 97378 | 942 to 852 | 1077 to 990 |
| Writer | 4 | 77994 to 61873 | 899 to 805 | 1027 to 931 |
| Draw | 4 | 252234 to 198383 | 1089 to 1014 | 1152 to 1077 |
| Calc | 8 | 92166 to 73059 | 523 to 449 | 589 to 513 |
| Writer | 8 | 57759 to 45828 | 496 to 427 | 565 to 483 |
| Draw | 8 | 186737 to 148118 | 582 to 522 | 614 to 556 |

The control with every original selector listed in address order
reproduced both binaries byte for byte. The trial moved all 75337
contributions and preserved the 39087488-byte code extent. The initial
byte comparison of the dynamic table rejected the trial. GNU nm and
readelf located the only difference at DT_INIT. The startup function
_init moved from 0x3f5f4c to 0x31fcb8. The verifier requires that tag
to follow its original input and offset, with all other dynamic bytes
unchanged. Both links passed 12963 function destination checks and
retained the same 7090 external writes on 62 target pages.

The staged manifest SHA256 is
86946d55fc32c3c17decd62dc4e3b8f56962ea95067e778a0e561310097fd1cc.
Only soffice.bin and 12 clients changed from 327. All 3225 files,
228 office images, 16 SDK dependencies, launcher, registry, font cache
and fixed-call checks passed on the host. The assembler reproduced
all 7111 distinct destinations. These are in-sample layout estimates
and cross-build checks. Runtime behavior, physical page residency,
CPU, swap and disk traffic for 328 still require measurement.

#### QEMU SS2 results at 16 MiB for 90ba7ad0a

Install the 328 manifest as in 324 on its own private 64 MiB guest.
Verify package-ufs251.py against the halted installation disk and generate
a new UFS extent map. Run a fresh private 16 MiB child with 8-plane
Solaris 2.5.1 CDE, a 4194304 byte/s disk cap and no execution plugin.
Use the same 324 launch order, navigation reference and phase markers.
Run report-suite251.sh, compare-suite251.py --check-render and
check-service-startup251.py. Check the 16 MiB run with the provenance
and measurement functions from pressure-curve251.py and run both
--repeat and --repeat-objects in core-traffic251.py with the new map.

Each column is one run of all six launches. Reads and writes are
guest disk traffic. The launch-only rows cover the LibreOffice directory
and include filesystem read-ahead. Count a sector again if it is reread
within the same launch.

| Metric | 324 | 328 |
| --- | ---: | ---: |
| Guest reads MiB | 1831.25 | 1558.54 |
| Swap reads included above MiB | 414.77 | 366.67 |
| Guest writes MiB | 293.63 | 270.21 |
| Office major faults | 236879 | 196243 |
| Office CPU seconds | 135.378 | 128.918 |
| Peak sampled RSS KiB | 9616 | 9688 |
| Peak sampled brk KiB | 6064 | 6056 |
| Office launch reads MiB | 771.15 | 632.71 |
| Repeated launch reads MiB | 613.74 | 478.96 |
| Repeated launch code MiB | 313.99 | 246.31 |
| Repeated launch lookup MiB | 150.11 | 101.63 |

Reads before shutdown fell from 1571.61 to 1338.66 MiB across startup,
interaction and save. Full workload reads fell in Calc from 617.58 to
538.89 MiB, Writer from 574.60 to 488.10 MiB and Draw from 639.07 to
531.55 MiB. Draw CPU rose from 48.452 to 50.766 seconds. The host
recorded swap activity in both runs. Both QEMU processes reported zero
host page-ins. This compares the combined changes in 326 through 328.
The 327 diagnostic has different RAM and instrumentation. Neither the
model nor this comparison isolates the contribution of an individual
change. The lower disk traffic still leaves substantial paging.

All 3225 installed files verified. All six launches passed the service
and font-cache checks. Calc retained 21, its formula and 42. Writer
retained both paragraphs. Draw retained the edit and all 24 pages.
All 17 content probes passed. All eight Calc and seven Draw frames
matched 324 exactly. Four of ten Writer frames matched exactly. Each
remaining difference fit a 2 by 16 pixel rectangle consistent with the
caret. Interactive usability and physical SPARC performance remain open.

### SPARC desktop data layout (329 to 331)

329 ran the 328 package unchanged on the single-CPU 64 MiB SS2 emulator.
The host diagnostic requires text from that exact package and loader.
Use matching block addresses from the earlier execution trace. From
lo-replay on the macOS host, build and configure the QEMU plugin with

    clang -Wall -Wextra -Werror -O2 -bundle -undefined dynamic_lookup \
        -I"$qemu/include/plugins" $(pkg-config --cflags glib-2.0) \
        ss2-16/desktop-read251.c -o "$scratch/read.dylib"
    python3 ss2-16/desktop-images251.py "$program" "$sdk/lib/ld.so.1" \
        "$trace327/blocks52" >"$scratch/images"

With a fresh working directory for the existing six-launch phase driver,
add the following QEMU argument and keep the phase log tags52

    -plugin "$scratch/read.dylib,out=$run/reads329,phase=$run/phase52,images=$scratch/images"

The plugin records the first reader of each four-byte word in intervals
of at most 32768 matching loads, split at phase boundaries. It excludes
stores, unmatched code and single-instruction blocks. A matching virtual
address and instruction sequence cannot prove process identity.
The 31 phases yielded 2327405 first reads in 907 intervals. Validate the
stream, layout constraints and negative cases before regenerating the order

    python3 ss2-16/desktop-words251.py "$program/soffice.bin" "$run"
    python3 media251/check-data-words251.py "$program/soffice.bin" \
        "$link328/exec.map" "$link328/order.ld"
    python3 media251/data-words251.py "$program/soffice.bin" \
        "$link328/soffice.bin" "$link328/exec.map" "$link328/order.ld" \
        "$run" "$scratch/placed.ld" "$scratch/actual.bin"

Keep the original link paths when transferring inputs to the cross build.
Repeat the 328 recipe with three additional arguments

    bash media251/resident-core251.sh "$merged" "$registry" "$frames" \
        "$trial" "$unclustered" "$link323" "$textOrder328" \
        "$link328" "$scratch/placed.ld" "$scratch/actual.bin"

The optional final argument seeds the merged string pool. Only complete
aligned groups move. The linker retains the original text order and
relocation write cluster. The audit link retains the old layout with
relocations. The verifier reconstructs the expected new file from
the original bytes, the permutations and the SPARC reference sites.
The 330 control reversed the table groups. A separate control reversed
the movable strings. Neither control was packaged.

The following counts are distinct 4 KiB pages per application over both
launches in each modeled region. The model checks 4 and 8 KiB pages,
initial launch and reopen, totals by phase, totals by interval and
distinct counts. Regions are scored separately and may share pages.

| Region | Calc | Writer | Draw |
| --- | ---: | ---: | ---: |
| Movable constants | 58 to 47 | 56 to 46 | 59 to 46 |
| Relocatable read-only tables | 76 to 35 | 79 to 35 | 85 to 35 |
| Merged strings | 79 to 9 | 77 to 9 | 83 to 8 |

All three saved documents passed content checks in 329. Of 25 full
frames, 18 matched the 16 MiB 328 reference exactly. Seven differences
fit within rectangles two pixels wide and 16 or 17 pixels high.
All 17 document probes passed. This diagnostic run supplies no speed,
RAM or disk comparison.

331 moved 23667 of 23714 groups. The audit verified 204603 instruction
references, 16847 read-only table references, 916 writable data references
and 694 symbol values. The 7090 external writes still target 62 pages.
Only libreoffice/program/soffice.bin changed in the staged manifest.
All 3225 files, 228 office images, 16 SDK dependencies, launcher,
registry, font cache, 7136 fixed references and 14373 call slots
passed host checks. The 7111 distinct destinations matched both the
SPARC assembler and the previous package. Manifest SHA256 is
4f2ede56890e0ab64df0da4eaf87e25bb68767d196bdcbdd9b751fe124898dc3.
These are in-sample projections and host checks. The new layout still
requires 16 MiB runtime measurement and separate hardware validation.

### Desktop dynamic names (332)

Run with the 329 profile from the exact 328 installed executable and
the complete 331 staged control. The two installations have identical
section layouts, name strings, symbol order, function addresses, hash
chains, versions and relocation requests. Only constant addresses may
differ among the symbol values. From lo-replay run

    python3 media251/desktop-names251.py "$program331" \
        "$program328/soffice.bin" "$run329" "$scratch/names.order"
    python3 media251/check-desktop-names251.py "$program331" \
        "$program328/soffice.bin" "$run329" "$scratch/names.order"

Repeat the integrated stage from 331 with the additional option
`--desktop-name-order "$scratch/names.order"`. Pass the same order
as the fourth argument to check-resident-calls251.py. The order must
match both input and output executable digests. A missing or unmatched
requested order fails staging. The executable uses no profile at runtime.

The trace touched 11150 names or adjacent strings in the same four-byte
words. The planner retains the first 14405 symbol offsets through the
last statically probed symbol, including unresolved searches and optional
clients. A broader frequency reordering increased static misses. The
selected order groups the remaining names by number of intervals and
first observed read. All 50 static page costs were unchanged. An
independent byte walk checked the modeled counts on both layouts,
including adjacent names sharing a word. Seven negative cases passed.

| Application | Page KiB | Distinct pages | Sum across intervals |
| --- | ---: | ---: | ---: |
| Calc | 4 | 255 to 225 | 6535 to 5994 |
| Writer | 4 | 255 to 225 | 6035 to 5483 |
| Draw | 4 | 255 to 225 | 6033 to 5541 |
| Calc | 8 | 128 to 114 | 4523 to 4114 |
| Writer | 8 | 128 to 114 | 4127 to 3730 |
| Draw | 8 | 128 to 114 | 4154 to 3807 |

3434 symbol name offsets changed. All strings, versions, addresses
and lookup chains were retained. Only soffice.bin changed from 331.
All 3225 package files, 228 office images, 16 SDK dependencies, launcher,
registry, font cache, 7136 module references and 14373 call slots passed
the host checks. The 7111 destinations matched the 331 assembler output.
Manifest SHA256 is
12f00808709f21762469c41e806f6c45937c381fb759204a9ea902cd9946584f.

The counts project the recorded byte spans onto a different layout.
They cannot predict the Solaris eviction sequence or disk read-ahead.
Measure 331 and 332 together against 328 at 16 MiB.

### Deferred XML parser storage (333)

The configuration library in 332 matches the 322 demand-trees candidate.
Use the 322 build directory with its private XML reader and object list.
From media251 in the cross environment run

    bash config-node-build251.sh "$base322" "$trial" registry-text

The initial build missed the private xmlreader/xmlreader.hxx declaration
for fragment readers. Copying the control header before compiling all
31 objects fixed that build failure. The control reproduced the 522472
byte library. The 522712 byte candidate retained the same dynamic
contract. Only libconfigmgrlo.so changed in the 3225 file integration
against 332. The 332 name order, destination bytes, launcher, registry,
font cache, 228 office images and 16 SDK dependency checks passed.
Manifest SHA256 is
712d70344cd6ad6ca57cc7035ffd885634cf1dac950c9d16003603a6932609f5.

Allocate name and value slots separately on first use. Only the
deferred filter reader can borrow storage across parser instances.
One registry owns at most one idle pair of arrays of 64 and 128
OUString references. Their payload can remain live until replacement
or registry destruction. Each parser keeps exclusive ownership while
working. Errors discard its borrowed slots. Layer application still
occurs on a detached copy and parsing state remains local. Normal XCS
and XCU readers keep private caches.

    python3 check-registry-text251.py "$base322/configmgr/source" \
        "$trial/configmgr/source" "$program332/../share/registry"

The host ASan and UBSan fixture runs the old and new helpers with a
stand-in UTF-16 decoder on names and scalar XML samples. It supplies
all 666 indexed fragments in file order. 5883 samples required 5839
decoder calls with fresh caches and 1437 with reuse. Peak slot content
was 5037 UTF-16 code units. The fixture includes hash collisions,
mutable input, nested borrowing, malformed input, retry, isolation and
4000 concurrent transfers. This is a field replay. It does not establish
which records the office applications access. Check unused and repeated
access, overrides, errors, actual allocations, CPU and disk activity in
the next integrated guest batch. Run 332 excludes this change.

### Empty drawing view caches (334)

The 64 MiB allocation diagnostic in 321 showed 734 live pairs of
512 and 32 byte requests under SPARC return site 0x374230 at Draw
open (phase 5/23), 731 at save (5/28) and 710 at reopen (6/30).
The 318 link map and disassembly place the site in the ViewContact
constructor. The common deque allocator body alone does not identify
the owner. The 399296 bytes at open include populated caches. They
are requested bytes, not a prediction of savings or resident pages.

The source replay defers the retained primitive container until the
first nonempty result, preserves existing bitmaps on equal results and
releases the container on empty results or removal of all view object
contacts. Empty visits remain synchronous and const. Padding preserves
the private SPARC layout for the diagnostic relink.

From media251 use an unmodified source input and the original shared
compile directory with its build log. Use fresh trial and linked paths.

    python3 check-view-cache251.py /src
    python3 view-cache-build251.py "$shared" "$work/trial"
    bash resident-core251.sh --view-cache "$link331" "$work/trial" \
        "$merged318" "$registry" "$frames" "$work/linked"

The host ASan and UBSan comparison extracts both method bodies with
stand-ins for the container and visitor. 508 visits matched, including
equal and changed sequences, exceptions and 250 resets. Constructing
734 unused contacts created zero retained containers instead of 734.
The control reproduced viewcontact.o. The base size, alignment and
derived probe size remained 60, 4 and 64 bytes on SPARC. The linked
core retained 17846 symbol entries and 7090 external writes on 62 pages.

Prepare and verify an unplaced fixed-call control as in 328. Transfer
the 332 name order against that control before the final stage.

    python3 view-cache-names251.py "$program331" "$work/check-control" \
        "$order332" "$work/names.order"

Stage as in 332 with the new core, regenerated order and 333 registry
library. Only soffice.bin and twelve call clients changed from 333.
All 3225 files, 228 office images, 16 SDK dependencies, registry,
launcher, font cache, 7136 module references, 14373 call slots and
7111 destinations passed the host checks. Manifest SHA256 is
e5cb7f8f1cd6e3ddac82cdbace626d289b3bc72a2709fe97b29237cd286bf825.

The integrated diagnostic replaces one object. A clean replay of all
header consumers and a guest comparison of drawing, invalidation,
scrolling, save, reopen, heap and disk activity remain pending.
The 332 guest does not include this change.

### SS2 full desktop comparison for 331 and 332

The package at bd3ccf2ba5e58d088cca7ce02828eea60ed6683d includes the
331 constant layout and 332 name layout. It excludes 333 through 335.
The guest reported 16 MiB, 8 planes at the root window, and a 4194304
byte/s storage cap in the run settings. This is one QEMU SS2 comparison
with 328 using Solaris 2.5.1 and CDE. It is not a physical benchmark.
Run report-suite251.sh with both run directories and their UFS maps,
compare-suite251.py with --check-render, check-service-startup251.py
and the 16 MiB verification and measurement functions in pressure-curve251.py.

| Six launches and exits | 328 | 332 |
| --- | ---: | ---: |
| Guest reads MiB | 1558.542 | 1538.112 |
| Swap reads MiB included above | 366.672 | 365.422 |
| Guest writes MiB | 270.213 | 269.985 |
| Sampled office CPU seconds | 128.918 | 128.080 |
| Sampled major faults | 196243 | 192595 |
| Sampled peak RSS KiB | 9688 | 9604 |
| Sampled peak brk KiB | 6056 | 6056 |
| Launch installation reads MiB | 632.707 | 620.468 |
| Repeated launch installation reads MiB | 478.965 | 469.515 |

| Application | Read MiB | Swap read MiB | CPU s | Major faults | Peak RSS KiB | Peak brk KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Calc | 528.357 | 121.176 | 42.131 | 65480 | 9348 | 5064 |
| Writer | 492.810 | 113.547 | 39.718 | 61746 | 9604 | 4672 |
| Draw | 516.945 | 130.699 | 46.231 | 65369 | 9508 | 6056 |

The per-application figures combine each first launch with its reopen.
The total also includes time between processes. Summing the RSS maxima
would misrepresent concurrent use. In the startup phases reads dropped
from 1030.124 to 1019.783 MiB. Interactive reads rose from 189.478 to
191.760 MiB. Writer read 4.706 MiB more and used 2.256 s more CPU.
The layout change has not solved paging. There is no repeatability or
isolated attribution claim for differences this small.

All 17 content probes and the Writer navigation checks passed. Calc
retained 21 and 42 and the doubling formula, Writer retained the two
paragraphs and Draw retained 24 page labels including the edit.
All 8 Calc and 7 Draw captures matched 328. The four changed Writer
frames each differed in exactly a 2 by 16 pixel caret rectangle.
The initial all-black versus all-white comparison was too restrictive.
Some carets intersected antialiased glyphs. The evidence records both
pixel values and absolute positions for all 32 changed pixels per frame.

The first visible downward movement fell in the host observation
interval 1.017–1.540 s for Calc, 0–0.526 s for Writer and 1.016–1.538 s
for Draw. Return movement was 1.012–1.538 s, 0–0.521 s and 0–0.534 s
respectively. These are visual polling bounds, separate from CPU time.
The service catalog opened 93 to 105 of 871 records per process.
Each launch read 67584 bytes of font cache, and still read between
928768 and 1665024 bytes of input font files. Both stopped overlays
were retired after preserving the logs, comparison tables, screenshots
and hashes.

### Indexed live Draw thumbnails (335)

The 321 allocation sample at Draw open contained seven live requests
for 46740 bytes each. The matched 303 libsdlo.so text identified the
three frames at offsets 0x17e934, 0x199894 and 0x199ccc as RenderPage,
BitmapFactory::CreateBitmap and QueueProcessor::ProcessOneRequest.
The same counts and sizes appeared at navigation, save and reopen.

The sliding window retains the current visible pages and a neighbor
on either side. Keep writing the original bitmap to the private DIB
store. Only after that write succeeds, index native top-down 32-bit
ARGB and XRGB thumbnails with 1025 to 262144 pixels and at most 256
different four-byte words. Higher color counts keep full precision.
This uses neither dithering nor PNG. Unpacking on demand reconstructs
a fresh bitmap, preserving all four bytes, scanline format, preferred
size and map mode. The index is shared during cache recycling and is
released on hiding or replacement. Paint-time allocation and expansion
can cost CPU. A count of seven source buffers is insufficient to
predict how many are eligible or how much memory Solaris can reclaim.

Use the 125 pages list and original SlsBitmapCache251.cxx with the
media251 preview sources, the 303 module link directory and its
desktop251 module path. Compile both the control and generated cache
under their original basename with the flags in preview-demand251.sh.
Use a control subdirectory and a separate diagnostic working directory.

    python3 preview-demand251.py
    python3 check-preview-index251.py SlsBitmapCache251.cxx
    python3 check-preview-storage251.py
    python3 preview-index-link251.py "$tables303"

The sanitizer test extracts the generated cache methods and uses
stand-ins for the bitmap and disk codec. It covered 16 color and
format combinations, four size cases and five exclusion or failure
paths. It exercises unaligned rows, collisions, reuse, invalidation,
marked bitmaps, disk eviction, restoration and failed reads. The
separate private-file check requires write access to /var/tmp.
Both passed. The original SPARC cache object matched byte for byte.
The two control links reproduced the 319 Draw binaries before and
after localizing support tables. Both candidate links retained their
respective dependencies and symbol contracts.

Repeat the 319 layout and nonresident control stages with the new
Draw library, then use the 334 core, configuration and name layout.
The three lookup models were unchanged. The 3225 file package passed
the 228 office and 16 SDK image checks, registry, font, launcher and
fixed-call validation. The 14373 slots still reference the same 7111
destinations. The assembly and expected bytes matched 334, including
its independently assembled result. Only libsdlo.so changed from 334.
Manifest SHA256 is
1fcb667e8337c2601d87f988b653e238bdf13e08cfb0b4f370cf4c45808b331b.

Check visible thumbnail pixels and measurements under the guest limit.
A separate traced 24-page outward and return pass is still required
to measure indexing eligibility and disk restoration. Do not compare
the combined 333–335 package to 332 as a test of indexing alone.

### Stable configuration member storage (336)

Use the 333 registry-text candidate as the base for the complete
private library. From media251 in the SPARC cross environment run

    bash config-node-build251.sh "$registry333" "$work/trial" member-directory
    bash member-directory-size251.sh "$registry333" "$work/trial"
    python3 check-member-directory251.py "$work/trial/configmgr/source"

The 321 allocation trace at Calc open included 54 live page allocations
totaling 217080 bytes from the Boost map node pool. Those counts predate
the later schema changes. This trial keeps the length-first string order
and uses a sorted vector of pointers to pooled key and reference pairs.
Inserting and removing siblings can shift pointers. A live cursor checks
its saved position and searches by its pinned key if the position has
moved. Whole-map transfer is confined to detached registry construction.
The retained single-entry lookup cache holds the pair address and is
cleared on mutation. Frozen values still detach on access.

| Compiler-emitted SPARC size | 333 bytes | 336 bytes |
| --- | ---: | ---: |
| Occupied member excluding spare capacity | 20 | 8 plus 4 |
| NodeMap | 24 | 20 |
| GroupNode | 52 | 48 |
| SetNode | 68 | 64 |
| PropertyNode | 28 | 28 |
| Traversal cursor | 4 | 12 |

The directory can reserve unused slots, and larger sets may cost more
CPU on insertion. The sizes exclude allocator costs. The host sanitizer
test uses the actual generated wrapper, comparator and directory with
stand-in strings, references and nodes. It compared 50000 operations
against an ordered map, held a cursor and value address across sibling
changes, checked forward and reverse order, and covered frozen clones,
load failure and retry, cache invalidation, transfer, copy exceptions
and return of empty pages.

All 31 translation units were rebuilt. The 522712 byte control matched
333 and the 522648 byte candidate preserved its dynamic contract.
Staging from 335 changed only libconfigmgrlo.so. Checks passed for
3225 files, 228 office images, 16 SDK dependencies, the launcher,
registry, font cache and 14373 slots with 7111 distinct destinations.
The package manifest SHA256 is
14badd4fc64d459384b743643b3a5c53612aa8ff57d8b5393df42aa08aae4fd4.

The 335 guest excludes this trial. Verify registry reads, first and
repeat use, overrides and invalid input with the next integrated batch.
Measure heap, CPU and paging before drawing conclusions from the sizes.

### On-demand settings within components (337)

The private build starts with the 336 configuration tree. In media251 run

    bash config-node-build251.sh "$member336" "$work/trial" schema-groups
    python3 check-schema-groups251.py "$registry336" "$registry337"

Stage the candidate with stage-integrated251.py and the 336 inputs.
The new pass runs after the component split. It keeps all defaults and
overrides in the original XML order. Only direct component groups with
four or more properties and a known, self-contained grammar receive
length markers. Templates, sets, node references, user layers, extension
files and cross-component references are outside this pass.

The group identity is available when its parent is parsed. Member access,
cloning, a schema merge or a dependent configuration update can cause
first use. Replay uses the original layer and a borrowed span backed by
a reference to the mapped file. A temporary component receives the
members. Only a complete parse can transfer them to the original group.
A failed request retains its source and releases the recursion guard.
SST251_UI_TRACE prints schema251 with the URL, group name and length
on successful loading.

The first SPARC link added memchr. A bounded scan removed that dependency.
Rebuilding all 31 units then matched the 522648 byte control and preserved
the dynamic contract. The candidate is 530840 bytes. There are 91 groups
and 1472 properties in 15 files with 147299 bytes of group bodies and
1870 bytes of new attributes. This is coverage, not memory saved.
The host check parsed every marked slice, compared its complete member
order and values, recovered every original registry byte, rejected
duplicate indexing, changed content, missing and wrong lengths, and
ran the actual span method under ASan and UBSan on synthetic reader
state including truncated buffers and inner closing tags.

The 3225-file package differs from 336 only in libconfigmgrlo.so and the
15 registry inputs. Launcher checks, 228 office images, 16 SDK dependencies,
font setup and all 14373 fixed slots passed. Package manifest SHA256
4e789903babe4ebce78a41b87580d3418ef6c2d1af169b19e2b75d593012d0ef.

The current 335 guest excludes 336 and 337. The next integrated run needs
actual parser first and repeat access, overrides, failure and retry,
all three applications and paging. No host check proves a guest saving.

### UNO service name storage and per-process settings coverage (338)

The 321 allocation report at Calc open attributed 61440, 40960 and
21504 bytes to three reservations by the service catalog. In the
ordinary registration parser, store a common dotted ASCII prefix once,
a suffix per unique name and the kind in the low two bits of each
slot's row index. Use exact comparisons on both parts. Long and Unicode
names retain the entire original string. A bounded dictionary search
can choose a literal suffix without changing provider resolution.

Run check-service-catalog251.py on the 337 and 338 sources with the
staged program directory. Both host sanitizer checks covered all 871
implementations and 1963 registrations, collisions, aliases, ordering,
singleton identity, additions, removals, missing and repeated resolution,
and full expansion. The candidate also checked byte boundaries through
255, Unicode, embedded NUL, long names, dictionary saturation and growth.
The decoded 59271 unique ASCII bytes used 35508 bytes and 220 prefixes.

Rebuild servicemanager.cxx with the 310 flags and -Os, replacing only its
object and order-file path in the 320 link. Rebuild the unmodified
control first. Its object and stripped library matched. Both SPARC
libraries were 1078168 bytes and the dynamic contracts matched. The
three SPARC reservations should now total 82944 bytes plus a 1024-byte
prefix directory, two counters and ordinary allocator overhead.
Verify actual capacity and total memory in the guest.

Use the 337 staging arguments plus the new helper. Forward storage251 and
schema251 in the marked exercise and run check-service-startup251.py on
the complete capture. The latter checks storage at initialization and
disposal and matches first uses against installed group spans. The first
staging attempt retained the old diagnostic selector and could not
supply these events. The final 3225-file tree changed only the helper and
exercise251.sh. Host package, 228 office images, 16 SDK libraries, launcher,
schema, font and 14373 direct call checks passed. Manifest SHA256
d9c0d01dbe1e4636de959bd9cf08976753a2378eed5a703967dcf416ed6ade48.

The 335 comparison excludes this change and both previous configuration
changes. Guest and physical results for this package remain outstanding.

### SS2 desktop 335 and Draw navigation on 338 (339)

Use the 332 and 335 installations with the six-launch test, one application
at a time, Solaris 2.5.1, CDE, GX depth 8, 16 MiB total and a 4 MiB/s disk
limit. In ss2-16 run the 332 comparison plus

    python3 check-preview-pixels251.py "$run332" "$run335"

All 17 content checks passed. All eight Calc and seven Draw frames were
identical. Six of ten Writer frames differed in a single 2 by 16 pixel
rectangle consistent with the caret. The five visible thumbnails and the
entire sampled page strip matched in all seven Draw frames. The saved files
retained 21, the formula and 42, both Writer paragraphs and all 24 pages.

| QEMU SS2 totals | 332 | 335 |
| --- | ---: | ---: |
| Guest reads MiB | 1538.112 | 1551.854 |
| Swap reads MiB | 365.422 | 365.855 |
| Guest writes MiB | 269.985 | 265.441 |
| Repeated package launch reads MiB | 469.515 | 470.021 |
| Guest CPU seconds | 128.080 | 146.581 |
| Major faults | 192595 | 192963 |
| Largest sampled process RSS KiB | 9604 | 9648 |
| Largest sampled brk KiB | 6056 | 5304 |

Draw's CPU rose from 46.231 to 60.938 seconds. The reduction in the
sampled heap extent did not translate to lower paging. This single pair
combines the XML, drawing view and thumbnail changes. It cannot isolate
the cause of the CPU increase.

Use a separate fresh overlay of the stopped 338 installation for the
longer Draw diagnostic. Start with a focused CDE terminal and the same
disk limit at 64 MiB. From the lab with keys.py, mouse.py and MEDIA251 set,
run the following with a new output directory.

    bash "$MEDIA251/../ss2-16/preview-trip251.sh" "$vm" "$vm/roundtrip"

In the 338 run, the seven captures showed five thumbnails at each stop.
The page canvas pixels matched at pages 16, 8 and 1 on return. The process
log recorded 24 renders, 24 writes, 17 disk reads and no offscreen bitmap
bytes outside the retained window. Each initial 95 by 123 index occupied
12741 bytes. The 17 reads restored 35055-byte bitmaps without an index.
Peak retained bitmap accounting reached 315495 bytes. This is a restore
cost still to address. The 64 MiB diagnostic sampled peak RSS of 30532 KiB
and brk of 5472 KiB. Keep this separate from 16 MiB comparisons and
pending hardware checks.

### Built-in language lookup on demand (340)

The earlier 321 allocation sample showed 579 live allocations of
112 bytes apiece at one language implementation site. Checking whether
a spelling was a recognized fallback enumerated the entire language
registry, populating two persistent lookup maps in the process.

Generate the sorted spellings with the build machine's objects and
the same upstream implementation. Preserve case-sensitive membership,
case-insensitive name lookup, the identities of built-in IDs and the
original first-use point. Dynamic registrations still use the ordinary
maps. Host enumeration found 643 input mappings, 858 spellings, 526
canonical names and 556 reserved IDs. SPARC code and constant data
together grew by 7878 bytes. No new library is required on Solaris.

In a fresh build directory with the matching workdir_for_build run

    bash "$media/check-known-tags251.sh"
    bash "$media/tag251.sh" --demand "$out" "$shared/libstdc++.so.6"

The native test links upstream language objects and compares BCP 47
text, locale fields, numeric IDs and complete fallback lists. A first
candidate omitted cross-registration. It changed 97 forward results
and 129 in reverse, including es-419. A second candidate registered
names on demand but missed suggested ID collisions including no.
It changed 45 forward results. Exclude both builds.

The final comparison matched 2591 results in each of three orders and
ten sparse queries. Both binaries emitted the same eight liblangtag
diagnostics in each large sequence. The sparse run emitted none. Its
final ID and name map sizes changed from 559 and 528 to eight and
eight. The last two repeated requests added no entries. These are
host map counts, with no inference about target RAM or latency.

Use the resulting library as --tag-demand in the 338 integrated stage.
The unchanged 208 control reproduced its installed digest. The new
library dropped exactly two hash-table destructor symbols and three
imports. Staging rejects an unexpected contract or any office client
referencing either removed symbol. All other package files matched 338.
All 3225 files, 228 office images, 16 SDK libraries, launch scripts,
registry checks, font cache tests and 14373 fixed calls passed.
Manifest SHA256 is
975470b183c05edf0ae7d1be5d63c314a8c41defd5a1f1559494fa81a5540008.

The 338 guest run excludes this change. Verify the new library with
the next integrated package. Physical SPARC testing remains pending.

### Indexed Draw preview storage (341)

The 338 guest kept 12741 bytes per newly indexed page but restored
35055 bytes on every disk hit. Keep the private record descriptor
with its size, map mode, preferred dimensions, format and color count.
For an eligible bitmap, write just the used four-byte palette entries
and one byte per pixel. Read both directly into the index on return.
High-color or otherwise incompatible sources retain full-precision DIB
storage. A failed indexed write leaves the original live preview intact.
A failed read invalidates its record. No PNG codec participates.

Repeat the 335 module build, storage tests and layout checks with
the 340 desktop, registry and language inputs. The host cache test
uses the actual unlinked file for indexed entries and exercises
unaligned bitmaps, both formats, 256 and 257 colors, truncation,
invalid indices, unavailable blocks, metadata and shared eviction.
A 95 by 123 ten-color example used one 16 KiB block and 11725 bytes
of payload. The memory and disk figures on SPARC remain to be checked.

Run the 339 navigation procedure with this revision's scripts.
check-preview-roundtrip251.py --indexed after the log argument
additionally requires a matching index for every disk write and read,
correct lengths and a bounded window. It rejected the archived 338
trace with "Missing compact disk restores".

Both control links matched. Both new SPARC links retained the symbol
and dependency contracts. The three layout models matched the control.
Only libsdlo.so changed in the staged 3225-file tree relative to 340.
The 228 office images, 16 SDK libraries, launcher, font and registry
checks and all 14373 fixed calls passed. Manifest SHA256 is
9abdf85637f0b78c75b5cee5ab43ee42891f8cc969dc74d985c84fba50feae4e.
Target navigation, 16 MiB performance and physical tests remain pending.

### Shared keys for filter and type discovery (342)

The 321 allocation trace counted 2290 live 28-byte registry nodes
and 435 52-byte bucket allocations in Calc. This includes complete
entries. Do not treat the total as recoverable memory.

Keep standard discovery values in the provider's UNO sequence, sharing
the key sequence across records. Use the original subset comparator
and preserve explicit void properties, absent flags, type names and
the key insertion order on expansion. Full loading, old registrations,
translations, edits, provider exceptions and installed-module checks
remain with the filter framework. Reject an inconsistent property count
before indexing. The cache lock protects both forms. Clones copy any
editable map and share only immutable sequences.

Use the 123 replay sources and strict desktop linker from 260.
Place the previous 396600-byte libfilterconfiglo.so alongside the new
output directory. SHA256 of that input is
fcc657228273c4ae1ccf274f07fcf4cf8693913c7b16910f7cf50457261516d9.
Use the original private unwind setup for this library. A control
built with the shared unwind recipe failed comparison and was rejected.

    unset SST251_SHARED_UNWIND
    python3 "$media/filter-named-build251.py" --entries "$series123" "$new" "$replay"
    python3 "$media/check-filter-named251.py" "$new/candidate"
    bash "$media/check-filter-entry251.sh" "$new/candidate"

The corrected control matched byte for byte. Rebuilding all ten private
clients produced a 403240-byte SPARC library with the same dynamic symbol
names, kinds, SONAME and dependencies. The named provider harness passed.
The sanitizer test uses the generated cacheitem.cxx with native UNO and
comphelper libraries. It compared required and excluded property matches,
sequence subsets, missing and void values, packed order and state flags,
replacement, updates and independent edit snapshots against CacheItem.
The first native link exposed a missing Sequence.hxx include. Both builds
were repeated with the self-contained header.

Replace only the filter library in the 341 program inputs and repeat
integrated staging. Only libreoffice/program/libfilterconfiglo.so changed
among 3225 files. The launcher, registry, font, image and fixed-call
checks passed, including 14373 slots in 12 clients. Manifest SHA256 is
7efe714c6a734018a7516272ac67d40bbbf8672adbe279b03fbfb882d2ef5c79.
Target memory, paging, edit and reopen behavior remain unmeasured for
this change. Check first and repeated use, overrides and missing
providers in Solaris separately from host checks.

### SS2 desktop 338 and fixed addresses in 343

Run the 338 manifest on a verified private UFS overlay in QEMU.
Use the 305 procedure at 16 MiB with Solaris 2.5.1, 8-bit GX CDE,
a 4 MiB/s disk cap and one guest. Run report-suite251.sh against
335, compare-suite251.py --check-render, check-preview-pixels251.py,
check-service-startup251.py and the pressure-curve251.py measurement
and provenance checks at 16 MiB. Guest bytes include read-ahead.
The six launches include both opens and reopens of the three apps.

| Metric | 335 | 338 |
| --- | ---: | ---: |
| Total guest reads MiB | 1551.85 | 1512.45 |
| Swap reads MiB | 365.86 | 349.11 |
| Guest writes MiB | 265.44 | 257.64 |
| Repeated package reads during launches MiB | 470.02 | 462.70 |
| Office major faults | 192963 | 184518 |
| Peak sampled RSS KiB | 9648 | 9776 |
| Peak sampled brk KiB | 5304 | 5200 |
| Sampled office CPU seconds | 146.581 | 180.870 |

All 17 content probes passed. All 8 Calc and 7 Draw frames matched,
including five visible thumbnails in each Draw capture. Three of
the 10 Writer frames differed only within 2 by 16 caret rectangles.
Calc retained 21, the doubling formula and 42, Writer both paragraphs,
and Draw the edit and all 24 pages. The service catalog used 35508
bytes of string storage in a 36864-byte reservation at initialization
and disposal in all six processes. Calc loaded 32 of 91 deferred
schema groups, Writer 41 and Draw 28 on both opens.

This single comparison recorded fewer reads and higher sampled CPU.
Calc CPU rose from 41.050 to 74.154 seconds and Writer from 44.593
to 57.082. Draw fell from 60.938 to 49.634. Host swap-in and swap-out
in the approximate 338 Calc interval were 4648 and 6489 MiB versus
106 and 615 MiB during 335 Calc. These system-wide host counters do
not establish a cause or measure guest swap. Usability at 16 MiB
remains unproven. Preserve CPU as a regression to investigate.

#### Indexed thumbnail round trip on 342

On the same QEMU SS2 model in a separate 64 MiB CDE session,
run preview-trip251.sh from 341 with the 342 package. The 8-plane
GX display and 4 MiB/s disk cap matched the 339 diagnostic on
338. Run check-preview-roundtrip251.py with --indexed and
check-preview-pixels251.py with --roundtrip. Compare each full
1152 by 900 frame in RGB against its counterpart from 339.

| Counter | 338 package | 342 package |
| --- | ---: | ---: |
| Renders, disk writes, disk reads | 24, 24, 17 | 24, 24, 17 |
| Peak retained thumbnail bitmap bytes | 315495 | 114669 |
| Preview bytes written | 851472 | 281332 |
| Preview bytes read | 603126 | 199281 |
| Peak sampled office RSS KiB | 30532 | 29904 |
| Peak sampled brk KiB | 5472 | 4992 |
| Sampled office CPU seconds | 26.537 | 19.896 |
| Major faults | 3425 | 3372 |

All seven full frames matched pixel for pixel. There were five
visible thumbnails in each. No extra page renders occurred on return.
Each record held 11717 to 11729 bytes of pixel and palette data.
The counts cover payload, excluding filesystem overhead. There were
no offscreen bitmap bytes in the normal pool and no compactor starts.
Initial rendering still produced 46740 bytes per page before conversion.
The whole-process figures include language and filter changes and one
run per package. They do not isolate a CPU saving or qualify 16 MiB.

#### Offline desktop address resolution

Use identical 342 program and resident inputs. Run stage-integrated251.py
as in 342 to obtain the matched control. Run the original core and call
checks on that control. Stage again with --desktop-addresses in addition
to --resident-core and --desktop-name-order, then run

    python3 "$media/check-desktop-addresses251.py" "$control/tree" "$trial/tree" \
        "$sdk129" "$sdk/openwin/lib" "$sdk/lib"

The new pass runs after the fixed PLT and probe layout. It considers
only the executable and the same 12 private clients. Exclude duplicate
definitions across optional and required providers, including transitive
SDK libraries. Resolve only ordinary zero-addend R_SPARC_32 data and
R_SPARC_GLOB_DAT slots. Weak imports remain dynamic. The only eligible
weak definitions are unique executable C++ typeinfo and vtables. The
slots point to the original objects. No separate identity is created.
Keep these files together with their exact executable.

Validation reconstructed the original bytes of each image, including
DT_RELA and the distinct executable virtual and file offsets. Four
negative checks per image covered a wrong target, an unrelated text
change, nonzero padding and a competing provider. All 14373 fixed calls
remain intact. The 13 expected binaries changed in the 3225-file tree.
The launcher, registry, font, 228 office images and 16 SDK library
checks passed. Manifest SHA256 is
dae64ef54ab504a43ba0be7ff7760055ce7d02a7f845bc901cb53f8e653c4a38.

| Image | Fewer runtime writes | Target pages before and after | Modeled misses at 32 pages before and after |
| --- | ---: | ---: | --- |
| Desktop | 643 | 89 | Included with each module |
| Writer | 608 | 112 | 236 to 164 |
| Calc | 429 | 94 | 254 to 164 |
| Draw | 446 | 75 | 264 to 183 |

7081 fewer writes across all 13 images includes optional clients.
No decrease in the count of pages receiving writes. The probe model
uses a 32-page cache of symbol lookup data. At 64 pages the three
numbers were unchanged. Neither is an observed fault count. Solaris
startup, first and repeated optional use, CPU, paging, rendering and
physical hardware checks remain outstanding for 343.

### Read mandatory UNO parents on demand (344)

320 avoided building UNO type descriptions on the local query path.
The binary provider still constructed entire UNOIDL entities. Decode
only the ordered mandatory parents of the requested binary interface.
Keep the provider lock, precedence, optional provider handling, full
reflection and registration paths. Invalid parent records still throw.
Damage confined to a later member is diagnosed on full entity access.

In the replay container use the 338 helper trial, the matching 320
compile commands and a staged program with its three type registries.

    bash media251/interface-bases-build251.sh "$helper" "$commands" "$work/build"
    bash media251/check-interface-bases251.sh "$work/build" "$program" "$work/verified"
    python3 media251/check-query-bases251.py /tmp/check/workdir/UnoApiHeadersTarget /src/cppuhelper/source

Both SPARC controls matched exactly. Replace libunoidllo.so and
libuno_cppuhelpergcc3.so.3 together from build/trial. The pair grows
2672 bytes with unchanged library dependencies. Stage as for 343,
adding --desktop-probe-reference with the 342 installed program
directory. Pass that same directory after the name order argument
to check-resident-calls251.py on the pre-address tree. This reproduces
the placement used to collect the profile while checking every model
cost against current requests. The two name-profile digests and final
reference executable must match. Missing profile, wrong digest and
unmatched reference desktop were rejected.

The host sanitizer run compared 5519 registry names and 12 extra
results with the original native reader. All 5531 matched. One lookup
per interface for 1945 inputs took 2198 indexed string decodes versus
34014 through full entities. Ordered parents, annotations, precedence,
misses, failed reads, retry and full reflection checks passed. The
separate generated-header comparison passed 2973900 query pairs.

Only the two intended libraries changed from 343. All 3225 files,
228 office images, 16 SDK dependencies, 14373 fixed calls and 7081
resolved addresses passed host checks, including launcher, registry
and font cache tests. Manifest SHA256
6ce72016015905ae78e0a45bd1745505ee70d86fdcab688e8d9464a8bf8d31bf.
Decode counts measure host work on this corpus. Guest disk, CPU,
RAM, editing, rendering and physical checks remain pending.

### On-demand Pixman glyph slots (345)

The 321 Calc and Writer opening traces each showed a 131096-byte
allocation in libpixman-1.so.0 at 0x40ae0, the malloc call eight bytes
into pixman_glyph_cache_create at 0x40ad8. The matched 0.46.4
glyph cache reserved 32768 pointers on creation. Keep 256 slots
inline, growing the index at half occupancy through the original
capacity. Preserve glyph addresses, MRU order, pixel and glyph limits
and nested freeze semantics. Compact tombstones on outer thaw and
return to inline storage at 64 or fewer entries.

From media251/cairo251 in the replay container use fresh directories.

    bash glyph-slots-build251.sh "$work/slots"
    bash check-glyph-slots251.sh "$work/host"
    sparc-sun-solaris2.7-objdump -dr "$work"/slots/{control,trial}/glyph.o

The control translation unit matched the original object and the
linked control matched 229 local. Both SPARC compilations reported the
same ignored force_align_arg_pointer attribute. At glyph cache creation
the malloc argument changed from 0x20018 to 0x420 bytes. This reduces
the initial request by 130040 bytes. Growth temporarily holds both
slot vectors. At maximum capacity the cache retains 1032 more bytes
than before. These figures exclude glyph images and allocator costs.

The sanitized native test held 32768 handles through seven growth
steps, injected allocation failure at each boundary, retried and
checked full-table misses, nested thaw, MRU eviction, collisions,
compaction and shrink. Upstream glyph-test passed all 30000 cases
with checksum FA478A79.

Stage as for 344 with --glyph-slots pointing to the rebuilt slots
directory. Only libpixman-1.so.0 changed. Its text grew 424 bytes
while both files remained 388420 bytes with 242 dynamic symbols and
33 PLT entries. Dependency, symbol, loader, installation, font,
registry and launcher checks passed for 3225 files. Manifest SHA256
9862d2a06ba9fd9780d09c0dd3b4b54d3c31af7f47e8524ed0e0822e844b7c77.
Guest cache occupancy, RAM, CPU, paging, rendering and physical tests
remain pending.

### Cross-application launch reads (346)

In ss2-16, use the matched UFS map, verified guest directory and
installed tree. The fourth argument to the check is the report with
unrounded pressure-curve launch and section totals in MiB.

    python3 shared-reads251.py "$map" "$vm" "$tree"
    python3 check-shared-reads251.py "$map" "$vm" "$tree" "$totals"

This analysis counts each 512-byte sector's first read separately
for every open and reopen of each editor. It includes UFS read-ahead
within libreoffice/ and excludes End navigation, swap and unrelated
system traffic. The original startup-reuse251.py default includes End.
All 169 per-file histories for 338 matched that default after the change.

A shared sector in the table below was read at least twice in each
of the six launches. The shared column counts only reads after the
first in each launch. No sectors are matched across build versions.

| Package | Total RAM MiB | Repeated MiB | Shared repeated MiB |
| --- | ---: | ---: | ---: |
| 305 | 16 | 602.777 | 493.048 |
| 305 | 32 | 41.665 | 16.966 |
| 305 | 48 | 0.530 | 0 |
| 305 | 64 | 1.520 | 0 |
| 338 | 16 | 462.703 | 374.400 |
| 342 | 16 | 455.087 | 367.939 |

The 305 rows matched the published read, repeat and section totals
at the recorded precision. On both 338 and 342 the independent byte
union and ELF section counters agreed exactly. Test sector identity,
missing launches, invalid offsets, sizes and selection independence
with check-shared-reads251.py.

To test how concentrated these reads were, hold out one editor at a
time. Rank 4 KiB file ranges by the smaller of the other two editors'
repeat byte counts for each range. Measure repeat traffic there in
the held-out editor. Combine the three held-out results. At 342 a
128 KiB selection covered 1.68% of launch rereads, 1 MiB covered
12.13% and 4 MiB covered 41.54%. These are overlap statistics. They
do not simulate pinning ranges or predict the effects of freeing RAM.

#### QEMU 342 at 16 MiB

Use the same 338 procedure with 342, one SS2, Solaris 2.5.1,
8-bit GX CDE and a 4 MiB/s guest disk limit. The 3225-file staged
manifest SHA256 was
7efe714c6a734018a7516272ac67d40bbbf8672adbe279b03fbfb882d2ef5c79.
The guest ran the 342 package before changes 343 through 345.

| Metric | 338 | 342 |
| --- | ---: | ---: |
| Guest reads MiB | 1512.45 | 1488.31 |
| Swap reads included in guest reads MiB | 349.11 | 337.86 |
| Guest writes MiB | 257.64 | 254.57 |
| Open and reopen reads MiB | 999.68 | 981.41 |
| Interaction reads MiB | 185.77 | 183.81 |
| Save reads MiB | 115.89 | 116.23 |
| Shutdown reads MiB | 210.30 | 205.79 |
| Peak sampled office RSS KiB | 9776 | 9496 |
| Peak sampled brk extent KiB | 5200 | 4944 |
| Office major faults | 184518 | 177100 |
| Sampled office CPU seconds | 180.870 | 138.363 |

| Editor | Guest reads MiB | Swap reads MiB | CPU s | Major faults | Peak RSS KiB | Peak brk KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Calc | 507.36 | 110.97 | 48.524 | 59302 | 9496 | 4608 |
| Writer | 473.19 | 103.73 | 46.795 | 58245 | 9460 | 4200 |
| Draw | 507.76 | 123.16 | 43.044 | 59553 | 9324 | 4944 |

All 17 content probes passed. Saved files retained the formula
doubling 21 to 42, both Writer paragraphs and all 24 Draw pages
including the edit. All eight Calc frames, seven of ten Writer frames
and six of seven Draw frames matched exactly. The differences were
three 2 by 16 Writer carets and a 2 by 17 Draw caret with all 34
pixels inverted. All seven preview strips matched with five thumbnails
visible. The observed first downward movement intervals were
1.515–2.035 s Calc, 0.001–0.529 s Writer and 0.506–1.034 s Draw.
Return intervals were 1.010–1.530, 0–0.520 and 0–0.520 s respectively.

Host swapping varied substantially. In the Calc interval host swap
in/out went from 4648/6489 MiB to 494/839 MiB. Treat CPU changes
as observations from individual runs. The 16 MiB guest still spends
substantial time paging. Physical validation remains outstanding.

### Repack the remaining desktop client lookups (347)

The fixed desktop addresses and calls leave fewer requests for the
loader. Place eager symbol records and their local probes together,
followed by records probed by the desktop. Cluster unresolved call
names before the prebound ones. Keep the remaining function imports
in PLT request order when packing the symbol records separately.
All exports remain available, including names reached only by dlsym.
No code, prebound call, loader directive or target address changes.

Stage as for 345 adding --bound-layout after --desktop-addresses.
Keep the original checks at the pre-address and address boundaries.
Then run the following from media251 with the matched program directories.

    python3 check-bound-layout251.py "$control345" "$candidate347"

Only the 12 desktop clients changed. The comparison decodes every
symbol, version, bucket chain, relocation, addend and destination
in both files, validates the instructions and checks all bytes outside
the six metadata sections. Seven corruption cases per client were
rejected. Source, launcher, font, configuration, 14373 fixed call,
7081 address, 228 image, 16 SDK dependency and 3225 file checks passed.
Manifest SHA256
85707a9bade65775473c0a1b2c2ac6e35d29f86a52522e5ff123733fd69cdce7.

The host model counts 4 KiB file pages containing dynamic symbols,
names, versions and hash entries. Include both search orders when
the client and executable compete for the same simulated cache.
The first layout grouped only local requests. It increased some
combined miss counts and was discarded. Compare startup, startup with
remaining calls and full binding at 8, 16, 32, 64, 128, 256 and 4096
pages. No modeled case increased in the selected layout.

| Module | Local eager pages 345 → 347 | Local with remaining calls 345 → 347 | Desktop-first eager misses at 32 pages 345 → 347 |
| --- | ---: | ---: | ---: |
| Writer | 49 → 30 | 139 → 61 | 2232 → 1820 |
| Calc | 54 → 26 | 139 → 59 | 2031 → 1617 |
| Draw | 38 → 20 | 95 → 41 | 1479 → 1256 |

The streams are relocation inventories. They do not identify calls
actually executed, Solaris resolution scope, fault counts, read-ahead
or RAM saved. QEMU and physical measurements remain pending.

### Cluster the UNO registry for local queries (348)

Use the original type registries from the 347 program directory and
the native tools in the pinned build environment. Run from media251.

    bash type-layout-build251.sh "$original" "$work/ordered"
    bash check-type-pages251.sh "$build344" "$original" "$work/ordered/out" "$work/pages"

The first argument to the page check is the interface-bases-build251.sh
output containing trial/reader.cxx and trial/manager.cxx. Copy the
ordered providers into a separate program tree alongside the unchanged
types/oovbaapi.rdb. Run check-interface-bases251.sh against this tree
as in 344. Compare both queries and results to those from 344.

The build modifies a private copy of unoidl-write.cxx. Keep common
mandatory parent names on the root page. Pack module names with the
tables and reuse NUL-terminated suffixes inside each namespace. Write
all interface entities consecutively before the other leaves. Only
standard UNOIDL offsets and indexed strings reach the guest. There is
no additional reader, runtime index, speculative read or provider.

The upstream writer recreated both original inputs byte for byte from
the new files. The private writer reproduced its own output exactly.
The native sanitizer run reproduced all 5531 reference results including
provider precedence, malformed inputs, retry and full reflection.

The page check instruments numeric reads, strings, binary searches
and constant tables in the generated reader. It counts 4096-byte file
pages reached after provider construction in independent successful
lookups. The sum counts a page once per query. The distinct count
counts it once per file for that query class. Neither includes filesystem
read-ahead, cache eviction or any prediction of guest RAM saved.

| Registry and query | Queries | Distinct pages | Sum | Maximum |
| --- | ---: | ---: | ---: | ---: |
| Core parents | 223 | 15 → 12 | 770 → 616 | 5 → 4 |
| Core full | 436 | 15 → 14 | 1731 → 1700 | 9 → 8 |
| Office parents | 1505 | 154 → 99 | 6499 → 5188 | 10 → 7 |
| Office full | 4011 | 167 → 166 | 23522 → 22174 | 23 → 23 |

The first layout increased the full core sum and maximum. Reject it.
The final providers occupy 57191 and 677248 bytes, 7078 fewer in total.
Stage as for 347 with --type-layout "$work/ordered/out". The historical
--registry-layout option is mutually exclusive. Run the provider
integrity check after staging.

    python3 check-type-layout251.py "$original" "$work/ordered/out" "$installed"

The two files were the only changed payloads in the 3225-file
package. Staging rejected six damaged inputs and accepted the restored
pair. The source, checksum, launcher, font, configuration, dependency
(228 images and 16 SDK libraries), 14373 fixed call, 7081 address and
12 client checks passed. SHA256SUMS digest
29cfa29416697c5cfbcce923ae4ef46bd599ae37d0d036e5c579b22440ce25d7.

The 347 guest uses the old registries. Compare the new files at first
use, repeat use, edit and save in the next combined guest run. Separate
registry reads from swap and whole-system traffic. Actual paging, CPU,
working set and physical SPARC results for the new layout remain open.

### Keep only standard filter and file type values during discovery (349)

Build from the private schema-groups tree used for 337. Use the same
registry and package inputs as 348. The build must relink the control
exactly, recompile all 31 objects and preserve the ELF interface.

    bash config-node-build251.sh "$schema" "$work/trial" discovery

Use the candidate libconfigmgrlo.so as the library input to staging.
The phase watch collects one discovery251 summary from the registry
at teardown when SST251_UI_TRACE is set. Counts distinguish initial
filter and type projections, reused sequences, expansions to full
records and direct full reads.

The first standard XMultiPropertySet read still parses the original
layered XML on a detached group. It keeps four ordered fields for
filters and six for types. Repeated requests share the UNO sequence.
The next full read or edit materializes the group from the original
layers and releases the projection. This can add parsing work at first
full use. An overlay invalidates any saved sequence. Descriptors need
live resolution and pending changes keep normal child lookup semantics.

Run the native tests in separate empty output directories in the build
container. Use the absolute installed share/registry path.

    bash check-filter-discovery251.sh "$schema" "$prior" "$registry" prior
    bash check-filter-discovery251.sh "$work/trial" "$current" "$registry" current

Both runs compiled the generated sources against the native build
libraries with address, leak and undefined behavior checks. The test
uses the configuration manager through RootAccess and XMultiPropertySet.
It keeps copies for comparison, exercises copy-on-write, checks pending
and committed writes, then requests every record in a different order
and compares the standard values again. The additional layer checks an
override, a missing service, repeated descriptor errors and unaffected
reads. No service is requested for an unused optional property.

| Native host measurement | Prior | Current |
| --- | ---: | ---: |
| Live property nodes before discovery | 1416 | 1416 |
| After 243 filters | 2904 | 1416 |
| After 185 additional types and repeat reads | 4099 | 1416 |
| After forcing all records open | 4099 | 4099 |
| Allocator bytes before discovery | 644188 | 647812 |
| Allocator bytes after discovery and again after repeat | 1040414 | 839254 |

The allocator figures include the test's retained results. The 201160
byte difference applies only to this native workload. The production
filter cache also converts flag names to an integer. The test keeps
them for comparison. All 428 repeat reads reused their values and all
428 subsequent full accesses expanded the corresponding groups.

The stripped SPARC library grew from 530840 to 531464 bytes before
staging. Only libconfigmgrlo.so and exercise251.sh changed in the 3225
file package. Dependency, launcher, image, registry, font, 14373 call,
7081 address and 12 client checks passed. SHA256SUMS digest
320488a7bd0d8d14a1700ec578819560ea5517c6e433caeca349e4b19f74c6a4.

The next combined SS2 run must count projections and expansions through
editing, saving and reopening. Check total CPU, first use, repeated
reads and paging against the same workload. The host test cannot
establish how many records remain compact in a live editor. No guest
or physical memory saving is attributed to this build yet.

### Read standard fields from the installed XML (350)

For the discovery-only request, use offsets into the existing record
instead of creating the complete temporary tree in 349. Staging
requires the pinned, simple XML grammar and checks the reversible
transformation. Unsupported packaged forms fail staging. The index
covers 1519 explicit values, 563 defaults and 238 label-only updates.
The original value parser handles conversion, including the three
semicolon-separated extension lists. The immutable schema supplies
defaults and layer precedence. No extra file is opened. A regular
configuration override, descriptor or full request still requires
the standard layered parser.

    bash config-node-build251.sh "$discovery" "$work/trial" fields

Use the 349 tree for discovery and stage the candidate library with
the 349 inputs. Run these checks with absolute paths. Use empty output
directories for both native builds. Use the same compiler and libraries.

    python3 check-filter-fields251.py "$oldRegistry" "$registry"
    bash check-filter-discovery251.sh "$discovery" "$baseline" "$oldRegistry" current
    bash check-filter-discovery251.sh "$work/trial" "$tested" "$registry" fields
    python3 bench-filter-fields251.py "$baseline/test-discovery" "$oldRegistry" \
        "$tested/test-discovery" "$registry"

All 428 indexed rows matched their full XML reads, including a localized
name read, subsequent edits and reordering the requested fields. All
428 repeat lookups reused their sequences. The additional layer test
covered overrides, an absent provider and repeated descriptor errors.
The field checker rejected 30 changed inputs. The native manager also
rejected an out-of-bounds Writer offset twice while Calc remained
readable. The installed and control registry directories matched byte
for byte for this candidate. Address, leak and undefined behavior
checks passed.

The native comparison alternated order for ten runs of each build.
The timed section starts after registry setup and includes discovery
and retaining comparison data for all 428 items. Timings use CPU time
in the instrumented host process. The harness counts allocation calls
on the discovery thread separately from retained allocation bytes.

| Native discovery measurement | 349 | 350 |
| --- | ---: | ---: |
| Allocation requests | 19215 | 6583 |
| Median CPU ms | 18.068 | 7.123 |
| CPU range in ms | 17.254 to 20.672 | 6.182 to 9.209 |
| Retained allocation growth in bytes | 191442 | 184348 |

The control relink matched exactly. The first candidate introduced two
new imports. The revised candidate passed the unchanged SPARC ABI check.
The stripped library grew by 7976 bytes and ten XCD files grew by
12136 bytes combined. These were the only payload differences across
3225 files. Source, checksums, dependencies, launcher, font, schema,
type, direct call, address and 12 client checks passed. SHA256SUMS
digest 1c8311564519143b75fc1e13cb18a0751ddcabeb1596fc259ba4b871cd4e058e.

The extra application code and file reads can cost pages on a 16 MiB
system. Check discovery251 indexed counts, actual full reads and
whole-launch CPU and paging in the combined SS2 test. The native
comparison gives no SPARC timing, RSS or swap result.

### Indexed discovery and repeated disk requests in the combined SS2 run (351)

The package under test is 350, including 348 and 349. Compare 347 as a
group. These measurements cannot isolate the three changes. This checkpoint
adds host reports only. The tested package contained 3225 verified files.
Solaris 2.5.1 reported 16 MiB of physical memory and X reported 8 planes
in the emulated SPARCstation 2. The one guest system disk was capped at
4194304 bytes/s. This is a bandwidth limit. It does not reproduce the
latency of a particular SCSI device.

Run these commands from lo-replay/ss2-16 using complete marked runs and
their corresponding UFS maps. Use the installed tree from 350.

    python3 check-usage-reports251.py
    bash report-suite251.sh "$old" "$oldmap" "$new" "$newmap" "$out"
    python3 compare-suite251.py "$old" "$new" --check-render
    python3 check-preview-pixels251.py "$old" "$new"
    python3 shared-reads251.py "$newmap" "$new" "$tree"
    python3 request-width251.py "$oldmap" "$old"
    python3 request-width251.py "$newmap" "$new"
    python3 discovery-use251.py "$tree" "$new" "$newmap"

**Workload.** Open, edit, scroll, return, save, exit and reopen, one
editor at a time. Calc retained 21 and 42 with the doubling formula.
Writer retained both paragraphs across the page break. Draw retained
the edited first label and 24 paragraphs. All 17 content probes matched
the reference. Twenty of 25 frames matched 347 exactly. The four Writer
differences were 2 by 16 pixels at the caret, the Draw difference 2 by 17.
All seven Draw preview columns matched, including five visible thumbnails.

| 350 open through final exit | Guest read MiB | Swap read MiB | Guest write MiB | Process CPU s | Major faults | Peak RSS KiB | Peak brk KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Calc | 515.690 | 113.223 | 85.033 | 44.841 | 63140 | 9516 | 4376 |
| Writer | 457.984 | 100.273 | 72.712 | 42.126 | 56093 | 9272 | 3968 |
| Draw | 485.253 | 115.906 | 88.649 | 43.837 | 57785 | 9376 | 4712 |
| 350 combined | 1458.928 | 329.402 | 246.395 | 130.804 | 177018 | 9516 | 4712 |
| 347 combined | 1470.553 | 333.016 | 248.000 | 165.010 | 181600 | 9712 | 4816 |

Swap reads are included in guest reads. RSS and brk are separate maxima
across process samples, not additive. Phase boundaries include driver
waits. The guest CPU totals retain all sample gaps. In 347 a single
interval during Writer save accounted for 9505 ms of user CPU and one
during Draw save for 9999 ms. In 350 some samples were 16 guest seconds
apart. The five-second vmstat nominal user estimates include other
processes, can miss time and exclude the since-boot row. The host also
experienced variable swapping. Do not credit a repeatable CPU saving or
infer physical SPARC speed from these runs.

| Six open and reopen phases | 347 | 350 |
| --- | ---: | ---: |
| Whole guest reads MiB | 969.874 | 968.903 |
| Swap reads MiB | 193.180 | 193.578 |
| Office installation reads MiB | 593.751 | 591.097 |
| Repeated installation reads MiB | 444.376 | 442.872 |
| Repeated bytes in entirely repeated requests MiB | 429.073 | 427.981 |
| Repeats from sectors repeated on all six launches MiB | 360.627 | 360.687 |

The request report resets each file offset at each launch and excludes
the Writer End navigation. Each launch matched the independent 512-byte
sector tally. A fully repeated request contains only installation sectors
previously fetched in that launch. Partial requests cross the installation
boundary. Mixed requests contain both first and repeat sectors within
the installation. Distance bins count all guest bytes read between
successive reads of each sector. They do not measure time or residency.
The 96.64% fully repeated share in 350 includes read-ahead. The trace
cannot identify a triggering fault or prove that avoiding read-ahead
would save those bytes.

**Discovery.** All six processes reported 243 filter and 185 type queries
using the index. Each expanded two records, with zero direct full reads
and zero repeat projection hits. These are lifetime totals and cannot
attribute an individual query to a command. Six report tests passed.
The old run correctly failed the discovery check because it lacks the
counters. The registry inventory matched 428 records plus 238 updates.
The new index is exercised. Startup paging is still substantial.

The first recurring exact viewport after Page Down and return was
observed at 2.035 and 2.035 seconds for Calc, 1.026 and 0.523 for Writer
and 1.035 and 0.526 for Draw. Observations sample at approximately half
second intervals and include the caret. They cannot establish input
readiness. This run does not qualify usability or physical hardware.

### Compact XML menu rows and first activation of managed cascades (352)

The XML reader retains standard menu children as rows with a shared lock.
UNO callers still receive the standard property sequence, including full
descriptors for edits. A managed menubar reserves depth-first IDs and
keeps copy-on-write snapshots for eligible unopened panes. It freezes
the command exclusions at construction. The native cascade activation
creates the VCL menu items and dispatch handlers once. A parent refresh
skips unopened panes. A missing factory fails before materialization.
A partial build disposes the failed manager.

The existing SST251_DEFER_MENU policy applies. Accessibility, disabled
command traversal, add-on merge instructions and standalone menus require
their descendants at construction. Help, Window, Tools with add-ons,
controller-owned panes and arbitrary UNO data keep their required setup.
The native toolkit selection is unchanged. The planning pass still
traverses the XML rows at startup and checks experimental commands. The
change does not unload a pane after it has been used.

Use the matched 182 generated manager, 251 object log, 334 resident
link and 350 client inputs. Run in a fresh scratch directory inside the
cross-build environment. The modules argument points to the installed
share/config/soffice.cfg/modules directory.

    python3 menu-build251.py "$scratch" "$manager182" "$shared251"
    mkdir "$scratch/native"
    bash check-menu-rows251.sh "$scratch/native" "$modules" \
        "$scratch/objects/menubarmanager251.cxx"
    python3 check-menu-demand251.py "$original/menubarmanager251.cxx"
    python3 check-menu-demand251.py "$original/menubarmanager251.cxx" \
        "$scratch/objects/menubarmanager251.cxx"
    bash resident-core251.sh --menu-rows "$link334" "$scratch" \
        "$merged" "$registry" "$frames" "$scratch/linked"

The two reader tests build the upstream and compact XML handlers against
the native Linux UNO libraries. The installed menu XML supplies SAX events.
ASan and UBSan instrument both readers. The unchanged root container
uses ASan only because GCC 14 rejects its constexpr property definitions
with UBSan. Live bytes are sampled after SAX teardown. Pending bytes are
the additional live allocation for an unused plan with no synthetic
exclusions. The readings omit VCL item storage and native widgets.

| Module | XML rows | Upstream bytes | Compact bytes | Pending bytes | Pending panes | SAX requests before and after |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Writer | 664 | 210996 | 85132 | 8544 | 9 | 2628 to 2036 |
| Calc | 589 | 184142 | 71750 | 8112 | 9 | 2217 to 1698 |
| Draw | 505 | 155254 | 60254 | 6256 | 8 | 1853 to 1403 |

XML preorder IDs, nested styles, separators, snapshots, edits, index
exceptions, standalone popups and overflow passed. A recording menu
compared eager and deferred builder calls in reverse cascade order,
with policy and add-on test doubles. The separate lifecycle test
exercises generated activation code with a counted service factory,
including retry, disposal, re-entry, repeat opens and partial failure.

All three control objects reproduced byte for byte. The SPARC text
extent grew from 39087604 to 39098076 bytes. The link keeps 17846
dynamic entries and the same lookup streams. The initial factory cast
introduced a new eager lookup and was removed. Moving 2304 bytes of
clean menu tables brought externally written 4 KiB pages from 62 to 61
despite two additional private type descriptors (7090 to 7092 writes).
This count excludes other types of loader writes.

Repeat the 328 unplaced control with resident-stage251.py prepare and
verify, using the same nonresident inputs as 350 and the new linked
binary and adapter. Recreate the 342 lookup reference for this link.

    python3 menu-names251.py "$program342" "$control342" \
        "$work/check-control" "$order342" "$work/probe"

Use probe/names.order and probe for the desktop name order and probe
reference. Use the 350 staging inputs for three passes. First omit desktop
addresses, bound layout and type layout. Next enable desktop addresses
alone. Finally include all three. Use the first two outputs for the
address audit and the last two for the bound-layout audit. The 347
type inputs are unchanged. The independent link map matched 75397 text
contributions. The host checked 7136 module references and 14373 fixed
slots across twelve clients. GNU as in SPARC V7 mode reproduced all
56892 bytes of the 7111 destination pairs and final delay instruction.
The address comparison accounted for 7081 resolved writes across 13
images. The final package changed only soffice.bin and its twelve call
clients relative to 350. All 3225 file hashes, 228 office images, 16 SDK
dependencies, launcher, font, registry, type and layout checks passed.
Manifest SHA256 is
1b48e1fd1f57872d48a17cae9b313fd9fbe80bb6b26016c78dd859562766ef8d.

This is an incremental cross-build. A clean rebuild of all header
consumers remains outstanding. No new guest or hardware run is reported.
Check first use, repeated activation, keyboard navigation, menu updates
and never-opened panes with SST251_UI_TRACE and the actual Motif panel.
Compare edit, save and reopen with 350. CPU, memory, first-use latency,
display output and paging at 16 MiB remain unmeasured for this package.

### Nested registry groups and on-demand template defaults (353)

In the six 350 launch traces the common Filter schema was expanded six
times. The schema reader loaded the entire subtree when a caller needed
any member. Extend the 337 group index across nested groups and eligible
templates. Keep the complete original XML in place. Compute lengths
inside out, including nested marker bytes. The new reader retains the
mapped source for each pending branch, even when its immediate parent
was parsed from a temporary slice. It checks the owner, URL, bounds,
nesting and group end before skipping the body. Cloning a template
still uses its qualified name and the existing clone rules.

Use the 350 configuration trial as the input to config-node-build251.sh.
Stage as for the final 352 pass with this candidate in the program inputs.
The integrated stager selects the nested index only for the library with
the matching marker. Use the 336 registry before the group and filter
field passes, and the installed 352 and 353 registries for comparison.

    bash config-node-build251.sh "$trial350" "$trial" branches
    python3 check-schema-groups251.py "$registry336" "$registry352"
    python3 check-schema-branches251.py "$registry336" "$registry353" "$paths"
    mkdir "$native"
    bash check-filter-discovery251.sh "$trial" "$native" "$registry353" fields
    bash check-schema-branches251.sh "$trial" "$native" "$registry352" "$registry353" "$paths"

Use absolute paths. Run the two Python checks on the host. Run the build
and native checks in the replay container. The native checks share the
31 sanitized objects generated from the same configmgr sources. The
host comparison used the byte-identical 350 registry inputs for 352.
The tests compare both configurations in one process, using a counting
service manager that reports optional external providers unavailable.

The original schemas have 91 eligible component roots, 131 additional
eligible component descendants and 39 template paths. The new 261
records include 126 inside another indexed group. They cover 1916
distinct schema properties in 22 files, with 5309 bytes of annotations
against 1870 previously. The unmarked XML was restored byte for byte.
The mapped and borrowed reader checks passed under ASan and UBSan.
The independent discovery audit matched 1519 values, 563 defaults and
238 localized updates and rejected 30 invalid inputs.

| Native Linux configuration check | Previous | Nested |
| --- | ---: | ---: |
| Live ordinary properties before first request | 1416 | 1200 |
| Additional properties on immediate access to Common/Filter | 104 | 1 |
| Live ASan bytes before the filter discovery scan | 646612 | 610816 |
| Live ASan bytes after the scan | 830960 | 795164 |

These are counts from the provider test and separate discovery runs.
The second row is incremental. The counts are not additive. The discovery
scan made 6583 allocation requests in both versions. This does not measure
the complete desktop or Solaris RAM. Walking all 261 paths twice matched
types, values, child order and metadata. The second traversal added zero
property nodes. Cloning and editing template members left the originals
intact. The malformed nested length failed on two attempts with stable
live property counts. Sibling access, later overrides, missing providers,
all 428 filter and type projections, edits and full reads passed.

The SPARC control reproduced the 539440-byte library. The candidate
was 539464 bytes with the same ABI and dependency contract. Only that
library and the 22 registry files changed from 352. The launcher, font,
registry, type and package checks passed for 3225 files, 228 office images
and 16 SDK dependencies. Manifest SHA256 is
dee312fe42b57ea802211411ace3bca5133357e75573b68c9a013f7e9338230d.

Measure actual demand, first-use cost, repeat access, edit, save, reopen,
memory and disk traffic in the next combined guest run. No new QEMU
or physical hardware measurements are credited here.

### Shared runtime lookup and first-use instrumentation (354–355)

Use the same fixed desktop inputs as 353. Stage the control with
stage-integrated251.py as in 353. Only the exercise script differs.
It forwards the menu reservation and activation records emitted by
the 352 desktop. For 355 add --support-index after --bound-layout.
The new pass applies to a fixed list of bundled libraries. It never
edits a Solaris or SDK installation.

The loader can still resolve imported references in each object.
When searching that object for definitions it now skips undefined,
zero-value, zero-size, default-visible global functions and objects.
The existing definition-index rules keep weak symbols and nonzero PLT
values. Neither the dynamic symbols nor their references are removed.

From lo-replay run these checks with the two staged directories.

    python3 media251/check-support-index251.py "$control" "$trial"
    python3 media251/check-launch251.py "$trial/tree"
    python3 ss2-16/check-menu-use251.py

Host checks covered all 3225 file hashes and executable bits in each
tree. Only 17 private copies changed, including both SAL paths.
The independent reconstruction matched each byte and rejected five
corruptions per image. Across these copies 2320 import-only entries
were bypassed. The resident-core and dependency checks passed for
228 office images and 16 SDK dependencies. Launcher tests passed.

The model presents each request stream to every selected provider
independently, counting the active SAL only. Counts include failed
searches. The real loader can stop earlier, skip a library or require
a version check. These are comparisons in a model, not faults or
observed Solaris requests.

| Request stream | Control | Trial |
| --- | ---: | ---: |
| Shared eager | 18924 | 11587 |
| Writer and desktop eager | 45608 | 30596 |
| Calc and desktop eager | 38949 | 26128 |
| Draw and desktop eager | 34233 | 22966 |
| Shared calls | 135256 | 81715 |

Manifest SHA256 for 354 is
c9168be52f918e8e51542e82f8d377c499a92ca13f47a1409c9f6b6d50c33ef2.
For 355 it is
a883f54fc045fa082e14faf68bb7ba0bf797d62674cea33b3bc4a5256719ef14.

Use the complete marked six-launch UFS workload for ordinary use.
The schema check now counts nested groups, including templates.
Nested byte spans overlap and cannot be summed as disk reads.

    python3 ss2-16/check-service-startup251.py "$control/tree" "$setup" "$vm" "$map"
    python3 ss2-16/menu-use251.py "$control/tree" "$vm"

For Edit use a fresh private SS2 overlay with the same install mounted
read-only at /mnt, CDE terminal focused in /var/tmp and the fixed
1152 by 900 display. Check focus before each application. Run once
per editor, then check all three traces together.

    SST251_MENU_MEASURE=1 bash ss2-16/menu-cycle251.sh "$editvm" "$app"
    python3 ss2-16/menu-use251.py "$control/tree" "$editvm" --edit

This profile requires 16 MiB, 8 planes and the 4194304 byte/s cap.
The separate development mode still requires the UI development guest.
The measurement samples the Edit region at approximately 250 ms intervals
and records guest block counters. The first observation must persist
for a second. The close check allows a 64 pixel caret difference.
Timing includes screen capture and scheduling. The existing native
callback, exact first and repeat menu, save and Writer entry checks
remain required. The trace must show one Edit materialization across
the two openings and no other activations. Four host trace tests passed.
Replaying previously recorded frames exercised the timing driver for
all three editors. That replay does not measure menu latency.
Complete QEMU results for 354, runtime checks for 355 and physical
hardware qualification are pending.

### Allocate UNO provider cache entries on first use (357)

The 354 Calc trace registered 871 implementations in each of two
processes. Only 101 opened before the first exit and 93 before the
second. Writer opened 105 and 102. These are counts of catalog
materializations across each entire launch. They do not measure
dynamic library loads or the number of live service instances.

Keep the XML and its validation, loader, URI resolution and registration
order. Use a pair of 16-bit links in an ordinary catalog cell. An
out-of-range link indexes a full-size record, without an extension size
limit at the short boundary. Reuse the detail field first for the
constructor location and then for the active entry index. Only a
successful first lookup publishes an entry. Retirement releases that
reference. An explicit preload still expands the entire catalog.

The XML reader can reuse its scratch space on the next attribute.
Copy short ASCII constructor names to the parser frame before moving
on to any other attribute. Preserve UTF-8 conversion, empty and
duplicate attribute checks and ownership for dynamic insertions.
Explicit constructor records store a literal prefix and a shared
tail from the implementation name, plus the optional standard suffix.
Long literal prefixes retain their exact bytes.

Apply service-storage.py, service-names.py and service-catalog.py in
replay order. Recompile servicemanager.cxx in the 338 control and
trial recipe. Both links must use the 344 trial order.ld, split,
api.o and libunoidllo.so with the corresponding service manager
object substituted. A first comparison using the old 338 type manager
did not match the current package and was discarded. The corrected
control matched the 355 input exactly. The SPARC helper grew from
1078176 to 1078368 bytes with the same dynamic contract. Replaying
the three recipes on fresh source from the pinned upstream revision
reproduced the cross-compiled service manager source byte for byte.

Stage as in 355, replacing the input libuno_cppuhelpergcc3.so.3.
Run the following from lo-replay, with the new installed program path.

    python3 media251/check-service-catalog251.py "$program"
    python3 media251/check-constructor-names251.py "$program"
    python3 media251/check-launch251.py "$trial/tree"

The host sanitizer test checked all 1963 registrations, aliases,
collision chains, full expansion, delayed publication after a
duplicate, missing providers, repeated lookup, retirement, large
offsets and embedded NUL bytes. All 871 constructor names matched
on repeated reconstruction. The 340 explicit nonempty constructor
names total 16394 payload bytes. Their packed records occupy 5868
bytes in a 6144 byte reservation. The staged manifest contains 3225
files. Only the helper and the exercise trace selector differ from
355. Package verification covered the launcher, 228 images and 16 SDK
dependencies. Manifest SHA256
f80d235a8a6ca4d8f3c7a83f05f2b4b37bd8417cd65e689860599cf38fab60da.

For the six-launch SS2 check, run check-service-startup251.py as for
354. Require the name, slot and row reservations to be 36864, 16384
and 14336 bytes on the target. Check the separate factory251 counters
at initialization and disposal against the opening counts. These are
storage expectations. Runtime behavior, allocator consumption, CPU,
paging and physical hardware results remain pending.

### Shared configuration defaults and installed font startup (359)

The previous 354 QEMU measurements cover the 352 menu and 353 schema
changes together. Solaris 2.5.1 reported 16 MiB on the emulated SS2 and
the X root had eight planes. The UFS disk limit was 4194304 bytes/s.
These runs do not model BlueSCSI latency or measure physical hardware.

| 354 open through final exit | Guest read MiB | Swap read MiB | Guest write MiB | Process CPU s | Major faults | Peak RSS KiB | Peak brk KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Calc | 509.858 | 110.766 | 81.364 | 42.062 | 62495 | 9684 | 4240 |
| Writer | 465.995 | 102.410 | 70.407 | 42.006 | 56448 | 9384 | 3824 |
| Draw | 487.547 | 115.191 | 87.382 | 44.533 | 55416 | 9716 | 4608 |
| Combined | 1463.400 | 328.367 | 239.153 | 128.601 | 174359 | 9716 | 4608 |

All 17 render probes passed. Of the 25 frames, 21 matched 350 exactly.
The other four changed at the caret. All saved files and the Draw
previews passed. Swap reads are a subset of guest reads. Samples include
automation and host paging. Peak brk decreased in each editor while peak
RSS rose. The six launch phases accounted for 981.250 MiB of guest reads,
including 196.445 MiB of swap. Installation reads were 601.177 MiB, with
452.150 MiB repeated within the same launch. Of those repeats 367.282 MiB
came from sectors that repeated in all six. Counts include read-ahead.

Use the 351 reports plus menu-use251.py on the document run. The trace
showed no deferred popup opened. Run menu-cycle251.sh with
SST251_MENU_MEASURE=1 for each editor on a separate 16 MiB overlay from
the same stopped disk, then use menu-use251.py with --edit. The second
overlay is excluded from the totals above. Each editor expanded Edit
once, managed and released its rows twice and saved the edit. The Writer
page field passed selection, deletion and retyping. Times below run from
the accelerator to the first observed frame that recurred for a second.

| Editor | Rows | First s | First read B | Repeat s | Repeat read B |
| --- | ---: | ---: | ---: | ---: | ---: |
| Calc | 24 | 3.8495 | 11278336 | 1.8346 | 4370432 |
| Writer | 29 | 3.8628 | 11280384 | 1.8156 | 5017600 |
| Draw | 23 | 3.6322 | 9478144 | 1.0298 | 2465792 |

**359 build.** Use the 353 trial as config input. Defaults of the same
layer, type, nullability and value share an immutable node for the life
of each parser. Existing NodeMap ownership rules detach on access.
Exclude external values, extensions, descriptions, modified, finalized
and staticized nodes. Use the 353 registry, path list and comparison
registry in the sanitized checks.

    bash config-node-build251.sh "$trial353" "$trial" defaults
    mkdir "$native"
    bash check-filter-discovery251.sh "$trial" "$native" "$registry353" fields
    SST251_CHECK_DEFAULTS=1 bash check-schema-branches251.sh "$trial" "$native" "$registry352" "$registry353" "$paths"

With the same 353 registry the two native Linux runs reported 1200
versus 922 live property nodes before first use and 610816 versus 598744
ASan bytes before discovery. The two registry inputs in the new test
alone measured 950 and 922 nodes. The test walked 261 paths twice,
edited a shared default in isolation and checked peers, clones, missing
providers, overrides and malformed spans. The 428 discovery records
passed. The SPARC libraries were 539464 and 539512 bytes with identical
dynamic contracts.

**Font path.** From an empty directory in the cross-build container run
the first command below. Use the exact staged 357 fonts.conf including
the system cache directory. For the next two commands use a separate
empty native work directory and a private pristine host build of the
same Fontconfig sources. The native script replaces two files and
rebuilds that private copy. Use absolute paths throughout.

    bash "$media/cairo251/installed-fonts251.sh" "$tree357/fonts.conf"
    bash "$media/cairo251/check-installed-fonts251.sh" "$hostfont" "$fontbuild"
    python3 "$media/check-font-cache251.py" "$tree357" "$PWD"

The exact installed XML invokes generated Fontconfig SAX events. Edited
files use the separately linked Expat provider. A single versioned entry
exports its API. Each parse owns its handle through cleanup. The native
tests checked directory and cache precedence, edited input, repeated
loads, malformed XML diagnostics, absent provider and unload. The cache
fixture exercised cold setup, stale files, installation of a new font
and warm reuse. It read a 168-byte cache and mapped both larger caches.
The SPARC build enables read-only shared mappings of eligible local
caches without whole-cache advice. libsolcompat supplies mmap64.
The private font library went from 1220004 to 1085116 bytes and the new
provider is 146204 bytes. This adds 11316 bytes to the two-file total.

Stage using 357 inputs with the new configuration library and
--installed-fonts "$fontbuild". The provider, font library, configmgr and
exercise trace were the only package differences. The program audit
covered 229 images and 16 SDK dependencies. The launcher checks and
3226 package hashes passed. SHA256 of the package manifest is
e59a722c276787ef7884aa5fba9e7a7ffba5e0d20f0cb4484da7dbcde5349c9b.

The 359 changes have no guest or hardware results yet. Use
check-service-startup251.py on the next integrated run to check the
mappings, installed directory path and absence of provider reads during
ordinary document use. Compare first and repeated custom font use and
the missing-provider error separately. The build size and host
allocation data cannot establish Solaris RSS or paging savings.

### Resolve the desktop class descriptors at link time (360)

The original comparison used the resident link from 359, the private
export map and the read-only frames script. Use the current desktop
link procedure in section 365 below. It checks the control and runs
class-map251.py automatically.

The control must reproduce the prior stripped executable byte for byte.
The trial adds only class_type_info.o, si_class_type_info.o,
vmi_class_type_info.o and tinfo.o from the target compiler's libsupc++.a.
The linker localizes 27 methods. Twelve weak data exports match the
shipped libstdc++.so.6 names, sizes, visibility and versions. Keep the
shared C++ runtime, allocator, unwinder and exception implementation.
The code map retains all 75397 old input sections in order and adds
22 sections from the four inputs. Use trial/class.link with this
package for subsequent trace analysis.

Stage with the 359 inputs and replace --resident-core with the raw
trial directory. Add --class-runtime pointing at the prior raw link
directory. First omit --desktop-name-order, --desktop-probe-reference,
--desktop-addresses, --bound-layout and --support-index. Generate the
new order from the 352 post-profile program and the 359 order file.

    python3 "$media/class-names251.py" "$probe352" "$order359" "$plainprogram" names.order

For the final stage use --desktop-name-order with this file and
restore --desktop-addresses, --bound-layout and --support-index.
The current client set supplies the probe requests. The new layout
protects 14411 symbol entries and moves 3437 string offsets. All
modeled lookup checks passed. Compare both installed program directories
and run the native GCC boundary test in its own scratch directory.

    python3 "$media/check-class-runtime251.py" "$program359" "$program360"
    bash "$media/check-class-boundary251.sh"

The control and trial passed lazy and eager binding on Linux GCC 14.
The fixture checks type identity, single, multiple and virtual
inheritance, failed casts and exceptions crossing the library boundary
in both directions. This does not exercise the Solaris loader.

| Final soffice.bin | 359 | 360 |
| --- | ---: | ---: |
| Bytes | 52661512 | 52588008 |
| R_SPARC_32 | 7096 | 495 |
| R_SPARC_GLOB_DAT | 715 | 718 |
| Total non-PLT relocations | 7811 | 1213 |
| Distinct 4 KiB target ranges | 88 | 57 |
| Distinct 8 KiB target ranges | 49 | 32 |

The raw link had 8454 and 1856 non-PLT relocations respectively.
The installed comparison verified all 6601 class pointers at the
original section offsets, the additional three GOT writes, unchanged
PLT requests, adapter and dependencies. Only the executable and its
12 address-bound clients changed. Host checks covered the launcher,
229 office images, 16 SDK dependencies and all 3226 package hashes.
Manifest SHA256 is
0def5f6c899662f4bdd52136bc5d1b54da925628def401def4bdfc1fc654facc.

These counts describe relocation targets. Other writes can dirty the
same pages. RAM, paging and elapsed time require a matched integrated
guest run. The Solaris runtime and physical hardware remain unverified.

### Integrated SS2 package inputs and desktop link (361)

Use one build root for all compiled products and their matched controls.
From lo-replay, pass the Solaris SDK search directories in loader order.
The output directory must be new and outside the input root.

    python3 media251/stage-integrated251.py ss2 "$inputs" "$package" \
        "$motif" "$openwin" "$system"
    python3 media251/check-stage-integrated251.py "$reference" "$package"
    python3 media251/check-launch251.py "$package/tree"

The ss2 command selects the full profile through the same parser used for
controlled comparisons. The following paths are relative to the input root.
Materialize regular files and preserve executable bits. Do not place links
back to a scratch checkout. SDK libraries remain external to the package.

| Path | Contents |
| --- | --- |
| base | Unpacked application tree with the unmodified runtime controls |
| support | The pipewake libuno_sal.so.3 control. Section 366 derives main.xcd from base. |
| config_extensions.h | Generated target configuration header |
| libraries | Shared components in the staging library inventory |
| engine/original | Four pre-unwind engine controls with shared fonts |
| engine/scope | Historical comparison tree. Section 367 checks the assembled SS2 clients directly. |
| engine/visible | Four raw engine links before private table localization |
| engine/raw and engine/placed | Private links before and after relocation placement, including the definition-index marker in placed |
| desktop/control and desktop/trial | Paired class-runtime251.sh links, each with its own copy of the service adapter |
| desktop/names.order | String order bound to the current probe layout and output by both hashes |
| registry | Paired type-layout files and input and output checksums |
| runtime/standard and runtime/fonts | Matched control and shared exception runtime trees |
| runtime/exports | libstdc++.so.6 with its private runtime.map |
| graphics/shared-fonts and graphics/calls | Shared FreeType and local graphics link pairs |
| graphics/fonts and graphics/glyphs | Installed Fontconfig and Pixman inputs, controls and providers |
| verification/context and verification/operations | Context and XML operations control and provider pairs |
| native | Active Solaris helpers and relinked libraries listed in arguments() |

The final desktop pass owns the executable, application call sites,
symbol placement, address verification and support indexes. It checks
each changed file against the previous digest before writing and reads
the result back. The whole-package audit checks the file inventory and
contents before publication. The paired test also compares permissions
and manifest order and rejects incomplete inputs, nested output, stale
links, untracked writes, shared targets and modified files.

The first assembly reproduced 360. After temporary input loss the base
was restored using a verified 3153-file installation and retained input
files. The target configuration and libraries came from the cross-build
environment. The resulting 3226 files, modes and manifest again matched
360 exactly. The 229-image program check, 16 SDK dependencies, private
lookup comparison and host launcher checks passed. This is package
reproduction from compiled inputs. A fresh toolchain build and target
execution are separate checks. No new runtime savings are claimed.

### Service catalog order and provider enumeration (362)

Apply service-storage.py, service-names.py and service-catalog.py in
replay order to clean cppuhelper sources. Keep the ordinary XML reader.
Combine the implementation uniqueness check with the registration spelling
search. During bootstrap the most recent provider is first, allowing
consecutive providers to reuse the same spelling immediately. Reverse the
links for the read phase so first resolution stops at the earliest matching
service and enumeration appends directly to the result. Mutable providers
keep their existing precedence. No extra per-name cache is required.

Run the following checks from lo-replay.

    python3 media251/check-service-catalog251.py "$program"
    python3 media251/check-constructor-names251.py "$program"
    python3 media251/check-providers251.py

The sanitizer fixture includes 871 implementations and 1963 registrations.
It forces collisions, verifies aliases and precedence against ordinary
maps, checks retirement, duplicate and exception paths, and exercises the
transition through 65535 links in both traversal directions.

A separate instrumented native replay used the installed XML order and
the length-seeded RTL hash with multiplier 37. It counted calls to the
slot accessor, including link reversal in registration. It looked up each
distinct service and implementation once per pass, then enumerated each
service. Duplicate rejection and artificial collisions were excluded
from the counts. These source-level counts do not measure machine calls,
Solaris timings or the frequency of use in any editor.

| Operation | Control | Ordered catalog |
| --- | ---: | ---: |
| Register, including ordering | 3302 | 3216 |
| First lookup pass | 13443 | 5876 |
| Repeat lookup pass | 10610 | 3043 |
| Enumerate providers | 3810 | 1905 |

Appending at the end of every bucket during registration had required
10231 slot visits and was discarded. The chosen implementation also
reduced registration hashes from 2834 to 1963.

The matched SPARC control reproduced the existing raw helper exactly.
The new stripped file grew from 1078368 to 1078392 bytes, with the same
638 definitions, 218 strong imports, eight weak imports and 16 dependencies.
Replace libraries/libuno_cppuhelpergcc3.so.3 in the SS2 input root.
Only this helper changed in the 3226-file package. Host launcher and
program checks passed. Manifest SHA256 is
22ba0959a7ccb5a7c0c83d2891629245098b0e11e7b8d5fd9e6b3a67e435d6e6.
Integrated Solaris execution and physical qualification remain pending.

### One native UI generation pass and shared compiler settings (363)

Use ui-flags251.sh for the SPARC V7 compiler arguments. The native UI
build and 29 consumers now source that file directly. The settings no
longer depend on the line numbers in the UI build script. The flags and
the values of w and t compared identically against the former header.

In the build container native-ui251.sh now generates the Motif menu,
menubar and toolbar sources directly. It retains the VCL menu model and
the native popup, docking and selection interfaces. It removes the
intermediate runtime choice and the second script that used to override
that choice. The independent sidebar palette policy is unchanged.

To check the overlay against a clean upstream checkout, use an empty
working directory. The work directory argument must match the absolute
object paths in its three LinkTarget/Library lists. Compare the generated
sources and the lists before the later CDE and icon passes.

    python3 "$media/native-ui251.py" "$source" "$workdir"

The nine input files from the checkout matched the configured sources.
The host and container generated identical C++ outputs and identical
libvcllo, libfwklo and libsfxlo object lists after substituting the two
absolute directory prefixes. Six generated C++ files were unchanged
from the two-pass implementation.

Using the ui-sections251.sh compile options, the menu and menubar
objects reproduced their original SPARC binaries. The intermediate
toolbar manager changed section order. Comparing objdump -dr by section
name matched all 279 disassembled sections. Both nm symbol inventories
matched. The final motif-layout251.py pass already removes this toolbar
object after checking for remaining manager references. The generated
menu and toolbar source files together lost 214 lines. This is a build
simplification. It has no measured RAM or guest performance result.

### Source replay and build inputs (364)

The entry point is lo-replay/replay.sh. Run from a disposable copy of
sunstorm/solaris. Use the two Git repositories described in README.md.
The input check runs before fetching archives or starting a container.

    python3 verify-source.py --build-inputs
    bash lo-replay/replay.sh --prepare-only "$libreoffice" "$pipeline"

For an upstream update, first check the source transformations against
a fresh export. Set revision to the candidate commit. Ensure sufficient
disk space for the export. This check requires Python 3.11 or newer,
Bash and Git. It does not use the cross-compiler or the build container.

    set -eo pipefail
    tree=$(mktemp -d)
    git -C "$libreoffice" archive "$revision" | tar -xf - -C "$tree"
    bash lo-replay/apply-source.sh "$tree"

Discard the export after a failed edit. The build always applies the
whole series. The groups identify what to review on a version change.

| Group | Review scope |
| --- | --- |
| Services, configuration and document data | Compare storage, ordering and stream behavior with upstream. Check configuration overrides and error handling. |
| Writer, Calc and Draw | Review each application's data formats and shared library callers. Keep optional providers available at first use. |
| Resource limits and cache lifetimes | Recheck the small-memory profile with the same workload before promoting any changed limits. |
| Platform and desktop | Keep Solaris linker policy in platform.sh. Keep local UNO policy, X11 surfaces and V7 alignment separate from the shared data changes. |
| SS2 experiments | Keep historical link layouts and profiling scripts outside the base recipe. The SS2 packaging step still takes compiled products. |

At the pinned revision, 38 transformations used 139 upstream inputs.
A host comparison matched all 146 files including seven new outputs.
The previous control used the original order with the platform link
edit isolated for the Linux comparison. Both trees in the build
container included the baseline patch with zero fuzz, single.py, the
platform edits and all 38 application steps. All 158 files and both
linker scripts for the stack protector runtime matched. Reapplying
platform.sh preserved the output. A conflicting link search path failed.

A Git working directory and a missing source anchor were rejected. The
anchor check was exercised with PYTHONOPTIMIZE set. The input check
rejected a modified gbuild archive, an indirect archive, an extra tarball
and a modified application recipe. Preparation verified 86 recipe inputs,
eight baseline inputs and all 64 cached downloads using explicitly supplied
repositories. The download inventory matched names.txt plus Liberation.
These are source and input checks. A complete cross-build from this
recipe and a subsequent Solaris runtime comparison remain pending.

### Relocatable SPARC desktop link (365)

Use the checked SS2 inputs from section 361. Generate the service registry
from the base application tree on the host. The same two transforms run in
the package builder. Copy services.rdb to the cross-build environment.

    python3 "$media/direct-registrations251.py" \
        "$inputs/base/libreoffice/program" "$work/services.rdb"

To migrate a profiled link once, use the original build environment. Set
build to the gbuild root containing workdir, resident to the original
profiled link directory, sdk to the Solaris 2.5.1 usr tree, libraries to
the indirect library search directory and visibility to the private
libsofficeapp.so map. Use a fresh profile directory. This migration still
needs the old objects, order.ld, pool.bin and the unmodified control pair.

    python3 "$media/desktop-inputs251.py" capture "$build" "$resident" \
        "$sdk" "$libraries" "$visibility" "$profile"

Subsequent links need only the profile, matching cross compiler and SDK,
generated services.rdb and this source checkout. Preserve the matching
desktop/names.order with the profile. The order is checked against the
input and output executable digests during packaging. Use absolute paths
without spaces for the GNU linker and a fresh output directory.

    mkdir "$link"
    (cd "$link" && bash "$media/class-runtime251.sh" \
        "$profile" "$sdk" "$work/services.rdb")

Copy soffice.bin and libsofficeapp.so from each of control and trial
into its matching desktop subdirectory in the SS2 inputs. Run the SS2
package command, package comparison and launcher checks from section 361.
Compare the installed program/services/services.rdb with the registry
used to generate the adapter. Keep trial/class.link with this build for
attribution. Only the paired binaries go into the assembly inputs.

The original 2853 desktop objects, archives, 13 direct and seven indirect
application libraries were collected without copying the Solaris SDK.
The first link without the indirect libraries reported six unresolved
providers. Following DT_NEEDED also collected libstorelo.so. The profile
holds 2932 files. The new link regenerates the startup object, binding
table, adapter and string pool object. It checks both control hashes
before accepting the trial and compares 75397 original text sections
with the 75419 trial sections.

Both executables and adapters reproduced the reference bytes after
moving the profile and the SDK. All trial LOAD records were inside the
relocated workspace or compiler tree. The original menu placement check
also reproduced the control. Both mutex callers built identical SPARC
test executables. The input tests rejected an incomplete archive group,
a parent path, a missing object, a stale placement, a missing control
digest and a symlink. The generated service registry matched all 302
adapter constructors and the packaged registry bytes.

The package comparison matched all 3226 files, modes and manifest entries,
including the same manifest digest as section 362. Program checks covered
229 office images and 16 SDK dependencies. The launcher check used host
stand-ins. This run provides no new guest or hardware measurements.

### One source for the seven cache and repaint defaults (366)

Run the normal application replay from section 364. cache-budget.py
updates Common.xcs once. drawing-buffers.py and embedded-cache.py now
own only the C++ changes. The SS2 staging command in section 361 reads
main.xcd from base/libreoffice/share/registry. Omit support/main.xcd.

For the intermediate XML check, use package trees before the later
registry splits. Pass the previous package followed by the new ones.
The check constructs the expected seven edits independently. Run the
other checks inside a Git checkout of the pinned application source.

    python3 media251/check-drawing-buffers251.py "$before" "$after"
    python3 media251/check-cache-budget251.py
    python3 media251/check-font-demand251.py
    python3 media251/check-document-release251.py

The former staging path required a saved registry with three changed
limits and five trailing spaces. The current builder changes only the
expected defaults inside the Common schema, preserving configuration
data, other schemas and the original padding convention. The two
OLE_Objects properties are resolved by their respective groups.
Unexpected upstream values require review. The staging transform accepts
previously configured values and can run twice without additional changes.

The source replay matched all 146 files. The unmodified registry, the
three-limit intermediate, the direct repaint intermediate and the
completed registry produced identical results. Missing, duplicate and
invalid fields were rejected. A PaintBuffer configuration override
survived byte for byte. The host C++ tests covered cache accounting,
eviction, oversized entries, 4096 font sets, cache reset, document close,
idle coalescing and shutdown.

The SS2 assembly ran without a registry in support. Its 3226 files,
modes and complete manifest matched section 365. Program inventory
and host launcher checks passed. This removes a build input and does
not change the shipped cache sizes or establish a runtime saving.

### Rebuilding the SPARC desktop and checking visibility in place (367)

The SS2 desktop can now be reconstructed from the configured Solaris
cross-build, a smaller profile and the source recipes. Use absolute paths
without whitespace, a writable scratch volume and a new directory for
each output. Keep the cross compiler in PATH. The source tree must match
the configured gbuild output. Preserve the current profile across an
upstream change so that the original and updated builds can be compared.

For the one-time migration from section 365 use the directory of generated
source inputs. The directory contains the 64 C++ files in
desktop-overlay251.list outside config and language, their local includes
and the corresponding include, unx and uielement subdirectories.
Omit build logs, objects and alternate headers. The recipe supplies the
other ten overlay sources from the configured tree. The generated input
directory and resulting archive are local build inputs.

    python3 "$media/desktop-objects251.py" capture \
        "$profile" "$build" "$generated" "$pack"

For subsequent builds begin with the unpacked profile containing fixed,
sources and profile.sha256. Keep names.order alongside the archive.
The service registry and Solaris SDK are still external to this step.

    python3 "$media/desktop-objects251.py" build \
        "$pack" "$src" "$build" "$work/desktop" 5
    (cd "$work/desktop/profile" && sha256sum --strict --quiet -c "$pack/profile.sha256")
    mkdir "$work/linked"
    (cd "$work/linked" && bash "$media/class-runtime251.sh" \
        "$work/desktop/profile" "$sdk" "$work/services.rdb")

Review the result file and logs under desktop if compilation fails.
gbuild is queried in dry-run mode. On a source export without Git metadata
its revision probe can report a missing repository. Require successful
make completion and the full set of target recipes. Missing commands,
changed compiler options that alter output, duplicate recipes and changed
profile inputs must be resolved before accepting a replacement profile.
A deliberate upstream change needs a new reviewed control.

The desktop input list preserves the link order and disambiguates objects
that share a basename. desktop-o2251.list records the 92 ordinary units
that keep gbuild optimization. desktop-overlay251.list associates each
custom object with a source stem, generated file and compiler settings.
A dash identifies a standalone input. The sign dispatcher and SFX2 command
dispatcher have different owners. Native UI compilation shares the same
per-unit definitions across the original UI, the sectioned controls and
the desktop build.

The configured tree supplied 1660 objects, 48 archives and main.o.
The compiler regenerated 1119 ordinary units and 74 overlay units.
The pack retains five custom archives, twenty application libraries,
placement and visibility data, control hashes and generated sources.
It contains zero loose object files. Its compressed size was 28736675
bytes compared with 94864830 bytes for the archived link profile.

Run the normal SS2 package checks from section 361 with engine/visible,
engine/raw and engine/placed. Omit engine/scope. For explicit historical
comparisons --private-tables still takes the control tree and raw links.
The full assembly scans current clients after the checked formula UI
merge. For that scan only, the four visible links supply the original
symbols. Their private counterparts must expose the same interfaces as
the four staged libraries, with the expected localization verified
against the original links.

Before the merge libforuilo.so still had four symbols for FormEditData
and RefEdit. The early inventory found only 20 private Calc names and
the check rejected that assembly. The completed scan found all 24 Calc,
30 Draw, 1042 desktop and 171 Writer names. Reconstructing the control
with the current client set also reproduced the original name lists.
The input inventory shrank from 6683 to 3480 files.

During reconstruction, regenerating the language manager without the
extension policy changed its object and would have registered an
extension listener in a build with extensions disabled. The builder now
applies extension-policy.py to the generated manager and SmartTagMgr
together. Both source files matched the previous build. The three
language units use one generated header. Run the discovery check on the
regenerated source.

    python3 "$media/check-lingu-demand251.py" \
        "$work/desktop/sources/language/lngsvcmgr.cxx"

The check passed 128 combinations and the missing factory, unknown
factory and retry cases. The compiler arguments matched 33 controls.
Negative tests rejected seven invalid recipe sets, four malformed
profiles, an unknown UI target, a stale copy of SmartTagMgr, missing
visibility controls and visible libraries substituted for the placed
ones. The original standalone visibility audit also passed.

The host assembly without engine/scope reproduced all 3226 files, modes
and the ordered manifest. The 229-image audit, 16 SDK dependencies, six
host launcher cases, standalone diagnostics and failure propagation
passed. The manifest SHA256 is
22ba0959a7ccb5a7c0c83d2891629245098b0e11e7b8d5fd9e6b3a67e435d6e6.
These tests measure build reproducibility. Evaluating memory usage,
paging and responsiveness still requires a target run.

### Sharing discovery rows with the filter cache (368–369)

The first experiment transferred values out of the configuration manager.
A native prototype that used a proxy for flag conversion retained 87,730
bytes against 123,058 on the first scan. On the second scan it rebuilt
values, retained 141,048 bytes against 127,154 and took 3.331 ms against
1.748 ms. Discarded that approach. Its numbers apply only to the proxy.

The integrated change leaves the provider alone. Standard filter entries
share the four original UNO values and put the converted flag mask in the
slot used for Name on type entries. Editing still materializes a private
descriptor. A missing mask and a zero mask remain distinct.

Use the named lookup control library from the entry build in 342 and a
fresh directory in the cross-build container. Here original is the
candidate source tree from 342, cfg is the configuration manager trial
from 359 and registry is the indexed registry from 353. Use absolute
paths. The sharing test links each version of the generated row reader,
flag table and cache item to the same native provider. It keeps rows in
a test map, checks their fields against the provider, and alternates the
order of ten pairs of processes under ASan and UBSan.

```sh
unset SST251_SHARED_UNWIND
cp "$named/libfilterconfiglo.so" .
python3 "$media/filter-named-build251.py" --entries "$series123" "$PWD/build" "$media"
python3 "$media/check-filter-named251.py" "$PWD/build/candidate"
bash "$media/check-filter-entry251.sh" "$PWD/build/candidate"
mkdir fields sharing
bash "$media/check-filter-discovery251.sh" "$cfg" "$PWD/fields" "$registry" fields
bash "$media/check-filter-discovery251.sh" "$cfg" "$PWD/sharing" "$registry" sharing \
    "$original" "$PWD/build/candidate"
```

Medians for the 243 filters on the 64-bit Linux host follow. Live bytes
measure allocations retained since the beginning of the filter case.
CPU time covers each scan in the instrumented harness.

| Scan | Allocations before / after | Live bytes before / after | CPU ms before / after |
| --- | ---: | ---: | ---: |
| First | 3388 / 3145 | 132392 / 107120 | 3.391 / 3.499 |
| Second | 729 / 486 | 136488 / 111216 | 1.407 / 1.355 |
| Third | 729 / 486 | 136488 / 111216 | 1.353 / 1.271 |

The 185 type entries retained 68,310 bytes in both cases, with 1,881
allocations on first use and 370 on each repeat. The filter difference
of 25,272 bytes persists across scans. It does not accumulate per scan.
No overall CPU improvement is established.

The ELF32 SPARC compiler confirmed an 8-byte sequence header and 12-byte
UNO Any. At full discovery the estimate is 243 × (8 + 4 × 12) = 13,608
bytes of avoided payload, excluding allocator overhead. Guest RSS, page
traffic, latency and physical hardware behavior remain unmeasured here.

Both raw SPARC filter libraries were 403,240 bytes. All 276 dynamic
symbol names and kinds, the SONAME and the ordered dependencies matched.
Only libreoffice/program/libfilterconfiglo.so changed in the 3,226-file
SS2 package from 367. The 229-image audit, 16 SDK dependencies and host
launcher checks passed. The new package manifest SHA256 is
7dc36ee39afa8ca9b5d85bdb7b31c5c716638cd6cc338416f202e8272299a88c.

### Rebuild the filter service with the configured desktop (370)

Use the SS2 cross-build container with its configured gbuild output,
staged dependencies, Solaris SDK and compiler. Supply the raw library
from the input inventory in 369. The packaged file has already passed
through symbol localization and is unsuitable as a link reference.
Choose a new output directory. Use absolute paths.

```sh
unset SST251_SHARED_UNWIND
python3 -B "$media/filter-named-build251.py" \
    "$inputs/libraries/libfilterconfiglo.so" "$work/filter"
python3 -B "$media/check-filter-named251.py" "$work/filter"
bash "$media/check-filter-entry251.sh" "$work/filter"
```

The current builder obtains the ten compile commands from Library_filterconfig
using the same checked make dry run as the desktop. It checks the configured
object list against the link command, rebuilds each unit and the module
initializer, checks the dynamic contract and requires the stripped library
to match the supplied reference byte for byte. A changed build requires
review before updating that reference. The dry run reports a Git diagnostic
in the configured source export without Git metadata. Make exited zero
and supplied all ten commands.

This replaces the series123 log and list, the intermediate named-only
build and the cached hint.o. For the historical two-variant commands
in 342 and 369 use the builder at f438ac1e735d3c0024280feb411af9a81e46cf0b.
For the sharing test in 369 use the generated filter directory above as
the current source tree.

Against 369, all ten objects, the initializer and the 403,240-byte
library matched. The provider tests and the sanitized cache tests passed.
Reversed, truncated, duplicated, out-of-directory and empty object lists
failed before source compilation. Missing or duplicate compiler recipes
and a recipe targeting SPARC V8 also failed. This change affects build
inputs only. It provides no additional runtime savings.

### One format selection pass per descriptor (371)

The generic detection path still needs the complete list of possible
formats for content detection. It now checks a document service once
within that query. The next query checks again. Name lookup, the help
filter exemption, installed module policy and the deep detection order
remain in force. Failed provider calls are never cached. The same pass
marks the selected service, including when multiple filters refer to one
type. URL flags are merged after coalescing by type. Preselection copies
the two pattern fields together under the cache lock. A byte in each
candidate holds its upstream rank for the final sort. Neither comparison
sort requests a temporary stable sort buffer.

Follow 370 for the cross-build. Use 370 as the original source tree for
the native comparison. The new reference is the stripped, unlocalized
SPARC library, SHA256
b607b90e5f973da2f593927ad33c37d846f6cd58c479c27f3f522d9f744071b0.
The first build correctly stopped at the dynamic contract comparison
against 370. Review of nm -D -P showed exactly one removed undefined
symbol, _ZnwjRKSt9nothrow_t. All definitions, other imports, SONAME
and ordered dependencies matched. A second build reproduced the reviewed
399,072-byte trial exactly, down from 403,240 bytes. The normal contract
and binary comparison checks are unchanged.

In the configured build container use the registry and provider inputs
from 369 and absolute paths. Give the discovery script a new directory.

```sh
mkdir "$work/measured"
bash "$media/check-filter-discovery251.sh" "$cfg" "$work/measured" \
    "$registry" detection "$original" "$work/filter"
python3 -B "$media/check-filter-named251.py" "$work/filter"
bash "$media/check-filter-entry251.sh" "$work/filter"
```

The sanitizer harness uses the generated comparison, projection,
selection and sorting methods with the native configuration manager,
243 filters and 185 types. It supplies module availability and URL
matches at the query boundary. Compare all candidate names and pattern,
extension and service flags in order across six alternating process
pairs. All 1,226 records matched across seven cases. These include
duplicate registrations for a custom type, a deleted type, URL-only
matches, an unavailable module with the help exemption, a throwing
provider, retry with the module restored and a stream. The provider
and cache isolation checks passed. The timing includes candidate
selection in the harness. It excludes discovery setup, starting the
office, reading the document and running deep detection services.

| Case | Module checks before / after | Rank calls | Allocation requests | Median host CPU ms |
| --- | ---: | ---: | ---: | ---: |
| Writer | 299 / 9 | 2388 / 180 | 642 / 177 | 3.187 / 0.645 |
| Calc | 296 / 9 | 2386 / 180 | 566 / 113 | 3.173 / 0.581 |
| Draw | 307 / 9 | 2406 / 180 | 665 / 115 | 3.117 / 0.563 |

Only libreoffice/program/libfilterconfiglo.so changed in the SS2 package
compared with 369. The 229-image audit, 16 SDK dependencies, six host
launch checks, error propagation and verification of the 3,226 files
on the ISO passed. The manifest SHA256 is
c03d141b326debef48cb74c4d3c8bf8a58de92029afbb79d4adc612b5f9472e7.
These measurements establish no end-to-end SPARC performance gain.

### SS2 workload on 371 and installed font rules in 372

**SS2 measurement of 371.** The private 64 MiB install overlay passed the
UFS inventory check for 3,226 files and the setup cache verification. On a
second overlay Solaris 2.5.1 reported 16 MiB and the GX root window reported
8 planes. QEMU used a 4 MiB/s cap for the disk, one CDE session and one
editor at a time. The same marked open, edit, scroll, return, save, exit
and reopen workload as 354 ran to completion. Writer also used End.

Use the verify_run and measure functions of pressure-curve251.py with
16 MiB, the package manifest, extent map and verified backing image.
Compare the complete sessions with report-suite251.sh, compare-suite251.py
--check-render, check-preview-pixels251.py and shared-reads251.py. Run
discovery-use251.py, menu-use251.py and check-service-startup251.py
independently. The last check failed as detailed below.

| Workload | Guest read MiB | Swap read MiB | Guest write MiB | Office CPU s | Major faults | Peak RSS KiB | Peak brk KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 354 total | 1463.400 | 328.367 | 239.153 | 128.601 | 174359 | 9716 | 4608 |
| 371 total | 1490.773 | 332.594 | 245.231 | 132.825 | 180382 | 9872 | 4480 |
| Calc | 507.417 | 109.164 | 83.588 | 45.902 | 61174 | 9708 | 4112 |
| Writer | 477.530 | 103.574 | 71.173 | 42.637 | 57913 | 9468 | 3688 |
| Draw | 505.826 | 119.855 | 90.471 | 44.286 | 61295 | 9872 | 4480 |

All 17 content probes and all seven Draw preview strips matched. Twenty
of 25 frames matched exactly. The differences were four 2 by 16 Writer
caret regions and one 2 by 17 Draw caret region. The Calc sheet retained
21, its doubling formula and 42. Writer retained both paragraphs across
the page break. Draw retained the first label edit and the other 23 pages.
The first exact Page Down and return samples in seconds were 2.022 and
1.016 for Calc, 1.010 and 1.017 for Writer and 1.020 and 1.518 for Draw.
These are host observation bounds with polling at half-second intervals.

Across six open and reopen phases the guest read 995.249 MiB. Within
the installation, 607.757 MiB were read and 458.499 MiB were repeats,
up from 601.177 and 452.150 MiB on 354. Regions repeatedly fetched on
all six launches accounted for 372.366 MiB including 182.902 MiB from
soffice.bin. These counts include read-ahead. Interaction, including
editing and navigation, read 183.789 MiB, of which 44.371 MiB was swap.
All six launches still queried the 428 indexed records and expanded two.
The format change reduces work during selection while retaining discovery.

The measurements combine the changes since 354. Host swap-out counters
advanced by 598,916 host pages during 371 versus 50,792 during 354.
Host work overlapped with the guest, including compilation during Draw.
The observations do not establish a repeatable speedup or regression.
The 16 MiB performance target remains open. Both test guests stopped
and their private disks and ISO were removed after verification.

**Font finding.** check-service-startup251.py rejected Calc open.
Each process logged fontdirs251 installed followed by fontdirs251 xml.
The mapped cache spans summed to 64,488 bytes on Calc open and 66,880
on each subsequent launch. The UFS trace attributed 706,560 bytes to
libsstfontrules.so across six launches. The 359 test covered fonts.conf.
VCL also reads libreoffice/share/fonts/truetype/fc_local.conf. The native
probe reproduced the second parse with that exact 921-byte file.

**372 build.** Run the commands in 359 with the complete tree from 371.
Keep both original XML files in their relative locations. Use an empty
fontbuild directory. In a separate empty directory put a private copy
of the configured native Fontconfig build in hostfont.

```sh
(cd "$fontbuild" && bash "$media/cairo251/installed-fonts251.sh" "$tree371/fonts.conf")
bash "$media/cairo251/check-installed-fonts251.sh" "$PWD/hostfont" "$fontbuild"
python3 "$media/check-font-cache251.py" "$tree371" "$PWD"
```

The generator packs both event lists with source line numbers and
relative string offsets. Only exact input bytes select those events.
The package builder checks both files against the compiler inputs and
the library. Add fc_local.conf alongside fonts.conf under graphics/fonts
in the SS2 inputs and update trial/libfontconfig-lo.so.1.16.1.

The same probe on the prior native library used the general XML parser
nine times. The revision used it six times, keeping the three loads of
the exact local file independent of the optional provider. A one-byte
edit to either file still invoked the parser. Tests checked the Symbol
alias, disabled embedded bitmaps for Calibri, Cambria and Monaco,
unchanged Liberation Sans, directory precedence, provider unload, errors
without the provider, malformed XML, stale and missing caches, two warm
checks and adding a new font. Both raw SPARC builds agreed. Fontconfig
grew from 1,085,116 to 1,085,496 bytes. Only that library changed in the
3,226-file package. The 229-image, 16 SDK dependency and host launcher
checks passed. The manifest SHA256 is
7e02028fdbf352608200457c6a54432b8b335e1bd75ae1b5096427551c2a893c.

372 has not run in Solaris. The next integrated guest check must see
both installed inputs, mapped caches and no general parser invocation
or provider reads for ordinary documents. Check custom rules on first
and repeated use and with the provider unavailable separately. Physical
SPARC validation remains pending.

### Disk requests between launch rereads (373)

Use the retained traces and matching UFS extent maps from 305, 354 and
371. Run these commands for each complete SS2 workload on the host.

    python3 "$ss2/check-launch-distance251.py" "$map" "$vm"
    python3 "$ss2/launch-distance251.py" "$map" "$vm"

Each open and reopen starts a separate history. Exclude End navigation.
For each repeat of a 512-byte sector, count the distinct installation
sectors fetched since its previous request, using file path and offset.
Count each intervening sector once per interval, even when it appears
multiple times. Preserve trace order and process each request in ascending
disk offset order. Include read-ahead. Restrict both the endpoints and
intervening data to the LibreOffice installation used in the pressure
curve. The below columns are cumulative and use strict upper bounds.

The second pass credits each file once per distinct intervening sector
in each interval. Check the sum against the distance histogram. Intervals
can overlap. The file means describe the contents of a typical gap and
cannot be added to guest traffic. The fixture compares both passes to
direct enumeration of 9,841 short sequences with shared file offsets and
different files. Compare the six launch counters with startup-reuse251.py
and the launch totals with the pressure curve.

| SS2 build | RAM MiB | Reread MiB | Below 2 MiB | Below 4 MiB | Below 8 MiB | Below 12 MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 305 | 16 | 602.777 | 1.055 | 61.214 | 275.803 | 467.479 |
| 305 | 32 | 41.665 | 0.000 | 0.086 | 7.199 | 25.460 |
| 305 | 48 | 0.530 | 0.000 | 0.034 | 0.097 | 0.179 |
| 305 | 64 | 1.520 | 0.000 | 0.004 | 0.371 | 0.609 |
| 354 | 16 | 452.150 | 1.133 | 41.018 | 201.330 | 353.043 |
| 371 | 16 | 458.499 | 1.063 | 40.452 | 204.671 | 356.215 |

On 371, 68.9% of reread bytes followed at least 4 MiB and less than
12 MiB of distinct intervening reads. The average interval covered
9,330.54 KiB including 3,620.80 KiB in soffice.bin. On 354 those figures
were 9,297.02 and 3,578.76 KiB. Only build 305 in this table varies
guest RAM with the same binaries. The trace omits successful memory
accesses and this analysis excludes swap and OS traffic. It cannot give
a RAM requirement or predict a saving from an equivalent heap reduction.
These are archived QEMU results. No new guest or physical run was used.

### Place the shared SPARC font code by phase (374)

The 371 disk trace in section 373 identified the shared Fontconfig and
FreeType library among the largest contributors to intervening reads.
Use the normal installed-fonts251.sh command from 372 in a fresh directory.
Run from the configured cross-build with the existing gbuild archives and
the complete media251 recipes. The checked profile is a build input only.
The source and flags still come from the pinned gbuild tree. The host
probe in 372 uses trial for the two generated C sources as before.

In the SS2 inputs keep control, fonts.conf, fc_local.conf and the rules
provider. Use ordered/libfontconfig-lo.so.1.16.1 in graphics/fonts for
the target. The package builder checks the ordered image digest before
its configuration and dependency checks. Retain trial as the pre-placement
comparison in the build directory. Do not install an unordered library
when a profile check fails.

For a profile refresh, match blocks52 and tags52 from section 327 to that
run's exact program image. The unstripped control link includes the same
parser and has the same text digest. Use the following host commands.

    fc=libfontconfig-lo.so.1.16.1
    cmp "$program327/$fc" "$fontbuild/control/$fc"
    python3 "$ss2/executed251.py" "$vm327/blocks52" "$program327/$fc" >"$work/font.trace"
    python3 "$media/cairo251/graphics-layout251.py" train \
        "$fontbuild/control/linked" "$work/font.trace" >"$work/font-phases251.list"
    cmp "$work/font-phases251.list" "$media/cairo251/font-phases251.list"

After upstream changes, obtain a matching trace and review the profile,
coverage, configuration and ABI before updating the checked inputs and
package digest. A change in executable text invalidates the old profile.
The original trace matched one load base with 113 supporting pages and
9,845 block records. Its 692 unique function names and phase masks yielded
602 names in the installed-rules library. Unmatched functions retain their
normal availability. The recipe uses no target-side profile reader.

The build reproduced all 29 Fontconfig and 44 FreeType objects and the
unstripped pre-placement library byte for byte. It kept the optimization
settings, split functions into separate sections and linked the same
sectioned objects both ways. All 1,878 named functions with positive
sizes matched in name and size. The verifier checks direct calls within
these functions and the initialization and termination sections. It also
checks exported addresses, relative slots and unchanged allocated data.
It allows address immediates to change. This check cannot establish
execution equivalence. Separate negative checks rejected a changed init
call, symbol value, relative slot, constant and instruction.

The table counts distinct 4 KiB file pages intersecting entire named
functions selected by the original trace. It includes unused parts of
large functions and excludes newly introduced or unmatched names. The
editor rows are unions over phases 1–10, 11–22 and 23–31 of tags52.

| Training coverage | 372 | 374 |
| --- | ---: | ---: |
| Calc | 128 | 66 |
| Writer | 119 | 56 |
| Draw | 119 | 56 |
| Union | 128 | 66 |
| Sum across 31 separate phases | 1418 | 656 |

No individual phase grew. Splitting alone covered 129 pages in union.
The stripped library remained 1,085,496 bytes. The clean build with the
checked profile reproduced the ordered library. The assembly, 229 office
image audit, 16 SDK dependencies and launcher checks passed. Only that
library changed among 3,226 files relative to 372. Manifest SHA256

    ffa88967d371829bbf92162277a81959d82eeaaa0ad44d26c9d229762c9d1c1d

Repeat the 371 workload and the 372 service checks in the next combined
guest run. Verify font selection, rendered content, first-use paths,
paging and CPU. The page counts describe placement only. Guest savings
and physical operation remain unverified.

### Shared layout for Cairo, Pixman and the font library (375)

The graphics-layout251.py helper used in 374 now checks all three
libraries. In the cross-build container, use fresh output directories
and the graphics inputs from 374. Keep the original shared-fonts and
glyphs pairs for control checks. The full SS2 assembly also requires
graphics/ordered containing just the two new stripped libraries.

    (cd "$drawbuild" && bash "$media/cairo251/drawing-link251.sh" "$inputs/graphics")
    cp -R "$drawbuild/ordered" "$inputs/graphics/ordered"

For profile review repeat the section 374 trace extraction with the
Cairo and Pixman program images from 327. Run graphics-layout251.py train
against the corresponding cairo/control/linked and pixman/control/linked
images. Compare with cairo-phases251.list and pixman-phases251.list.
The trace extractor found one base per image with 85 and 18 supporting
pages respectively. The profiles include 680 Cairo and 101 Pixman
functions. The Pixman control precedes the change in 345. The trial
and ordered builds both include the on-demand glyph vector.

The builder replays 137 Cairo and 32 Pixman units from the same Ninja
commands and the existing source generators for palette reads, partial
uploads, paint bands and bounded glyph caches. Only the historical
Cairo control maps the temporary source directory to the original
spelling in __FILE__. The current link uses the relative source path.
The two original stripped controls and the 345 glyph library matched
their raw build inputs byte for byte. Repeating the combined build
reproduced both unstripped ordered libraries and the 374 font library.

The helper selects only unambiguous names for placement. It compares
duplicate local functions by occurrence in address order. The new links
preserved 3,333 Cairo and 985 Pixman named functions with positive sizes.
Separate altered copies of each library were rejected for changes in
an initialization call, a dynamic symbol, a relative address, a constant
and a code instruction. The complete assembly checks the paired inputs,
the output hashes, dynamic contracts and final installed code, symbol
values and allocated data after lookup table processing.

Use the same 4 KiB whole-function coverage calculation as in 374. The
three libraries occupy separate files. Each cell gives the original
and ordered page counts for the selected function names.

| Editor | Cairo | Pixman | Fontconfig and FreeType | Sum |
| --- | ---: | ---: | ---: | ---: |
| Calc | 99 to 41 | 25 to 8 | 128 to 66 | 252 to 115 |
| Writer | 105 to 43 | 25 to 7 | 119 to 56 | 249 to 106 |
| Draw | 104 to 45 | 29 to 9 | 119 to 56 | 252 to 110 |
| Union | 107 to 45 | 29 to 9 | 128 to 66 | 264 to 120 |

None of the 31 individual phase counts grew. The union covers 144 fewer
pages across the three files. The stripped sizes were unchanged. The
difference cannot establish resident memory or disk savings.

Run check-flat251.py, check-flat-read251.py, check-flat-rect251.py and
check-paint-bands251.py in media251 and the native Pixman test from 345.
The host runs passed 256 palette indices, 72 XImage cases, 522 rectangles
per byte order, 32,767 widths, 13 clipped pairs, 32,768 handles and seven
allocation failures with retries. The upstream glyph test checksum was
FA478A79. These host probes exercise the source algorithms. The SPARC
links still require the combined 16 MiB guest workload and render checks.

Both complete package runs passed the image and launcher checks and
produced the same 3,226-file manifest. Only libcairo-lo.so.2 and
libpixman-1.so.0 changed relative to 374. Manifest SHA256

    9e82207a24b6e32cad9efcef45f92cc674e1b06c3e255a78c58884e2b493fa7c

### Share exception cleanup across UNO, file access and ICU (376)

Use the configured cross-builder, the 375 SS2 inputs and the packaged
shared C++ runtime. Set media to the absolute media251 directory and
inputs to a private copy of the inputs. Work in a fresh directory with
the SPARC compiler and binutils on PATH.

    work=$PWD
    bash "$media/service-unwind251.sh" "$inputs/runtime/standard/shared" "$inputs/base/libreoffice/program"
    for mode in control unwind shared; do
        mkdir -p "$inputs/runtime/services/$mode"
        while read -r name; do
            cp "$work/$mode/$name" "$inputs/runtime/services/$mode/"
        done < "$media/service-unwind251.list"
    done

Keep all three variants for the stage checks. Run the usual host package
and simulated launcher checks with a fresh output directory.

    python3 -IB "$media/stage-integrated251.py" ss2 "$inputs" install "$sdk/dt/lib" "$sdk/openwin/lib" "$sdk/lib"
    python3 -IB "$media/check-launch251.py" install/tree

The control retains the original private exception code. The unwind
variant uses the existing shared runtime. The shared variant also puts
exception frames in read-only storage. The UNO build and diagnostics now
source uno-link251.inc. Unstripped unoidl, cppuhelper and bootstrap links
matched their originals. All 33 stripped links reproduced on a second
build. Nine controls matched the original files exactly. The ICU common
and i18n originals matched their controls followed by 202,000 and
1,083,184 zero bytes respectively. GNU ld still warns that the type and
size of icudt78_dat are undefined in all three variants. The data
provider is unchanged.

Check exported interfaces, dependencies, imports, code size and the
normalized frame tables. Altering symbol visibility, an exception header
count, a lookup address or a common information entry encoding in scratch
files caused rejection. The 11 clients removed 286,308 bytes of duplicate
text. Moving the 13,544 checked frame entries to read-only storage reduced
writable segment sizes by 337,176 bytes relative to the unwind variant.
That measurement is independent of the installed file sizes.

Only the 11 listed files changed from 375. Installed bytes fell by
1,601,592 including 1,285,184 bytes of zero padding. Both assemblies
passed the 229-image and 16-dependency checks and the launcher checks.
The two 3,226-file manifests had identical SHA256

    2f3fb417219372fc3dccb5167786557391d0335e7a6541d77e63f38de0d7d375

Seven of the 11 files had reads in the archived 371 guest workload.
No resident memory or paging improvement has been measured for 376.
Include unwind-test251, exceptions crossing UNO and file access, failure
and recovery opening missing or damaged documents, locale handling and
rendering in the combined guest run. Physical hardware checks remain open.

### Document services and code placement (377)

Start with the 376 SS2 inputs. In the configured cross-builder supply
the 359 defaults trial, 371 filter-named build, package buffer tree
with package.list and xstor.list, and locale-services251.sh directory
with main.list. Retain all their source overlays next to the SPARC
objects. Use absolute paths. The output directory must be new.

    python3 -B "$media/document-link251.py" "$work" "$inputs/runtime/standard/shared" \
        "$defaults" "$filters" "$package" "$locale"
    for mode in control unwind shared ordered; do
        mkdir -p "$inputs/runtime/documents/$mode"
        cp "$work/$mode"/*.so "$inputs/runtime/documents/$mode/"
    done
    python3 -IB "$media/stage-integrated251.py" ss2 "$inputs" install "$sdk/dt/lib" "$sdk/openwin/lib" "$sdk/lib"
    python3 -IB "$media/check-launch251.py" install/tree

The configuration, filter, ZIP, storage and locale controls reproduced
the installed inputs exactly. Keep the locale pool independent of
libicui18n and its optional service provider. Sharing the unwinder removed
130,140 bytes of duplicated code. The frame-only comparison verified
5,957 frame entries and 146,048 fewer writable segment bytes. The
separate code layout pass also covered the local file provider, UCB
and stoc services. It left the locale pool in its shared layout.

The dry run of Makefile.gbuild reported the missing Git metadata in
the source export when querying BUILDID. Make succeeded with the required
78 commands. The configuration recipe supplied another 31 units.
The build checks the active lists against gbuild before switching to
the private objects. It compares the function inventories with the
current unplaced links and verifies calls, dynamic symbols, relocations,
exception records and frame lookups between the sectioned and ordered
links. The stage checks both sides of each ordered pair. Changing a
call destination, lookup address, exception table, input or output
in five scratch cases triggered rejection. All 15 unwind comparison
files and seven ordered libraries reproduced across builds.

For profile regeneration, run executed251.py as in 374 on each of
the seven 327 images with blocks52. Name the output files by SONAME.
Use matching unstripped reference links with the same names. Training
checks the text digest, offset and size before extracting masks.

    python3 -IB "$media/document-link251.py" train "$reference" "$traces" > profile
    cmp profile "$media/document-phases251.list"

Of 2,424 distinct profiled function names across libraries, 2,340
matched unique functions in the current links. The projection counts
4 KiB file pages intersecting full ranges of those functions. The
controls here already use the shared unwinder. The sectioned column
uses function sections without the placement script.

| Library or group | Control | Sectioned | Ordered |
| --- | ---: | ---: | ---: |
| Configuration | 77 | 76 | 56 |
| Filter configuration | 60 | 57 | 38 |
| ZIP package | 91 | 93 | 69 |
| Storage | 77 | 73 | 40 |
| Local files | 64 | 64 | 44 |
| UCB | 42 | 44 | 24 |
| stoc services | 12 | 13 | 10 |
| Union | 423 | 420 | 281 |
| Sum of individual phases | 5132 | 5017 | 2940 |

No ordered count exceeded its control in any of the 31 phases.
Using the same tags52 groups as 374, Calc went from 419 pages to
279, Writer from 421 to 280 and Draw from 420 to 278. The shared
checker reproduced the 375 graphics counts. Profile projections do
not establish changes in resident memory, faults, CPU or disk reads.

The two SS2 assemblies passed the 229-image and 16-dependency audit,
launcher simulations and failure checks. Only these eight libraries
changed from 376. Installed size fell by 138,156 bytes. Both 3,226-file
manifests had SHA256

    30ef4aa9e15388cd1f9ac2ba974f66dbc96177e6ab32b5e821db16fea0194aff

Repeat the combined 16 MiB workload for real startup, edits, scrolling,
save and reopen. Include configuration overrides, deferred filter and
locale use, failed opens, UNO exceptions and ZIP recovery. Compare
rendering, first and repeated operation latency, CPU, paging and reads
at the same disk limit. Hardware validation remains pending.

### Combined SS2 measurement of 377

Use the same SS2 ROM, workload, saved-file checks and comparison commands
as 371. With the 377 manifest above, package-ufs251.py verified all
3,226 files on the private ISO and after installation. The 64 MiB setup
guest built and verified the five font caches. Only the separate 16 MiB
measurement guest ran the applications. Solaris 2.5.1 reported 16 MiB
and eight planes. The virtual disk was limited to 4 MiB/s. Run one
editor at a time in Calc, Writer, Draw order in a single CDE session.

The 31 phases and 280 file records agreed across the reports.
Use compare-cost251.py metrics from the pressure-curve251.py groups.
Reads and writes include guest activity during the marked phases.
CPU, major faults, peak sampled RSS and peak break are process measures.
Swap reads are included in total reads. The peak columns use KiB.

| Run | Read MiB | Swap read MiB | Write MiB | CPU s | Major | RSS | Break |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 371 | 1490.773 | 332.594 | 245.231 | 132.825 | 180382 | 9872 | 4480 |
| 377 | 1333.202 | 297.105 | 223.501 | 207.216 | 161580 | 9540 | 4480 |
| Calc | 451.488 | 96.477 | 75.828 | 71.377 | 55271 | 9540 | 4112 |
| Writer | 421.610 | 90.766 | 65.820 | 66.269 | 50955 | 9440 | 3688 |
| Draw | 460.104 | 109.863 | 81.853 | 69.570 | 55354 | 9420 | 4480 |

Within /export/home/lo37/libreoffice/ alone, sum the three editor
columns in suite-files251.py, excluding between-run traffic. The total
fell from 876.644 to 774.815 MiB. Cairo, Fontconfig, Pixman and the font
rules provider accounted for 65.166 to 37.711 MiB. The seven ordered
document libraries went from 99.107 to 76.537 MiB. The executable
went from 341.570 to 319.004 MiB. These are combined observations
with read-ahead. They cannot isolate the effect of individual changes.

Across six launch phases the installation accounted for 538.398 MiB
including 397.891 MiB of repeated data, down from 607.757 and 458.499.
Regions reread in all six accounted for 317.886 MiB including 167.238
from soffice.bin. Interaction read 170.604 MiB, including 41.723 MiB
from swap. There is still substantial disk pressure at 16 MiB.

The CPU increase needs investigation. User and system seconds went
from 83.208 and 49.617 to 132.830 and 74.386. Open and reopen alone
accounted for 51.432 of the 74.391 additional seconds. The largest
increases were Calc reopen at 15.743 seconds and Draw open at 13.392.
Host QEMU process CPU went from 1991.480 to 1900.600 seconds over
the monitored sessions. Host swap-out counters advanced by 598,916
and 402,028 pages respectively. Keep guest and host accounting separate.
Check repeated matched runs under controlled host load before attributing
the difference. Neither a net speedup nor hardware usability is established.

All 17 content probes and seven Draw preview strips passed. Sixteen of
25 frames matched exactly. Eight Writer caret regions of 2 by 16 pixels
and one Draw caret region of 2 by 17 pixels differed. Calc kept 21,
the doubling formula and 42. Writer retained its page break and both
paragraphs. Draw retained the label edit and all 24 pages. First exact
Page Down and return observations were 2.021 and 2.023 seconds for
Calc, 1.020 and 1.022 for Writer, 1.522 and 1.025 for Draw. Sampling
at approximately half-second intervals limits precision.

The six standard menu-use checks observed reservations without activation.
The separate Edit menu activation test needs its own capture. All six
launches indexed 428 filter and type records and expanded two. The service
startup check that failed in 371 passed. Each launch used the installed
and local font paths, with zero observed disk reads attributed to the
optional XML rules provider. Dedicated damaged-file recovery, locale
first use and exception propagation checks remain open. Both guests
stopped. The two private disks and ISO were removed after verification.
Physical SPARC qualification remains pending.

### SPARC service bindings and launch CPU windows (378)

Use the 377 inputs and matching SDK directories in their original order.
Keep the 377 installation as the control. The ss2 profile now resolves
eligible service references after desktop and provider layout.

    python3 "$media/stage-integrated251.py" ss2 "$inputs" "$out" "$dt" "$ow" "$sdk"
    python3 "$media/check-launch251.py" "$out/tree"
    python3 "$media/check-service-bindings251.py" "$control" "$out" "$asm" "$dt" "$ow" "$sdk"
    cd "$asm"
    sparc-sun-solaris2.7-as -32 -Av7 --fatal-warnings -o calls.o calls.s
    sparc-sun-solaris2.7-objcopy -O binary -j .text calls.o actual
    cmp expected actual

Leave the original 12 editor clients and the dependency closure of
standalone tools alone. Each additional client must already require
the fixed desktop through a strong non-PLT import. Retain all eager
relocations for one such name in each client. Keep symbol names, the
entire PLT relocation table and provider load policy unchanged. This
is specific to the matching packaged executable and libraries.

Two stages produced identical trees of 3,226 files. SHA256SUMS digest
fbbb973507116d4c081e738600076a04805089146ca3b65a6c4759d19c2b10da.
The dependency check covered 229 office images and 16 SDK dependencies.
Host launcher checks passed for six invocations, standalone diagnostics
and failure propagation. Exactly 48 libraries changed. The audit checked
7,893 fixed call slots and 12,027 precomputed address writes. GNU as
matched 37,996 bytes covering 4,749 distinct destinations and the final
delay instruction. All 48 rejected a damaged mandatory reference and
eight invalid call cases each. All 41 with address changes rejected an
altered destination. Rechecking the existing 12 clients found 14,373
fixed calls as before.

Compare the modified basenames to the program paths in the 377
read-reuse251.py report. Twelve appeared during the six launches.
They contain 601 changed calls and 199 precomputed address writes.
In these twelve, summing distinct named .rela.dyn requests per file
with lookup-layout251.py requests gives 1,909 before and 1,829 after.
The corresponding reduction across all 48 is 3,047 of 9,843. File
traffic does not prove execution of a particular call. No change in
installed size or measured runtime benefit is claimed.

Run cpu-windows251.py on each retained 16 MiB run directory. Use the
last disk checkpoint of each start and launch group. Require a host
sample entirely to each side of each marker, allowing for timestamp
precision and collection duration. Take guest process CPU from marked
phase-cost251.py samples. Reject incomplete coverage, clock discontinuity
and decreasing CPU. The inner and outer QEMU intervals include guest OS
activity. Host wall times include scripted waits. Neither measures time
to first edit. Results in seconds from archived QEMU traces follow.

| Launch | Wall 371 | Wall 377 | App CPU 371 | App CPU 377 | QEMU CPU 371 | QEMU CPU 377 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Calc open | 139.37 | 115.29 | 16.761 | 19.479 | 131.77–139.74 | 105.18–112.83 |
| Calc reopen | 160.74 | 135.95 | 13.271 | 29.014 | 156.61–164.65 | 122.82–130.59 |
| Writer open | 124.14 | 119.52 | 12.950 | 19.708 | 115.53–123.53 | 108.39–115.38 |
| Writer reopen | 140.61 | 120.12 | 14.889 | 21.957 | 134.33–142.30 | 112.14–119.95 |
| Draw open | 144.47 | 167.95 | 16.109 | 29.501 | 138.61–146.61 | 154.60–162.17 |
| Draw reopen | 160.85 | 143.87 | 14.841 | 20.594 | 156.48–164.49 | 138.20–146.14 |

Repeat the 373 distance checks on the 377 UFS map and guest traces.
All six sector counts and 9,841 fixture sequences matched. Of 397.891
MiB reread, 285.153 MiB (71.7%) followed at least 4 and less than
12 MiB of distinct installation reads. The mean interval held 8,801.81
KiB, including 3,631.30 KiB in soffice.bin. These intervals omit memory
hits and include read-ahead. They cannot establish the amount of RAM
needed to prevent eviction. Build 378 awaits combined guest testing.
Physical SPARC validation remains pending.

### Desktop storage and SysV lookups (379)

Use the complete 378 stage as control with its exact inputs and SDK
search order. Repeat the 378 staging and host launcher commands. The
SS2 profile applies --desktop-lookups after the final service bindings.

    python3 "$media/check-desktop-lookups251.py" "$control" "$out" "$dt" "$ow" "$sdk"

The executable resolves its own unversioned R_SPARC_GLOB_DAT references
to private weak C++ objects in .bss, .data.rel.ro and .rodata. Require
one default-visible, nonempty definition, zero addend and a writable,
zero-initialized GOT slot. Exclude exports and strong or weak references
from the packaged providers, both SAL variants, utilities and transitive
SDK dependencies. Keep the original weak definitions and their storage
addresses. The existing service and editor binding rules are unchanged.

Keep all symbol and string offsets. In each SysV bucket, give names
requested by the packaged relocation streams precedence in a stable
partition. Preserve buckets containing UNO implementation entry points
and all buckets searched by the three editors' remaining dynamic calls.
All spellings retain their original symbol indices and precedence among
matches. Reject unrelated edits and check that a second partition
produces identical bytes.

An earlier prototype reordered both symbol and name tables. The static
model improved, but replaying matching name reads from the 329 diagnostic
increased estimated name pages per interval. That older profile uses
different binaries. It served only to discard the prototype. The shipped
layout leaves both tables byte-identical.

The two host stages contain 3,226 files each. Manifest SHA256
6e23dc700d931d473995bcf7e1c0a9d5c94512ee7678bcde10fd59e39530b9ae.
Only soffice.bin differs from 378. The audit reverses the hash changes,
then checks all relocation and data changes against the original image.
It rejected a damaged GOT pointer, changed instruction, conflicting
definition, unrelated edit in the hash pass and missing chain updates.
The package audit checked 229 office images and 16 SDK dependencies.
The host launcher simulated six launches, diagnostics and error returns.

Non-PLT writes fell from 1,213 to 1,056. Both sets occupy 57 target
pages of 4 KiB. The new order changes 1,257 chains. Count symbols
visited by the executable lookup model including unsuccessful searches.
The editor rows combine the executable and editor non-PLT requests.

| Probe stream | 378 | 379 |
| --- | ---: | ---: |
| Writer | 2600 | 2198 |
| Calc | 2214 | 1831 |
| Draw | 2038 | 1669 |
| Shared eager | 853 | 838 |
| Shared calls | 8648 | 8597 |
| Optional eager | 6059 | 5926 |
| Optional calls | 49767 | 48598 |

The three pending editor call sequences matched index for index.
For each editor compare both lookup orders, eager, remaining and full
binding, 4 and 8 KiB pages and seven capacities from 8 to 4,096 pages.
Of 252 combined model comparisons, 160 had fewer misses and 92 were
unchanged. No increase occurred in the 50 executable-only comparisons.
The model excludes read-ahead, other active providers and kernel paging.
The combined guest run and physical validation are pending. No RAM, CPU
or disk savings are credited to these changes yet.

### Share pending registry state within each parser (380)

Use the defaults trial from 359. Verify its candidate libconfigmgrlo.so
against both libraries and runtime/documents/control in the 379 inputs.
The correct control is 539,512 bytes with SHA256
c246206d0a4fefe2c79bd392b1cd4b85fca95ac988847bfb9b7971744abec458.
An earlier 539,608-byte trial used different typed getters. Exclude it.

A group holds either a pending record or its live member directory.
Each parser shares immutable source, data owner, layer and schema
bindings until one changes. Each group retains its own span, overlays,
discovery values and recursion guard. Publish the completed directory
only after the detached parse succeeds. Failed loads retain the pending
record for retry. Font checks on existing records during a layer update
must leave pending filters and schemas alone.

In the configured cross-builder use fresh absolute paths. The two
registries and 261 paths come from the schema comparison in 353.

    bash "$media/config-node-build251.sh" "$defaults" "$work/packed" group-storage
    bash "$media/member-directory-size251.sh" "$defaults" "$work/packed"
    mkdir "$work/control-native" "$work/packed-native"
    bash "$media/check-filter-discovery251.sh" "$defaults" "$work/control-native" "$registry353" fields
    bash "$media/check-filter-discovery251.sh" "$work/packed" "$work/packed-native" "$registry353" fields
    SST251_CHECK_DEFAULTS=1 bash "$media/check-schema-branches251.sh" "$work/packed" "$work/packed-native" "$registry352" "$registry353" "$paths"
    python3 -IB "$media/bench-filter-fields251.py" --groups "$work/control-native/test-discovery" "$work/packed-native/test-discovery" "$registry353"

The first storage experiment added C++ variant exception symbols and
failed the ABI check. A subsequent assertion caught the parser probing
a pending group for font data. The corrected test covered all 243 filters,
185 types and both passes over the nested schema paths. It also covered
clone independence, frozen default edits, overrides, missing providers,
bad field indexes, malformed branches, retries and unrelated reads under
ASan and UBSan. The second traversal added zero properties. The source
replay rejected changes to four input anchors and reproduced the compiled
sources. An intermediate layout increased live bytes after expanding
the entire catalog. The group benchmark rejects it.

Ten alternating process pairs used the same registry with tracing off.
Linux sanitizer counters include the harness and its saved copies.
Allocation counts include startup through the first checkpoint. CPU is
the median for the discovery scan only.

| Linux native configuration harness | 379 control | 380 |
| --- | ---: | ---: |
| Initial allocation requests | 10155 | 9723 |
| Initial live bytes | 599156 | 565648 |
| After discovery and repeat, bytes | 783504 | 749996 |
| After full expansion, bytes | 1047540 | 1045304 |
| Discovery allocation requests | 6583 | 6583 |
| Discovery CPU ms | 6.614 | 6.856 |

The CPU ranges overlapped at 6.285–7.825 and 6.070–9.833 ms. Live
properties matched at 922 before expansion and 3,605 afterward. The
SPARC compiler reported a 48-byte GroupNode and a 20-byte NodeMap on
both sides. The Linux group object remained 88 bytes.

Repeat document-link251.py from 377 using the packed configuration tree
in place of the defaults tree. Verify the control against the packed
candidate and install that control in inputs/libraries. Update only the
configuration library in the four runtime/documents sets. The dry-run
build identification probe reported missing source Git metadata as in
377. All 109 units rebuilt. All other document links matched. Verify the
shared and ordered pair before updating its digest in shared-unwind251.py.
Repeat stage-integrated251.py ss2 and check-launch251.py from 378.

The 3,226-file SHA256SUMS digest is
9e25e88ff15afa44cec1691b2595e95e5302ea3e6bbd76b367ab964fa0d1407c.
The audit checked 229 office images and 16 SDK dependencies. Host
launcher checks passed. Only libconfigmgrlo.so changed. It retained 170
exports, 212 strong and eight weak imports, and 18 dependencies. File
size increased by 6,536 bytes including 5,378 bytes of extra alignment
space between load segments. Text grew by 624 bytes. Both layouts span
125 pages at 4 KiB or 63 pages at 8 KiB. Segment spans do not measure
residency. Combined SS2 emulation and physical checks remain pending.

### Allocation lifetimes in the integrated desktop (381)

Use the 380 package and repeat the private 321 diagnostic with the 377
workload. The application package remains unchanged. Run heap-stage251.py
to add the probe and instrument the private launcher. The resulting
3,227-file manifest has SHA256
afb58d451d3959d0a31e392bcbceb07bf67ce905938aa3a98cd5d48c3502a931.
Use the same probe, host plugin, paired-ufs251.sh and phase sequence as
321. Verify the 64 MiB development setting in Solaris and eight X planes.
Use one fresh SS2 overlay with the 4 MiB/s disk limit. Do not compare
instrumented timings with ordinary runs.

Run check-heap-report251.py and repeat the heap-report251.py command
from 313. Use the 365 trial map with the verified 380 desktop text
digest 7e692ebf50ad4beaddb6a4f56207a40a80f4e7fc77b41803ea6bbe8ec3637225.
The 75,419 spans cover all executable text. Include the unstripped Calc
link with matching text from 315 and the following selectors.

    --frame libsclo.so=ScTableStyleGenerator --frame svxacorr.o \
    --frame libconfigmgrlo.so --frame libuno_cppu.so.3

The lifetimes.tsv report groups each live allocation by the checkpoint
that ended its allocation interval and the group from groups.tsv. For
example, writer-edit at writer-save counts surviving requests between
open and the first edit. A resize begins a new lifetime. Closed groups
can lose bytes or blocks. Increases and reappearing groups fail the
reader checks. Histories reset at launch. An interval includes unrelated
work before the next marker. A surviving request need not be resident
or still useful. A SAL page can serve multiple callers.

The archived 321 summary, groups and stack path totals reproduced
byte for byte. Use --curve-ram 64 with check-service-startup251.py and
discovery-use251.py for the development run. Their default 16 MiB mode
reproduced both original 377 reports. The explicit 64 MiB mode rejected
the 16 MiB capture. Repeat menu-use251.py, saved document verification,
compare-suite251.py check_render and check-preview-pixels251.py with
the 377 frames as the reference for the preview strips.

#### SS2 results for the instrumented 380 package

One Solaris 2.5.1 QEMU development session completed all six launches.
Amounts below are live requested bytes at the named checkpoint. The last
column counts only requests from the opening interval still live at save.
The comparison spans all changes since 321.

| Editor and phase | 321 | 381 | From open at save |
| --- | ---: | ---: | ---: |
| Calc open | 3664896 | 2638487 | |
| Calc save | 4421495 | 3397050 | 2594074 |
| Calc reopen | 4212363 | 3174890 | |
| Writer open | 3405774 | 2371775 | |
| Writer save | 4181869 | 3149402 | 2334930 |
| Writer reopen | 3765840 | 2740649 | |
| Draw open | 4816008 | 3176017 | |
| Draw save | 5301993 | 3692314 | 3101375 |
| Draw reopen | 4863263 | 3237232 | |

At save, 98.3%, 98.4% and 97.6% of the opening requests by size were
still live. In groups.tsv the retained opening bytes for libconfigmgrlo
fell by 313120, 313870 and 313050 respectively. The separate SAL 4080
byte chunk group fell by 240720, 236640 and 244800. The xmlreader group
rose by 63159, 63063 and 68264. Objects can move between groups when
link maps change. These counts exclude allocator overhead. At save the
three traces reported 2, 2 and 4 unmatched releases and 64, 72 and 159
replaced addresses. Treat totals as observations from the probe.

The first Calc formula interval still accounted for 465723 bytes at
save, the first Writer edit for 592845 and Draw selection for 107718.
Stacks through ScTableStyleGenerator held 187228 bytes in 3439 requests
at Calc open and save, and 187176 at reopen. Stacks through svxacorr.o
held 85446 bytes in Writer and 84726 in Draw at save. Inclusive stacks
overlap and can include shared pools. Do not count them as savings.

The menu and service checks passed. Each process indexed 428 filter and
type records and expanded two. Of 261 schema groups, Calc loaded 58 and
59, Writer 107 and 107, and Draw 55 and 57 on open and reopen. All 17
content checks and seven Draw preview comparisons passed. Sixteen of 25
full frames matched 377. Differences occupied eight 2 by 16 Writer
rectangles and one 2 by 17 Draw selection rectangle at caret locations.
Calc kept 21, the formula and 42. Both Writer paragraphs and all 24 Draw
pages including the edit survived. Low-memory CPU, paging, optional
feature activation and physical checks remain separate.

### Defer Calc default table styles (382)

The 381 blank Calc exercise reached ScTableStyleGenerator during opening.
The document now snapshots the original theme palette when the drawing
layer would generate the defaults. Availability checks still enable the
menu. Lookup, insertion and JSON enumeration materialize the defaults
once. Imported replacements and explicit theme changes use the existing
generator. Clearing the defaults discards a pending request. A failed
generation propagates the error and leaves the request available for
retry. The next generation clears any partial default entries.

Run apply-source.sh on the extracted source and rebuild consumers of
sc/inc/tablestyle.hxx together. ScTableStyles has a new private pointer.
Do not mix objects that allocate the collection using different layouts.
For an isolated comparison use the same unmodified source extract for
both trees, then run the following commands in lo-replay.

    python3 -EB calc-defaults.py "$candidate"
    python3 -IB check-calc-defaults.py "$candidate"

The host test compiles the generated collection code under ASan and
UBSan with a two-style generator, mock bindings and the JSON entry
path. It passed unused checks, first and repeated lookup, original
palette capture, conflicting custom insertion, explicit replacement,
clear, exception propagation and retry. Changing an anchor in each of
the three files separately stopped source preparation before writing.

Repeat the 315 SPARC replay with its page break headers. Compile
documen2, documen9, tablestyle and TableStyleGenerator together, using
function sections for the first two. In a separate include overlay
also copy the unchanged defaulttablestyledata.hxx beside tablestyle.hxx
because it uses a quoted relative include. The controls matched all
four original objects and both stripped links byte for byte. The
candidate changed the first three objects. Reuse the object order and
change the corresponding paths in both the response list and the
section order. Both links retained their dynamic symbol contracts
and dependencies. The new raw and visible SHA256 digests are

    5d8bd454c26c9d71b7412fbdfb0ff65c01ec7b28ff00a2fbb1b3861f54c5af72  raw/libsclo.so
    86c5f25d6b74b449c64eb40cb30b504141c403bafc9ba2f4b5e938c163cc312e  visible/libsclo.so

Repeat lookup-layout251.py, lookup-demand251.py and lookup-reuse251.py
on the four raw libraries. The 380 control reproduced the placed files.
Stage the new visible, raw and placed Calc inputs with stage-integrated251.py
ss2. The 3,226-file SHA256SUMS digest is
7cb569eecfabaeca5f344beae7452fffffac2d490b80f6ae88a7d8a9bf9a97d6.
Only libsclo.so changed, from 16958012 to 16961356 bytes. The package
inventory, 229 office images, 16 SDK dependencies and host launcher
checks passed.

The guest in 381 predates this change. In the next combined run compare
blank edit, save and reopen, first and repeated table use, styled imports,
custom names and theme undo. Check that unused documents never enter the
generator. Verify styles, rendering, user-visible errors, CPU, paging and
allocation lifetimes. No target memory reduction has been measured for
this change. Physical hardware validation remains pending.

### Allocate file buffers on first buffered access (383)

In the 381 QEMU trace at 64 MiB, filter complete/sites.tsv on the
libxmlreaderlo.so+4cf0 caller and libc.so.1+3a8d8 allocation. Calc and
Writer each retained 13 requests totalling 53248 bytes at open, save and
reopen. Draw retained 14 totalling 57344. The caller opens a file for
mapping. The Unix handle allocated a page even for mapping alone.

Run the following from lo-replay/media251 with a clean upstream source
directory in SRC and Clang with the address and undefined behavior
sanitizers available.

    python3 -IB check-file-buffer251.py "$SRC/sal/osl/unx/file.cxx"

The test compiles both versions of the handle with host string and
sequence adapters. It uses real descriptors, mappings, pipes and
positioned transfers. For 13 and 14 mapped handles, original page
allocations were 53248 and 57344 bytes with 4096 byte pages and 106496
and 114688 with 8192 byte pages. Both revised cases requested zero
file buffer bytes at either size. This excludes the mapped contents.
Small transfers and line reads share a single refill routine. Both
versions passed 4000 seeded mixed transfers per page size. First-use
allocation failures returned NOMEM and retries succeeded.

A separate control case reproduced a line reader defect. For 4095
characters and a CR at the last byte of a 4096 byte page, the original
returned 8191 characters and consumed 8192. Within a page the original
also left the LF in a CRLF pair for the next call. The revised reader
counts each terminator once. CR, LF, CRLF, empty lines, consecutive
terminators, multiple pages, subsequent lines and EOF passed.

Regenerate the string-pages251.sh gbuild commands with sal/osl/unx/file.cxx
included. If using SST251_STRING_COMMANDS, refresh that file too. With
SST251_COMPACT_STRINGS, SST251_STRING_BANDS, SST251_SIZED_BUFFERS and
SST251_READONLY_FRAMES enabled, the seven RTL objects matched the previous
build byte for byte. The SPARC SAL text grew by 76 bytes. Data and BSS
were unchanged. Stage the candidate as native/libuno_sal.so.3 with the
382 inputs. support-index251.py bypassed 264 imports and reproduced the
installed library byte for byte. Only pipewake/libuno_sal.so.3 changed.

    3dc47033cd0c4e12233a104dbc692f6a2bc11eea13a2ac31c04f4a3cb24010e5  candidate.so
    f4ec72fb6726f40e66963a4b1014987507762e2e15485e7a6a5831b9f50cc70e  pipewake/libuno_sal.so.3
    c1875130e3e2251a3fd9e0f39e3cbd715c7c8dd8c60b279391e8fb3e82f30347  SHA256SUMS

The 3226-file inventory, 229 office images, 16 SDK dependencies, SAL
interface and host launcher checks passed. In the next combined guest
run compare file allocations, save and reopen fidelity, RAM, CPU and
paging. This host test measures allocation requests only. Guest savings
and physical performance remain unverified.

### Shared EditEngine AutoCorrect storage and repeated input comparisons (384)

The 377 file trace attributed 22528 bytes of acor_en-US.dat reads to
Writer and the same to Draw, with none in Calc. In 381, stack samples
through svxacorr.o first grew from 176 to 85390 live requested bytes
at Writer edit and from zero to 84726 at Draw home. These are inclusive
stacks. Calc showed zero in the recorded workload.

Use this check in lo-replay/media251. SRC is the configured source root,
and TREE is the staged installation tree.

    python3 -IB check-autocorrect251.py "$SRC/editeng/source/misc/svxacorr.cxx" \
        "$SRC/include/editeng/svxacorr.hxx" "$TREE/libreoffice/share/autocorr"
    python3 -IB check-input-demand251.py

The list now indexes the shortcut inside each word. It still uses
OUString hashing and exact key equality. Erasure and conversion to
sorted form extract nodes before moving their values. Initial search
reuses up to 16 ranges of the same input, checking both start and
length. No text survives the call. Wildcards, multiword matches,
transliteration, date exceptions, colon forms and continuation still
use EditEngine matching rules. No list is loaded in advance.

Compare the actual upstream and adapted list, iterator and matcher
methods using the same string, collator and transliteration adapters.
The Clang and GCC 14 host runs with address and undefined behavior
sanitizers matched every recorded result, position and ordering within
each compiler. The checks covered insertion, duplicate rejection,
removal, reload, hash and sorted modes, continuation and copied
iterators, mixed-width input, kana, competing wildcards and date and
delimiter cases. The packaged lists were imported in full. Search
probes sampled every 31st entry, shortened forms and repeated queries.
The adapters count input slice constructions. These are host workload
counts, independent of target CPU, memory use or locale provider cost.

| List | Unique keys | Original slices | Clang revised | GCC revised |
| --- | ---: | ---: | ---: | ---: |
| en-AU | 2398 | 154954 | 69429 | 69680 |
| en-GB | 2515 | 170042 | 76903 | 72660 |
| en-US | 2473 | 154846 | 67636 | 67737 |
| en-ZA | 978 | 17666 | 4969 | 4977 |

Both host runs made the same number of transliteration comparisons as
their controls. A one-range cache produced 96294 en-US slices with
Clang. Splitting 16 slots into two groups by range end reduced en-US
slices slightly but increased the four-list total. Keep a single
16-slot table. The input scanner test passed 262144 ordinal cases.

For the 367 profile migration, regenerate svxacorr.cxx through the
autocorrect function in input-demand251.py. desktop-objects251.py now
does this from the configured EditEngine source when unpacking the
archive. The original source overlay and object reproduced exactly.
Review the new object before updating its profile.sha256 entry. The
object is objects/overlay/1061/svxacorr.o, built with the captured
gbuild flags, -Os and -ffunction-sections. The linked control and
trial use the same object.

    90ccc5148f0d6f4d9f27921ce43a79cfba995a5a29a94307aa4b8e01ea0da629  prior/svxacorr.o
    fa14b00f21fc0dbcfdbe498a4e88cae8d4252be9477cc7e22f3ba5b53553c138  svxacorr.o

SPARC object text grew by 748 bytes, data fell by 52 and BSS was
unchanged. In sparc-sun-solaris2.7-objdump -dr, inspect the allocation
in the old hash insertion and the new list Insert. The delay slot of
the call to _Znwj requests 24 and 16 bytes respectively. The difference
for 2473 live entries would be 19784 requested bytes, excluding allocator
rounding, bucket storage and string storage. Verify actual costs in the
guest, including possible extra hashing when inserting entries.

For an independent control, prepare the new profile with
desktop-inputs251.py, keep the original adapter, entry, binding, pool
and visibility inputs and link with desktop_binary without class
members. Strip as in class-runtime251.sh. Check the adapter byte for
byte and use the resulting pair to refresh control.sha256. The regular
class-runtime251.sh rebuild passed both control checks and the code
attribution check. The two raw executables have SHA256

    4cf66574c82fb443a12cc0b521d14c671379860c3cc551788e05b1eeed0cd702  control/soffice.bin
    1647173d1adbb08201b019005f8025b0bd84a51b47e8861fabd38cd071b6b44b  trial/soffice.bin

The removed definitions are exactly four weak functions instantiated
for the old shortcut map. Check both regular and weak users in the
package before replacing the desktop. A partial removal, an extra
removal, a strong definition and injected strong and weak references
were each rejected. The original package had no references to them.

Prepare both plain program directories using the SS2 stage arguments
with desktop_name_order set to None and desktop_addresses, bound_layout,
support_index, service_bindings and desktop_lookups disabled for this
intermediate comparison. Use the prior names.order as the reference.

    python3 -IB desktop-names251.py rebind "$oldprogram" "$oldorder" \
        "$newprogram" "$work/rebound.order"

The replay verified the original hashes, checked the four missing
names, retained the new lookup prefix and ordered the remaining names
by the recorded sequence. The original and revised outputs changed
3437 and 3435 offsets respectively. Both passed the modeled lookup
checks. Use rebound.order as desktop/names.order for the complete
SS2 stage with every standard pass enabled.

The final 3226-file manifest SHA256 is
8b80654768636763e43a5fe7d439fd1bddd77beb0009a299d0fc5aa7d31cb888.
The source checks, UFS package inventory, 229 office images, 16 SDK
dependencies, six launcher paths, diagnostics and error returns passed.
The new addresses affected the executable and 60 shared objects.
There are 7893 service calls and 12027 writes in 48 clients. The
executable still has 157 private addresses and 1257 reordered chains.
Relocation targets touch 58 pages instead of 57. Raw executable text
grew by 976 bytes, the dynamic string table shrank by 1150 and the
overall executable shrank by 304. The class.link text digest matched
315ccaeab854aec6cf9138f0e76abd3ee9bfca01233fd0b5901d07e7534d41a3.

These are cross-build and host results. Compare the combined changes
since 377 at 16 MiB, with one application at a time. The normal suite
workload does not qualify user dictionaries, all transliteration
providers, repeated live correction or low-memory failure behavior.
Physical hardware remains untested.

### Integrated SS2 measurement after the AutoCorrect change (385)

Run the 377 procedure with 4384363fc and the 384 manifest. This was
one Solaris 2.5.1 QEMU SS2 session at 16 MiB, 8 planes and a 4194304
byte/s disk limit. Use separate setup and measurement overlays. The
initial emulator launch ended with a macOS signature error. On disk
verification and --version subsequently passed, although the extra
strict check objected to file metadata. The emulator was unchanged.
A five-minute setup timeout interrupted extraction after 2330 files.
Discard that overlay. The fresh 64 MiB setup allowed up to 1200 s for
extraction and 720 s for font preparation. Both the ISO and the halted
UFS disk passed the 3226-file inventory check. The font cache verified
5 directories and 43 fonts, including 13 bundled fonts. Exclude installation from the measurements.

Run report-suite251.sh against 377, compare-suite251.py --check-render,
check-preview-pixels251.py, check-launch-distance251.py,
launch-distance251.py and cpu-windows251.py. Both images had the same
16 MiB and disk settings. Use compare-cost251.py combine and metrics
over the per-editor groups including the gap before reopen. Reads and
writes cover the guest, swap reads are included, and the remaining
columns describe the office process. Peak RSS and peak heap extent
are in KiB. Each editor ran separately.

| Build or editor | Read MiB | Swap read MiB | Write MiB | CPU s | Major faults | RSS | Heap extent |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 377 | 1333.202 | 297.105 | 223.501 | 207.216 | 161580 | 9540 | 4480 |
| 384 | 1377.915 | 305.598 | 231.234 | 319.059 | 163759 | 9492 | 4360 |
| Calc | 497.615 | 104.738 | 81.604 | 230.409 | 59699 | 9428 | 3800 |
| Writer | 421.114 | 90.633 | 65.995 | 43.514 | 50526 | 9492 | 3568 |
| Draw | 459.186 | 110.227 | 83.635 | 45.136 | 53534 | 9400 | 4360 |

Interaction reads fell from 170.604 to 149.380 MiB, including a fall
from 41.723 to 33.758 MiB for swap. Startup added 52.841 MiB. Calc
open and reopen alone added 42.514 and 15.955 MiB. The six launches
reread 421.771 MiB from the installation versus 397.891 MiB
previously. This includes read-ahead. The distance check matched all
six sector counts and 9841 synthetic sequences. Peak heap extent fell
by 312 KiB for Calc and 120 KiB each for Writer and Draw. The peak RSS
changes were -112, +52 and -20 KiB respectively.

Calc accounted for 159.032 additional application CPU seconds. Writer
and Draw used 22.755 and 24.434 fewer seconds. The wall interval from
the Calc open-start marker to the last open sample rose from 115.29 to
325.76 seconds including harness waits. Host process CPU brackets for
that interval rose from 105.18–112.83 to 301.06–308.45 seconds. Across
the sessions the host QEMU CPU counters advanced by 1900.60 and
2350.65 seconds. Host swap-out counters advanced by 402028 and 461812
pages. Compare the same Calc workload in a different application
order under comparable host load before assigning the regression to
a particular change. Current measurements do not establish a speedup.

All 17 settled content probes and seven Draw preview comparisons
passed. Of 25 full frames, 17 matched exactly. Seven Writer differences
were 2 by 16 pixels and one Draw difference was 2 by 17 pixels.
Calc retained 21, its doubling formula and 42. Writer retained two
paragraphs and a page break. Draw retained the edit and all 24 pages.
The observed launch and paging costs remain excessive. Physical
hardware tests are pending.

### Host context for the six SS2 launch intervals (386)

Use the existing 16 MiB measurement archives with their own UFS
maps. The host monitor must have been active through each launch.
This change affects offline reporting only. It adds no guest probes.

    cd lo-replay/ss2-16
    python3 -IB check-cpu-windows251.py "$candidate" "$candidate_map"
    bash report-suite251.sh --host-context "$reference" "$reference_map" \
        "$candidate" "$candidate_map" "$new_report_directory"

Read reference-launches.log and candidate-launches.log alongside
comparison.log. For a single session use cpu-windows251.py with the
guest directory followed by --host-context and the UFS map. The usual
five-column output remains available without this option.

The launch interval includes automation waits up to the last marked
sample. The CPU brackets bound the QEMU process CPU change around the
two markers. Poll time measures the cost of collecting ps and vm_stat
on the Mac. The sample count, time span between first and last poll
starts, QEMU page-ins and system-wide host swap-out bytes cover only
polls wholly inside the markers, allowing 10 ms on each boundary.
Reject a gap exceeding ten seconds inside a launch, a change of host
page size, decreasing counters or missing boundary coverage. Swap-out
counters include unrelated Mac activity. Keep them separate from
guest swap reads. Poll time cannot calibrate emulated CPU time.

The 377 and 384 archives reproduced the existing launch output
byte for byte. The operation comparison was unchanged. Check the
boundaries, counter resets, gaps and units with the command above.

| Launch | 377 median poll ms | 384 median poll ms | 377 app CPU s | 384 app CPU s |
| --- | ---: | ---: | ---: | ---: |
| Calc open | 14.428 | 49.006 | 19.479 | 81.735 |
| Calc reopen | 14.952 | 51.964 | 29.014 | 78.748 |
| Writer open | 14.578 | 10.046 | 19.708 | 14.305 |
| Writer reopen | 11.888 | 8.554 | 21.957 | 14.728 |
| Draw open | 13.526 | 8.190 | 29.501 | 15.201 |
| Draw reopen | 9.095 | 8.391 | 20.594 | 16.328 |

During the first 384 Calc launch the complete polls saw zero Mac
swap-out bytes. The second saw 2363031552. Both had high poll costs.
Timing varied within the session. Repeat the same package and order
before attributing the CPU increase to an application change. These
are Solaris 2.5.1 QEMU results. Physical checks remain pending.

### Share the local UNO base lookup with desktop components (387)

The 381 heap trace still showed calls to typelib_typedescription_newMIInterface
through comphelper/source/misc/compbase.o. Relink libuno_cppu.so.3 with
uno-link251.inc and the shared 376 flags. Check the stripped file against
runtime/services/shared and the text against the 381 program before using
the full symbols. In heap-report251.py use the 365 trial.link, filter on
compbase.o and intersect each allocation stack with the newMIInterface
selector. Count each allocation once. The opening requests with both
frames still live at save were 48926 bytes each for Calc and Writer
and 67426 for Draw. These are inclusive historical observations at
64 MiB. A later caller may still need those types.

Both comphelper wrappers now call the existing exported
cppu::ImplHelper_queryNoXInterface for non-root requests. This shares
type entry initialization, direct matching and the registry base graph
with cppuhelper. XInterface identity and unanswered requests still
belong to the corresponding weak base. Invalid requests and provider
errors propagate. The source recipe checks the removed walk and both
call sites before writing the private desktop overlay.

Run the 320 test from the configured cross-builder.

    python3 -IB media251/check-query-bases251.py /tmp/check/workdir/UnoApiHeadersTarget /src/cppuhelper/source

The sanitizer run matched the three original walks on 2973900 pairs
of 1725 types, including 103 with multiple bases and 1229 inherited
hits. The registry adapter recorded 1724 reads. The test also covers
diamond inheritance, missing and cyclic bases, retries and concurrent
lookups. Separate adapters exercise both generated desktop wrappers
for root identity, a direct match, an absent interface, invalid type
and a throwing provider. They do not measure target memory or latency.

Follow 367 with the updated desktop-objects251.py and query-bases.py.
For profile migration compile comphelper/source/misc/compbase.cxx
using the captured gbuild command with -Os and -ffunction-sections.
The changed source uses -iquote for the original source directory.
Verify the old object first, then replace just that unit and update
its profile hash and the independent control link as in 384.

    8d425b859ff2b6ad919d5a3f0cfa9db2608abcbbb0bf370716e0d2e306641cd8  original/compbase.o
    bb2faa1587bbdb0bb6cbae4ebacd9669abf427c7ab63175f64887f5e04636852  changed/compbase.o
    43c11a62763f02311ec303550613e3c4ed7046f2303b2d9098989730a44c9a65  control/soffice.bin
    131122cc8acb3f7afe75bf4edc4af561cc2eed9dddf07751e62f3311f0759470  trial/soffice.bin

The two independent control links matched, including the adapter.
The linked trial text reported by SPARC size decreased by 1888 bytes
and BSS by 24 bytes relative to 384. Both raw pairs retained their
dynamic symbol names and multiplicities. Prepare the two plain program
directories as in 384, then use the exact-symbol refresh mode.

    python3 -IB desktop-names251.py refresh "$oldprogram" "$oldorder" "$newprogram" "$work/refreshed.order"

The prior and new orders each moved 3435 offsets. The original rebind
mode rejected this pair since the four AutoCorrect removals did not
occur again. Refresh rejected the new order used as the old control.
Use refreshed.order as desktop/names.order and run the full SS2 stage.
The 3226-file manifest SHA256 is
de94885a97a3438f2b462d196a2b077eefe7535fd9d4d3ce1d73b8821cb189a2.
Link addresses changed in the executable and 60 libraries. All 61
retained their dependency, definition, strong and weak reference sets.
The final executable matched all 75412 text spans in class.link.
The 229-image check, 16 SDK dependencies, six host launcher checks,
diagnostics, failure propagation and ISO inventory passed.

The 386 guest replay uses the 384 manifest. Compare this new package
in the next integrated guest batch. Neither target RAM savings nor a
paging improvement have been established. Physical tests are pending.

### Decode registry lists directly into UNO sequences (388)

The 381 traces show that each launch requests the standard metadata
for 243 filters and 185 types, expanding two records. On the installed
registry the 243 flag lists alone contain 974 names. Preserve the
selection order, provider rules and the existing demand boundary.
The parser now counts non-overlapping separators and allocates the
final sequence once. Parsing still uses the existing typed converters
and string sharing. Binary values allocate half the text length after
checking parity. A failed decode never installs the partial result.

Use the 380 packed source and object tree in the configured cross
builder. Set work to a new directory and media to lo-replay/media251.
The registry directories and group path list come from 353.

    bash "$media/config-node-build251.sh" "$packed" "$work/lists" sequences
    mkdir "$work/native"
    bash "$media/check-filter-discovery251.sh" "$work/lists" "$work/native" "$registry353" fields
    SST251_CHECK_DEFAULTS=1 SST251_CHECK_SEQUENCES=1 bash "$media/check-schema-branches251.sh" \
        "$work/lists" "$work/native" "$registry352" "$registry353" "$paths"
    python3 -B "$media/bench-filter-fields251.py" "$packed_native/test-discovery" "$registry353" \
        "$work/native/test-discovery" "$registry353"

Run the same branch and sequence checks against packed with its own
native objects. The sanitizer checks include the actual valueparser.cxx
in place of valueparser.o for direct access to multibyte separators.
The two branch reports matched exactly. Each ran 16384 separator cases,
all seven list types, scalar binary values and six invalid values. Both
traversals visited 261 paths. The second created no new properties.
The discovery test reused all 428 standard records, expanded all for
comparison and checked bad field indexes, overrides, missing providers,
retries and unrelated reads. Regenerating valueparser.cxx matched the
compiled source. Reapplication and four altered source inputs failed.

Ten alternating pairs on the native Linux build measured the following
discovery costs. The binaries used the same registry and sanitizers.

| Metric | Packed | Direct sequences |
| --- | ---: | ---: |
| Allocation requests | 6583 | 5563 |
| Growth in live bytes | 184348 | 184348 |
| Median CPU ms | 12.955 | 12.063 |
| CPU range ms | 10.733–15.030 | 10.460–14.246 |

This removes 1020 temporary requests. The CPU ranges overlap. The
results do not establish an improvement in SPARC CPU, RSS or paging.

The 31-unit SPARC control reproduced the packed library. Its size was
539704 bytes, compared with 539920 for the candidate. SPARC size on
valueparser.o reported 24112 to 22509 bytes of text and 2756 to 2948
bytes of data. BSS stayed at 136 bytes. As in 380, the gbuild source
identification probe reported missing Git metadata. The 109-unit
document-link251.py build completed. Use the procedure in 377 with
lists as the configuration input, the 371 verified filters, 141
buffers and 157 locale services. Compare all other document libraries
byte for byte. The rebuilt configuration control matched the independent
candidate. Only libconfigmgrlo.so changed across the four link variants.
Pin the verified shared and ordered concatenation in shared-unwind251.py
and replace the configuration library in inputs/libraries and all four
runtime/documents sets before staging the integrated SS2 tree.

Run the SS2 stage, launcher and ISO checks from 387. The 3226-file
manifest SHA256 is
1ea116d8d93424fd0b09108611b6c77953efe164b29c0084eeacf75164f96d28.
The checks covered 229 office images, 16 SDK dependencies, six host
launcher paths, diagnostics, failure propagation and the ISO inventory.
Compared with 387 only the configuration library changed. Its 170
definitions, 212 strong and eight weak imports and 18 dependencies
matched. The file went from 513652 to 507088 bytes. The text section
shrank by 1536 bytes. The gap between load segments went from 5379
to three bytes. Both images still span 125 pages at 4 KiB and 63
pages at 8 KiB. Guest and physical validation are pending.

### Same-package SS2 replay and host teardown (389)

Repeat 385 using the unchanged 384 manifest
8b80654768636763e43a5fe7d439fd1bddd77beb0009a299d0fc5aa7d31cb888.
Keep Calc, Writer, Draw order and separate overlays for 64 MiB setup
and 16 MiB measurement. The 386 replay used a fresh installation.
The ISO and halted UFS inventories matched all 3226 files. Solaris
2.5.1 reported 16 MiB and eight X planes for measurement with a
4194304 byte/s disk limit. This run predates the 387 and 388 builds.
Neither those changes nor physical hardware were measured.

Use the 386 report procedure with 377 and 384 as separate references.
The first host timing report rejected a decreasing QEMU CPU counter.
The last ps observation had zero CPU, RSS and page-ins 19.324 seconds
after draw-reopen-exit. The preceding live observation, 15.319 seconds
after exit, had 1981210 CPU ms and 121616 KiB RSS. Keep the raw log.
The reader reports and excludes one final zeroed process row only
when the previous live sample already started after the last exit
marker and its precision margin. Preserve clock, page size and host
swap counter checks. In-window resets, partial resets, repeated dead
rows and insufficient coverage fail. The cause of that last zero
observation cannot be determined from these fields alone.

Run check-cpu-windows251.py against all three archives. The original
377 and 384 report outputs matched byte for byte. Both operation
comparisons for 386 matched the files generated before the host
report rejected the last sample. All six CPU brackets used live rows.
The host counter advanced by 1980.300 seconds to the final live sample.
Do not include that figure in Solaris application CPU totals.

| Build or editor | Read MiB | Swap read MiB | Write MiB | CPU s | Major faults | Peak RSS KiB | Heap extent KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 377 | 1333.202 | 297.105 | 223.501 | 207.216 | 161580 | 9540 | 4480 |
| 384 | 1377.915 | 305.598 | 231.234 | 319.059 | 163759 | 9492 | 4360 |
| 386 replay of 384 | 1355.002 | 301.113 | 231.122 | 182.307 | 158815 | 9360 | 4360 |
| Calc | 471.526 | 102.535 | 78.918 | 64.158 | 56829 | 9360 | 3800 |
| Writer | 418.814 | 89.492 | 67.366 | 49.688 | 50292 | 9216 | 3576 |
| Draw | 464.661 | 109.086 | 84.838 | 68.461 | 51694 | 9284 | 4360 |

The three editor rows describe 386. Use the group definitions from
385. Disk counts cover the whole guest and include swap. Process
counters cover the office applications through the last sample.
A major fault reduction of 2765 relative to 377 includes 4035 fewer
shutdown faults. There were 1270 more active faults. Interaction reads
were 172.140 MiB versus 149.380 on 384 and 170.604 on 377. The apparent
interaction saving did not repeat. Startup and reopen read 901.238 MiB.

Calc open and reopen took 15.928 and 26.423 application CPU seconds
with median host polls of 14.388 and 15.251 ms. The prior CPU spike
did not repeat. First open still read 19.688 MiB more than 377, with
6.703 MiB from extra swap reads and 3.230 MiB from extra executable
reads. Calc reopen read 2.667 MiB less. The variation between identical
packages precludes a causal speedup claim. No change of launch order
was tested here.

The 31 phases and 280 file records agreed. The six launch sector
counts matched check-launch-distance251.py and 9841 synthetic sequences
matched enumeration. On shared-reads251.py the six launch phases read
544.354 MiB from the installation. Repeats totaled 403.933 MiB, of
which 323.365 MiB came from ranges repeated in all six, including
170.039 MiB in soffice.bin. Repeated code, lookup tables, read-only
constants and other bytes respectively accounted for 205.722, 85.500,
56.903 and 55.807 MiB. These counts include read-ahead.

All 17 settled document probes and seven preview checks passed.
Twenty of 25 frames matched exactly. Four Writer differences occupied
2 by 16 rectangles and one Draw selection difference occupied a
2 by 17 rectangle. Calc retained 21, the doubling formula and 42.
Writer retained both paragraphs and the page break. Draw retained
the edit and all 24 pages. The guest was halted and both temporary
overlays and the ISO were removed after verification.

### Separate RDF values and defer default graphs through save and reopen (390)

On the 386 run, libunordflo.so, librdf-lo.so.0, libraptor2-lo.so.0 and
libxslt.so.1 accounted for 8.141 MiB of reads in the marked workflows.
Opening and reopening accounted for 4.930 MiB and saving for 1.055 MiB.
These include read-ahead. The figures describe earlier traffic. They
do not predict net savings.

The upstream UNO component links the three ordinary node constructors
with the repository. Use the original object list for two SPARC links.
Keep the constructor and service names in the same order. Resolve the
node factories in libsstnodes.so without a dependency on the repository,
Redland, Raptor, Rasqal or XSLT. Preserve the existing query-demand pass
for the repository. Neither provider is an initial dependency.

From the configured cross environment, use an empty output location.

    python3 -B "$media/rdf-nodes251.py" "$inputs/runtime/nodes" "$inputs/runtime/standard/shared/libstdc++.so.6"
    python3 -IB "$media/rdf-demand251.py" /src/sfx2/source/doc/DocumentMetadataAccess.cxx DocumentMetadataAccess.cxx
    python3 -IB "$media/check-rdf-demand251.py" DocumentMetadataAccess.cxx
    python3 -IB "$media/check-rdf-default251.py" DocumentMetadataAccess.cxx "$inputs/base/libreoffice/program/services/services.rdb" "$reference/calc.ods" "$reference/writer.odt" "$inputs/base/strip-calc.ods" "$inputs/base/strip-writer.odt"

The 230864-byte control matched the prior shared link. The two stripped
images are 57452 and 188984 bytes. Their combined export and import sets
match the control. There is a disk footprint cost for separating them.

A manifest without custom statements can remain a document type and two
membership flags. For a pending graph, use the existing storage stream,
media type and exception handling to emit the standard RDF/XML statements.
On load, OInputCompStream exposes Size through XPropertySet. An earlier
diagnostic requiring XSeekable would miss normal package reads. Use only
sizes of the four default graphs and read one extra byte to require EOF.
An inconsistent length raises an I/O error. A same-length mismatch goes
to the repository via a complete SequenceInputStream. Other sizes and
unknown sizes go directly to the existing importer. Preserve membership
from the graph and add any missing content.xml or styles.xml found in
storage. Repository access and mutations materialize the pending graph.

On the host, ASan and UBSan covered 16 lifetime and failure cases. The
four graph encodings parsed to the expected statements. The content-only
encoding matched the two 386 saves and both installed reference documents.
All 2318 one-byte changes reached the simulated consumer unchanged. Short
and overlong streams failed. Non-candidate sizes and missing properties
left the input unread. Three invalid registry changes were rejected.

Use the 367 desktop procedure with the updated desktop-objects251.py.
For profile migration from 387 compile the overlay for
sfx2/source/doc/DocumentMetadataAccess with the captured gbuild command,
generated and source include directories, -Os and -ffunction-sections.
Replace objects/overlay/1546/DocumentMetadataAccess.o after comparing
the old overlay against the prior object. Follow 387 for the independent
desktop link and name order refresh. Use the prior stage recipe for the
unchanged 388 reference and the new recipe with runtime/nodes for the
candidate. The executable retained 17851 dynamic name entries and gained
3444 bytes of text. Data and BSS sizes stayed unchanged.

    89737188a58ffb0fda6057f575a7286d73ef1fb9073fa71320680a9eceed88ab  control/DocumentMetadataAccess.o
    e2e63a3116162a5b76833fa980cdd6b093a62b207495197bf5b80ed0fb6fe442  trial/DocumentMetadataAccess.o
    baa8ef2586e1c78d012065619ba349d131311c2aeafa13235eb0493c9b192458  control/soffice.bin
    df44fc7a2ea4f2fb3f204dfca4d96180ac21166f7fe8d4064a3547e70d3a5f6e  trial/soffice.bin

Run the complete SS2 stage, check-launch251.py and package-ufs251.py
as in 387. The manifest SHA256 is
5d28840140464e634f825feca23f17e48108fa96f97b251ca6c3d3df67ca144f.
The audit checked 230 office images and 16 SDK dependencies. In private
copies, remove each provider separately and redirect the nodes registry
entry to the repository. Each change failed the program audit. Restoring
all three passed. The six host launcher cases, diagnostics and failure
propagation passed. The ISO inventory matched all 3227 files.

Target checks remain pending. Compare the unused and first and repeat
repository paths, including RDFa, nonstandard graphs, changed stream
membership, provider failure, malformed input and interaction handling.
Record first-use latency, service and library activity, CPU, RSS and
paging separately from the host tests and physical hardware.

### Demand-driven Calc add-in help (391)

In the 381 diagnostic, allocations born during the first Calc formula
entry accounted for 465723 requested bytes still live at save. Direct
call sites included ScFunctionList and ScUnoAddInCollection::ReadFromAddIn.
The total also includes unrelated editor data and allocator chunks.
No share of it is credited as savings here.

Use the three bundled Analysis, DateFunctions and PricingFunctions
implementations with an en-US UI. On this path discovery already leaves
the provider in that same locale. Preserve the existing localized lookup
for other locales and third-party add-ins. Discovery still loads the
providers and method information. Keep the caller position, optional
arguments, argument types, names used by the compiler and help IDs.
Defer function descriptions, display argument names and argument help.
Use the existing visible descriptor accessors and initialize names before
direct cell insertion. No external cache or new lifetime for UNO references.

The old builder cleared the assigned unique function ID before populating
each UNO descriptor. Preserve that ID across Clear and use the original
slot numbering, including rejected methods and the preceding legacy list.
Check the name and arity before requesting text. Preserve the upstream
per-field UNO exception handling. Publish all text together after success.

Start with the 256 fixed directory and module command capture from 57.
Use fresh output paths. The source tree used by the generator is the
configured SPARC tree. The descriptor comparison uses the original
addincol.cxx in its first directory.

    python3 -IB "$media/calc-addin-build251.py" "$modules" "$details/fixed" "$work"
    python3 -IB "$media/check-calc-addin-users251.py" "$work/trial" "$compare"
    python3 -IB "$media/check-calc-addin-text251.py" /src/sc/source/core/tool "$work/trial"
    python3 -IB "$media/check-calc-function-text251.py" /src/sc/source/core/data/funcdesc.cxx "$work/trial/funcdesc.cxx"

The three control objects matched byte for byte. A SPARC probe with
arrays sized by sizeof and alignof reported 76 bytes and four-byte
alignment for ScUnoAddInFuncData with either header. The isolated
include probe warned about undefined inline Any methods. The actual
three trial units compiled without warnings. All nine other direct users
of the private header gave identical objects with the configured gbuild
commands. Dependency files confirmed which header was used. The source
version probe reported missing Git metadata as in 388.

Host ASan and UBSan compared extracted discovery, descriptor and help
code with mock services in 516 cases. The original Clear lost the ID and
the new builder retained it. Deferred discovery made zero help calls.
First use made one plus twice the visible argument count. Repeat use
made no further calls. Cases covered hidden caller positions, variable
arguments, both name choices, empty translations, service exceptions,
absent providers and retry after allocation failure. The 256 test needed
the new dispatch boundary in its stand-in. Both versions passed its 99
built-in comparisons and missing resource check.

Follow 382 with its final Calc object list and section order. Substitute
the addincol, funcdesc and cellsh1 paths in both files for each link.
Both stripped controls matched. The raw and visible trial links retained
all dynamic symbol contracts and dependencies. Repeat the lookup passes
and replace just the raw, visible and placed Calc inputs as in 382.

    39ce67228f20e441039ec1524154b3c48e340daced0636014e8ff7ad5dc00ba3  raw/libsclo.so
    49a16e07c26a868eb45104cb0435b4b739bac6b15b0fddda071f6cdf7eebdcd4  visible/libsclo.so
    8e50aa497d1e32a00c9f24acbcc59c8d11f4a401f2617db258e459c255d770af  placed/libsclo.so

After the 390 stage, launcher and ISO procedure, the 3227-file manifest
SHA256 is 3a91d8a1fb281a839f311e1bec5accd4c6a8486c0a24771ab72242da490ce8d3.
Only libsclo.so changed, from 16961356 to 16962052 bytes. The 230-image
and 16-dependency audit, six launcher cases, diagnostics and propagation
checks passed. The next combined guest run needs arithmetic, add-in
calculation, first and repeat help, recent entries, the function dialog,
save, reopen and resource measurements. No target savings or physical
qualification are established here.

### Combined SS2 measurement of 387 through 391 (392)

Repeat 385 and 389 with the 391 manifest. The private ISO and the
halted UFS installation matched all 3227 files. The 64 MiB setup
verified five font directories and 43 fonts, including 13 bundled fonts.
The separate QEMU SPARCstation 2 ran Solaris 2.5.1 with 16 MiB,
eight X planes, CDE and a 4194304 byte/s virtual disk limit. Use the
unchanged order of Calc, Writer and Draw, one process at a time.

Run report-suite251.sh --host-context with 386 as the reference, then
compare-suite251.py --check-render, check-preview-pixels251.py,
check-launch-distance251.py, launch-distance251.py, check-cpu-windows251.py,
shared-reads251.py, check-service-startup251.py, menu-use251.py and
discovery-use251.py. The 31 phases and 281 file records agreed.
The six launch sector totals matched the separate distance check.
The six processes each indexed 428 filter and type entries and expanded two.

Use compare-cost251.py combine and metrics for all marked operations,
including the interval before reopen. Disk counts cover the guest and
include swap reads. CPU, major faults and peak samples cover the office
process. RSS and heap extent use KiB. The editor rows describe run 392.

| Run | Read MiB | Swap read MiB | Write MiB | CPU s | Major faults | Peak RSS | Heap extent |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 386 | 1355.002 | 301.113 | 231.122 | 182.307 | 158815 | 9360 | 4360 |
| 392 | 1301.141 | 284.781 | 216.066 | 106.392 | 156255 | 9756 | 4248 |
| Calc | 440.833 | 94.203 | 73.169 | 33.327 | 52901 | 9460 | 3632 |
| Writer | 414.790 | 88.312 | 64.452 | 33.512 | 49816 | 9756 | 3480 |
| Draw | 445.518 | 102.266 | 78.445 | 39.553 | 53538 | 9152 | 4248 |

The active phases had 4276 fewer major faults and shutdown had 1716
more. Draw had 1844 more across its entire workload. Writer reopen
set the high RSS mark. The six host launch windows ranged from 116.62
to 176.85 seconds, including automation and settling. Host median
polls ranged from 7.048 to 7.366 ms. The earlier 386 range was 8.504
to 21.176 ms. Host conditions and the variation seen in 389 prevent
attributing the CPU difference to these changes.

Startup and reopen still read 880.062 MiB. Interaction read 165.226 MiB
and saving read 89.677 MiB. The six launches read 536.473 MiB within
the installation, including 397.523 MiB of repeats. Ranges repeatedly
read in all six contributed 319.087 MiB, including 166.457 MiB from
soffice.bin. All figures include filesystem read-ahead.

For the marked operations sum the editor columns of files.tsv for
libunordflo.so, librdf-lo.so.0, libraptor2-lo.so.0, librasqal-lo.so.3
and libxslt.so.1. Calc went from 4.209 MiB to zero and read 0.219 MiB
from libsstnodes.so. Writer went from 3.932 to 2.721 MiB and read
0.484 MiB from libsstnodes.so. Writer already touched the repository
libraries during open. Draw had zero reads attributed to these files.
These are disk observations. Cached mappings and actual service
creation require separate evidence. The simple Calc session still
read 1.027 MiB from the Analysis, Date and Pricing libraries and
1.016 MiB from the introspection and reflection libraries.

All 17 document probes and seven Draw preview strips passed. Twenty
of 25 frames matched exactly. Five Writer differences occupied 2 by
16 caret rectangles. Calc preserved 21, the doubling formula and 42.
Writer kept both paragraphs across the page break. Draw kept the edited
label and 24 pages. The first matching Page Down and return captures
in seconds were 2.035 and 1.526 in Calc, 0.516 and 0.517 in Writer,
1.019 and 0.517 in Draw. The polling interval was about half a second.
Both guests stopped and the two private disks and ISO were removed.
Specialized first use, missing providers and physical SPARC qualification
remain open. Paging remains substantial at 16 MiB.

### Calc add-in discovery and default metadata queries (393)

The en-US Calc catalog uses the bundled Analysis, DateFunctions and
PricingFunctions implementation names reported by the enumerated
component factories. Keep the factory that won discovery. Preserve
the existing path for dynamic add-ins and other locales. The build
reads component declarations, provider headers, resource names and
IDL. MULTINOMIAL, GCD, LCM and IMSUM group parameters in their help.
The callable signature comes from IDL, including the hidden caller.

The table preserves gaps for non-formula methods in the introspection
order. Compatibility name requests use the provider source tables.
A request for help or calculation creates the selected provider and
obtains its methods. Verify identity, method count, name, supported
return type, argument modes, types and caller position before using
a method. A failed calculation lookup returns no callable function.
The shared references belong to the records in the collection.

Repeat the 391 commands with fresh paths. calc-addin-build251.py runs
check-calc-catalog251.py against the comprehensive headers generated
by cppumaker, component declarations and the formula map. The check
matched 113 methods including four pricing functions outside the map.
In private copies, changing a method name, display label, slot start
or argument type was rejected. The prior 516 descriptor comparisons
and 99 built-in comparisons passed. The descriptor mocks exercise the
help path with an already supplied provider. They do not run UNO.
The new private record holds a shared provider pointer and indexes.
Compile the affected units together. All nine other header consumers
matched their controls. Both control links reproduced 382 byte for byte.
Trial dependencies and public symbol contracts matched both controls.

Writer checks for paragraph metadata of type urn:bails in edfcol.cxx.
A pending default document can contain only content.xml and styles.xml
as typed parts. getMetadataGraphsWithType now returns an empty sequence
when the requested type has no corresponding member. Validate the type
first and recheck pending state after calling XURI. Matching types,
published graphs, repository access and modifications retain the
existing paths. This changes no paragraph validation or signature rules.

Use the 390 metadata commands with the 390 DocumentMetadataAccess.cxx
as the control. Repeat the 387 desktop refresh and the 391 Calc placement
on separate copies of the 391 inputs, then stage the combined package.
The former query initialized the repository on a negative lookup.
The new test passed 16 graph cases, 16 type and membership combinations,
a throwing URI, reentrancy and replacement by a populated graph. The
codec checks covered four graphs, 2318 mutations, length boundaries
and six saved documents including the 392 Writer and Calc files.
SPARC text in the object grew by 284 bytes. The final desktop matched
all 75416 text spans of trial/class.link.

    a6a33451ce428b4c89d1e54a2a4949a759453453a2bb3ad8e98ca4dedcb3bc31  trial/DocumentMetadataAccess.o
    7948eef890ae3683cbe63f461a62b54400dbfee5a6e84b46a25d2c75f56b20a4  trial/soffice.bin
    b67598f32c8acc47b9d927145973b04a51c841d2038b0a545d99a4af37a5f792  raw/libsclo.so
    b47cdd586dc692eb8e66304d0fbf42b6aec64320114fb1c22199a6f03c2d3244  visible/libsclo.so
    bbd8b02e029063db89682954efa78ceb4ba910b8c43ba78a18f830f8d6705c28  placed/libsclo.so

The 3227-file manifest is
431ec7b8b5b8c9b2ab51cd0458c1d6a32e98b8c63c4b4e99f2c6ee56069152c5.
The 230-image and 16-dependency audit, launcher and ISO checks passed.
Sixty files changed after placement and binding. Only libsclo.so
changed length, increasing by 25056 bytes.

For the dedicated Calc development session use a fresh 64 MiB overlay
with the standard 4 MiB/s cap and UFS trace. From the private SS2 driver
directory use the normal CDE terminal preparation. Set MEDIA251 to the
matching media251 directory. Use a fresh results directory and leave
SST251_NAV_REFERENCE unset because the sheet contains six extra cells.

    SST251_CHECK_DEPTH=1 SST251_CURVE_RAM=64 SST251_PHASE_MARKS=1 \
        SST251_ADDIN_PROBE=1 SST251_ADDIN_UFS="$map" \
        bash paired-ufs251.sh "$vm" calc "$vm/results"
    python3 check-addins251.py "$vm" "$map"

The extra phases separate the request for argument help, first result
and second result. Compare the stored expressions and values, reopened
cells and per-phase UFS reads. The intervals include driver sleeps and
settling. The ordinary three-editor qualification keeps its original
checkpoints and visual navigation reference.

The 64 MiB QEMU SS2 ran Solaris 2.5.1, CDE and eight-plane X.
The halted installation matched all 3227 files. Opening the blank
sheet, entering 21 and evaluating A1*2 produced no disk reads attributed
to the three providers, introspection or reflection. The separate hint
frames showed arguments for DEC2HEX, ROT13 and OPT_PROB_HIT. Each hint
read only the requested provider among the three. The table uses KiB
except for CPU milliseconds and application major faults. Total reads
cover the whole guest and include swap.

| Phase | RSS | Heap extent | CPU ms | Major faults | Reads | Swap reads | Selected provider | Introspection and reflection |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Analysis help | 28380 | 3264 | 1162 | 92 | 824 | 8 | 228 | 314 |
| Analysis first | 28616 | 3376 | 664 | 49 | 497 | 4 | 12 | 4 |
| Analysis repeat | 28600 | 3424 | 1518 | 2 | 20 | 4 | 0 | 0 |
| Date help | 28612 | 3464 | 862 | 6 | 309 | 152 | 60 | 0 |
| Date first | 28640 | 3488 | 529 | 7 | 56 | 0 | 0 | 0 |
| Date repeat | 28728 | 3536 | 1230 | 6 | 44 | 4 | 0 | 0 |
| Pricing help | 28900 | 3632 | 1760 | 35 | 350 | 8 | 86 | 0 |
| Pricing first | 28992 | 3720 | 1320 | 3 | 16 | 4 | 0 | 0 |
| Pricing repeat | 29016 | 3776 | 2934 | 2 | 8 | 0 | 0 | 0 |

First calculation continued the formula after the hint. Repeat included
entry of the entire expression. CPU intervals therefore cover different
amounts of typing. The saved ODS passed ZIP checks and preserved all six
expressions with FF, FE, SS, SR, 1 and 0. All eight cell images matched
across save and reopen. The two private guest overlays and ISO were
removed after shutdown and verification.

This is an on-demand disk access check at 64 MiB. It does not establish
mapping or service lifetimes, savings at 16 MiB or hardware performance.
The Writer change still needs a guest comparison. Missing-provider
handling in the guest, the function dialog, recent functions, signed
documents and custom metadata still require runtime checks.

### Reuse registered names and identical filter flag lists (394)

All six launches in 392 requested the four filter fields and six type
fields for discovery. The first value in each projection is a Type
or PreferredFilter string. Search for its spelling in the opposite
set's already published directory. Copy the OUString reference only
when all ASCII bytes match. An absent, overlong or non-ASCII name
uses the existing string decoder. Never invoke a loader, resolve a
reference, clone a default or retain an iterator for this operation.
Neither the target's presence nor its layer changes the field value.

For Flags, match the complete space-separated byte sequence against
one of 32 slots. Each slot holds a copy-on-write UNO sequence, with
no reference to the input file. Allocate the table on the first
eligible flag request. Borrow and return it with the record parser's
existing exclusive text storage. Empty, non-printable, non-ASCII and
longer than 128 byte fields still use the original list parser.
Indexed bounds, schema, layer and finalized checks precede both paths.

Use the 388 lists build as control. In the configured cross-builder
use the two 353 registries and the same 261 paths as in 388.

    bash "$media/config-node-build251.sh" "$lists" "$work/trial" discovery-keys
    mkdir "$work/native"
    bash "$media/check-filter-discovery251.sh" "$work/trial" "$work/native" "$registry353" fields
    SST251_CHECK_KEYS=1 SST251_CHECK_SEQUENCES=1 SST251_CHECK_DEFAULTS=1 \
        bash "$media/check-schema-branches251.sh" "$work/trial" "$work/native" "$registry352" "$registry353" "$paths"
    python3 -IB "$media/bench-filter-fields251.py" "$native388/test-discovery" "$registry353" "$work/native/test-discovery" "$registry353"
    python3 -IB "$media/bench-discovery-keys251.py" "$lists" "$work/trial" "$registry353" "$work/bench"
    python3 -IB "$media/check-member-directory251.py" "$work/trial/configmgr/source"

The sanitizer checks exercised 256 key lifetimes including removal,
missing and pending branches, 4096 flag lists including collisions
and caller edits, 16384 separator cases and 50000 directory operations.
The registry tests passed both traversals, all 428 indexed projections
and their full expansions, override and missing-provider checks, bad
indexes, mutation and retries. All 70 headers and sources matched
independent regeneration. The same registry was used for both sides.

| Native Linux discovery metric | 388 | 394 |
| --- | ---: | ---: |
| Allocation requests | 5563 | 4989 |
| Initial allocated bytes | 565336 | 565384 |
| Live bytes after scan and repeat | 749684 | 722558 |
| Growth during scan | 184348 | 157174 |
| After full expansion | 1044992 | 1017918 |
| Sanitized CPU ms, median of 10 | 6.1345 | 6.714 |
| Uninstrumented CPU ms, median of 20 | 1.302 | 1.3435 |

The name change alone measured 5157 requests and 163382 bytes of
growth. Both changes together saved 27126 live bytes after discovery,
including 48 more bytes at entry. Allocation measurements include
the harness and its saved rows. The additional -Os timing builds use
the same source scan and copies without allocation hooks. Compare
the serialized names, UNO types, values, order and list boundaries
after timing. Each of 40 scans matched all 135858 bytes. CPU ranges
were 1.261 to 1.430 and 1.304 to 1.381 ms. No CPU gain is claimed.

Repeat the 388 document-link251.py procedure using trial for configmgr.
The 31-unit control matched the prior 539920 byte library. The
candidate measured 539696 bytes. The configured gbuild identification
probe reported the absent Git metadata in the source export. The
109-unit build completed and its control matched the candidate.
Only the configuration library changed in the four document sets.
The shared and ordered pair digest is
5aaea52d1ff5a6808f8db74545a7b59a31ad019096cf32bde89e28037fdf19b7.

With the 393 inputs, repeat the 388 library substitution, SS2 staging,
launcher and ISO checks. All 3227 files verified. The manifest SHA256 is
d48890bc7840822ce7d3e428fa3aade47b8f331109eaa6d772d446e3e975f27d.
The 230-image, 16-dependency audit and six launcher cases including
separate diagnostics and error propagation passed. Only libconfigmgrlo.so
changed. Its 170 definitions, 212 strong imports, eight weak imports
and 18 dependencies matched. The installed file grew from 507088 to
513656 bytes including alignment. Text grew by 2672 bytes. Load
segments cover 126 instead of 125 pages at 4 KiB and still cover 63
at 8 KiB. The host timing and live-byte changes are not measurements
of SPARC RSS, CPU or paging. The next combined guest workload must
measure that tradeoff along with the changes in 393.

### Fixed SS2 class references and desktop names (395)

Use the full ss2 stage with the unchanged 394 inputs and SDK paths.
Keep the complete 394 installation as control. Run the launcher, ISO
and source checks from 394 and compare both stages before booting.

    python3 -IB "$media/stage-integrated251.py" ss2 "$inputs394" "$candidate" "$dt" "$openwin" "$sdk"
    python3 -IB "$media/check-shared-classes251.py" "$control394" "$candidate" "$dt" "$openwin" "$sdk"

The final pass applies to the fixed executable and private clients
which already require it. It assumes the ordinary executable-first
lookup scope. See [Solaris runtime interposition](https://docs.oracle.com/cd/E19120-01/open.solaris/819-0690/6n33n7f7v/index.html).
This rule needs runtime verification on the target release. Never
install these libraries separately or mix executables between builds.

Require unversioned default-visible weak class definitions of the
same size, check object sections and label bytes and exclude ambiguous
definitions, runtime type machinery, external providers and standalone
tools. Retain unresolved imports, calls and offset references. Bind
only validated zero-addend pointers. Group desktop symbol names by
the remaining startup and call probes of the three staged editors.
Preserve symbol indexes and pinned dependency and version names.

The audit walks the executable's SysV hash chains independently for
each removed relocation. It checks all surviving relocations, restores
string offsets and the pool, reverses pointer and header changes and
requires the original bytes. Check corrupt pointers, strong or protected
definitions and symbolic lookup scope in private copies.

All 3227 files verified. Manifest SHA256 is
f4e654b1538b8ab83abbde029e6b9303328e32eff66d4941faf51b47a20dfed6.
The 230-image and 16-dependency audit, six launcher cases, diagnostics,
failure propagation, ISO verification and source checks passed. Across
52 images the audit verified 1174 class name pointers, 2291 type
information pointers and 483 virtual table pointers. The sum of
per-image eager name counts fell by 2894. These totals include
optional clients that may never be loaded in an ordinary session.

| Image | Eager names before | After | Loader writes removed | Writable target pages before and after |
| --- | ---: | ---: | ---: | ---: |
| Desktop | 590 | 348 | 242 | 56 |
| Writer | 1072 | 617 | 630 | 112 |
| Calc | 797 | 483 | 407 | 94 |
| Draw | 611 | 345 | 387 | 75 |

Use the combined desktop and editor lookup model with both search
orders, 4 and 8 KiB pages and seven cache capacities from 8 to 4096
pages. Include eager requests alone, eager plus remaining calls and
eager plus the full call table. Binding alone increased modeled
misses in four comparisons. With desktop names regrouped, all 252
comparisons had fewer misses than 394. At 4 KiB with the desktop
searched first, distinct pages in the eager lookup stream fell from
119 to 90 for Writer, 112 to 87 for Calc and 104 to 77 for Draw.
This model covers lookup tables only. It does not measure guest disk
traffic, RSS, CPU or physical SPARC performance. Repeat 392 with
the combined 393 through 395 package for a guest comparison.

### Consolidate exception handling across the registry readers and UNO helper (396)

The ordinary 392 UFS workload recorded 31692 KiB for the component
helper and 5628 KiB for the IDL reader. It attributed no reads to
the bootstrap library, legacy reader or source reader. Retain all
features and their existing load boundaries. Use the same shared
exception runtime as the desktop, service and document clients.

In the configured cross-builder, use the 344 trial directory for the
reader and the 362 ordered helper directory containing split, order.ld
and api.o. Use the matching standard shared runtime from the SS2 inputs.
Keep the same overlay header when compiling optional readers so provider
destructors remain visible across library boundaries.

    bash "$media/registry-unwind251.sh" "$standard/shared" "$reader" "$helper" "$work"
    for mode in control unwind shared; do
        mkdir -p "$inputs/runtime/registry/$mode"
        cp "$work/$mode"/lib*.so* "$inputs/runtime/registry/$mode/"
    done

Use these inputs with the full ss2 stage and run the 395 launcher,
ISO and source checks. The registry group uses the same integrity
checks as service-unwind251.sh. Compare the control to the exact
staged input, compare the unwinder variant to the control's interface,
then compare normalized frame tables before and after moving them to
read-only storage. The installed helper must retain its 638 definitions
and 16 dependencies. The ordinary dependency graph must exclude the
source and legacy providers, including the old store and registry.

The provider and interface-bases recipes now source registry-link251.inc
directly. Rerunning registry-providers251.sh with the 344 control object
list matched both original reader and helper, and the three other
controls. Rerunning interface-bases-build251.sh matched the 344 control
and trial pairs. All 15 registry links reproduced with regenerated
reader objects. Changing symbol visibility, frame count, lookup address
or frame contents in each of the five shared libraries caused rejection.

| Installed library | Bytes removed |
| --- | ---: |
| libuno_cppuhelpergcc3.so.3 | 28112 |
| libunoidllo.so | 29068 |
| libbootstraplo.so | 30128 |
| libsstlegacy.so | 28632 |
| libsstidl.so | 32892 |

The five libraries lost 130140 bytes of duplicate text. The frame
comparison covered 3739 records and reduced writable segment sizes
by 91836 bytes. Installed files shrank by 148832 bytes in total.
These counts overlap. The 3227-file package changed only these five
libraries relative to 395. The 230-image and 16-dependency audit,
six launcher cases, diagnostics, failure propagation, source and
ISO checks passed. Manifest SHA256 is
e048bd711b0bd9292c33199a47226871a884dc4ef4cda0e100c6bbacafc063d7.

No guest memory or latency saving is inferred. Repeat the integrated
workload and check UNO exceptions, invalid registry types, first and
repeat use of optional readers and missing-provider errors separately.
Physical hardware qualification remains pending.

### Compact the UNO type directory and FIFO cache (397)

Use the full libuno_cppu.so.3 link from the 387 attribution procedure
with the 381 heap report. Match its text against the instrumented
installation before using symbols. Sum live requests in sites.tsv across
cohorts for caller_site libuno_cppu.so.3+100c4 and +10174. The matched
SPARC instructions are in the name-to-reference hash table insertion
path. The first site allocates 16-byte nodes and the second allocates
the bucket vector. These observations predate 395 and 396.

| Editor | Open nodes | Open bytes | Save nodes | Save bytes | Reopen nodes | Reopen bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Calc | 1101 | 22052 | 1533 | 33956 | 1516 | 33684 |
| Writer | 1151 | 27844 | 1227 | 29060 | 1197 | 28580 |
| Draw | 1201 | 28644 | 1265 | 29668 | 1229 | 29092 |

Use the same type names, locking and atomic acquisition rules. Store
a pointer and cached hash in each slot and close gaps on removal.
Only the currently published pointer may remove its entry. This allows
replacement of a reference awaiting final destruction under the same
name. Snapshot the remaining references before releasing static types.
The cache keeps the same 256 acquired descriptions in FIFO order.

A fresh table with any of these node counts would occupy 2048 slots
or 16384 bytes on SPARC. The next growth is at 1537 entries. A prior
higher population could leave that larger table allocated. The figures
exclude transient overlap during growth, allocator overhead, cache nodes
and the type descriptions. Do not book this projection as a RAM saving.

In the configured gbuild tree collect the C++ type names. On the host
use the resulting names file with the test in media251.

    cd /tmp/check/workdir/UnoApiHeadersTarget
    find udkapi/normal offapi/normal -name '*.hdl' -print |
        sed -e 's@^[^/]*/normal/@@' -e 's@/@.@g' -e 's/\.hdl$//' | LC_ALL=C sort -u > "$names"
    clang++ -std=c++17 -O1 -fsanitize=address,undefined -fno-sanitize-recover=all \
        "$media/check-type-directory251.cxx" -o "$work/check"
    "$work/check" < "$names"

The host adapter uses the length-seeded RTL hash and zero-terminated
UTF-16 comparisons. All 2962 names were found. The first pointer-only
version made 6985 string comparisons on hits and 18811 on the paired
misses. Mixing the hash before indexing and retaining it in the slot
reduced those counts to 2962 and zero. A separate test compared 120000
changes against a standard map and repeated 10000 changes with forced
hash collisions. Draining and refilling the index, replacement with
late removal, 5000 FIFO additions and reentrant release passed under
both sanitizers. This fixture does not exercise concurrent UNO calls.

Repeat the 376 service-unwind251.sh build. In addition to the three
usual directories, copy baseline/libuno_cppu.so.3 to the matching
runtime/services/baseline directory. Keep the original base tree.
The stage checks the original gbuild link against it before accepting
the new directory in the three service variants. The dry-run build
identification probe reported absent Git metadata in the exported
source. The requested command was recovered and the control matched
the original object. The existing ICU warning about icudt78_dat was
unchanged. Both builds reproduced all 33 service binaries.

    6645e709581add4a218c220093b3282c6e5d20358cbcc8459a4855652ddc25ef  types/control.o
    1b60a474be4453df9c9ac245f20ec31bd6dce0dfa0466f28e87e33578c2b3e13  types/directory.o

Only libuno_cppu.so.3 changed from 396. It retained 121 definitions
and 13 dependencies and removed the list unlink import. The shared
library went from 196976 to 196084 bytes, text fell by 540 bytes and
BSS grew by 1008 bytes with the inline FIFO. The 3227-file inventory,
230-image and 16-dependency checks, six launcher cases, diagnostics,
failure propagation and ISO checks passed. Manifest SHA256 is
e650129a3fcdce1d6dc47d0eeb4de3b86d64984936cfb8a7e4723b3678b9540d.

Compare type registration, editing, saving, reopening and process
shutdown on the next integrated guest. Target CPU, heap, paging and
physical SPARC behavior remain unmeasured for this change.

### Combined SS2 measurement of 393 through 395 (398)

Repeat the 392 workload with the 395 manifest. The 396 and 397 changes
are outside this comparison. Verify the 3227 files in the ISO and the
halted installation and the five font caches with 43 fonts. Use a
separate 16 MiB QEMU SPARCstation 2 for all measurements, Solaris 2.5.1,
CDE, eight X planes and a disk limit of 4194304 bytes/s. Run Calc,
Writer and Draw one at a time.

Run the 392 comparison and rendering commands against 392. Use these
additional checks with the standard unsigned documents. Supply the
installation directory containing libreoffice, the installer logs,
the measured guest directory and the corresponding UFS sector map.

    python3 -IB check-addins251.py --ordinary "$vm" "$ufs"
    python3 -IB check-service-startup251.py --check-deferred "$tree" "$setup" "$vm" "$ufs"

The first check verifies the Calc profile, saved values and formula,
the save and reopen cell images and the absence of provider reads.
Without --ordinary the separate 64 MiB first-use workload from 393
still gives the same report. The second check requires all 18 optional
libraries in both the package and the installed map. It rejects reads
during any measured phase, including the interval before reopening.
The default report for 392 remains byte-identical. Both new checks
reject 392. Its Calc add-ins, introspection and reflection accounted
for 2142208 bytes and the Writer metadata group for 2852864 bytes.
In 395 all five groups recorded zero bytes, including the legacy
registry providers, database and signing libraries. These are reads
attributed by sector, not evidence of service or mapping lifetimes.

The reports agreed on 31 phases and 271 file records. All six launch
sector counts matched the distance check. Each launch indexed 428
filters and types and expanded two. Use compare-cost251.py as in 392,
including the interval before reopen. The guest read total includes
swap. CPU, major faults and sampled peaks describe the office process.
Peak RSS and heap extent use KiB. The editor rows are from 395.
The 377 row gives an earlier reference before 378 and 379.

| Run | Read MiB | Swap read MiB | Write MiB | CPU s | Major faults | Peak RSS | Heap extent |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 377 | 1333.202 | 297.105 | 223.501 | 207.216 | 161580 | 9540 | 4480 |
| 392 | 1301.141 | 284.781 | 216.066 | 106.392 | 156255 | 9756 | 4248 |
| 395 | 1256.744 | 273.734 | 210.329 | 102.064 | 149555 | 9640 | 4224 |
| Calc | 422.473 | 88.340 | 69.566 | 32.470 | 50009 | 9416 | 3392 |
| Writer | 397.260 | 84.082 | 61.851 | 32.358 | 47174 | 9324 | 3424 |
| Draw | 437.012 | 101.312 | 78.912 | 37.236 | 52372 | 9640 | 4224 |

Compared with 392, launch reads fell from 880.062 to 851.455 MiB.
Interaction used 158.818 MiB and saving used 85.292 MiB. Draw used
488 KiB more peak RSS and wrote 0.467 MiB more than in 392. The host
launch windows included waits and ranged from 120.67 to 165.03 s.
Host timing varied across runs. Avoid attributing speed changes to
individual patches or predicting hardware times from these intervals.

The six launches read 518.061 MiB within the installation. Repeats
within each launch fell from 397.523 to 380.884 MiB in aggregate.
Repeated code reads accounted for 195.675 MiB and lookup tables
77.614 MiB. Sectors reread in every launch contributed 305.713 MiB,
including 159.133 MiB from soffice.bin. This includes read-ahead.
Heavy paging remains at 16 MiB.

All 17 content probes and seven Draw preview strips matched both
392 and 377. Against 392, 21 of 25 frames matched exactly. The three
Writer differences were 2 by 16 pixels and the Draw selection difference
was 2 by 17 pixels, at the text carets. The saved files retained the
doubling formula and 42, two paragraphs over two pages and the edited
label in a 24-page drawing. First observed Page Down and return frames
in seconds were 2.041 and 1.532 in Calc, 0.510 and 0.518 in Writer
and 1.027 and 0.517 in Draw with roughly half-second polling.
Both QEMU guests stopped. The two test disks and ISO were removed.
Missing-provider behavior in the guest, specialized documents and
physical SPARC performance still need verification.

### Bound the indexed command cache and list storage (399)

In the 381 allocation trace the 44-byte command map site retained 487,
556 and 407 nodes at Calc, Writer and Draw open, respectively. Counts
were unchanged at the save and reopen samples. This excludes the map
buckets and referenced strings. Treat this as historical evidence.

Rebuild the 318 catalogs using command-index-build251.sh or generate
the overlay with the 367 desktop procedure. command-index251.py now
reads uicommanddescription.cxx from the configured source directly.
The packaged command-table251.inc must match the output of
command-table251.py on the installed registry. The generated index
matched the 318 data byte for byte.

Under the command access mutex, indexed name tests can use keys alone.
Each immutable catalog keeps 16 recent property sequences. A miss
constructs the sequence before replacing the previous slot. Callers
hold their own UNO references. An image request builds the requested
sequence in final storage. Only rotation and mirroring include generic
URLs. The mutable configuration path still uses its provider, listeners
and map. The indexed path no longer asks for that provider.

Repeat the 318 sanitizer command with the updated check-command-index251.cxx
and header. All 2231 entries, eight selection masks with and without
generic entries, repeated lookups, collisions, caller retention,
exception and retry passed. The Draw duplicate retains its first value.

For migration from 393 compile command-index251.cxx with the native
command-index flags from desktop-objects251.py. Check the archived
source against objects/overlay/2157/command-index251.new.o before
replacing that object. Repeat the independent desktop link from 390.
Refresh the desktop name order as in 387 using the 397 inputs. When
preparing both plain programs also set shared_classes to false. The
actual integrated stage uses all normal ss2 options, including the
final class address pass. Always keep the rebound clients together.

    fc161149faa4836197eb6cd8cb03abe911a4b6f7e6fe97a7cfa4c4623d191608  control/command-index251.new.o
    c061527e0db7ab743a482fc159c8905b8f905afcbc6f7a61dfff29f790b39fb3  trial/command-index251.new.o
    bccfbcc9fa92654047381c7c4976c078f514713fe7e1d3d087a2438ffd1316d1  trial/soffice.bin

The raw stripped desktop grew by eight bytes. Both name checks moved
3435 offsets. The final executable matched 75418 text contributions in
class.link. The 230-image audit, 16 SDK dependencies, six host launcher
cases, diagnostics, failure propagation and 3227-file ISO checks passed.
Manifest SHA256 is
b51f3708346c49321b89a8934bc738ff4301ebdbd0a18a2b60192974ff82d360.

This build still requests complete descriptions when reserving
experimental menu rows. Measure command traffic, menu behavior,
first and repeat use, RAM and paging with the combined changes before
crediting runtime savings. Physical SPARC qualification is pending.

### Query experimental and image flags without constructing commands (400)

MenuPlan251 reserves the IDs for an unopened menu with includeRow251.
Previously IsExperimental looked up all eight UNO properties of each
command. Rotation and mirroring tested membership by obtaining the entire
URL list. In the merged desktop these queries use the immutable command
index under its existing mutex. Resolve the module through the current
XNameAccess first. A local experimental flag shadows generic status.
For image transforms take the union. Non-indexed providers keep the
UNO calls and their exception behavior. The helper has no public UNO
entry point or separate service.

Run the 399 checks. The host test compared all three flags for 5196
module and name pairs with the sequential catalogs, including absent
names. No label storage was accessible to the indexed lookup. It also
checked explicit false, no generic query on a resolved result, generic
exceptions and unknown provider results. Change only the second
.uno:PageMenu entry in a copy of command-table251.inc to properties
2 or 4. Both inconsistent duplicates were rejected during generation.

Generate command-table251.inc from the staged share/registry as in 318.
It matched the original data. For a static estimate, count distinct
nonempty menu:id attributes on descendants of the menubar menus before
WindowList and HelpMenu in share/config/soffice.cfg/modules. Exclude
the top level itself. All 531 Writer, 462 Calc and 384 Draw names
appeared in the applicable catalogs. Each menu tree included one
experimental command. These counts do not measure actual calls.

For the 367 rebuild desktop-objects251.py regenerates the command provider
from vcl/source/helper/commandinfoprovider.cxx. For migration from 399
rebuild both this unit and the 399 command object. Use the captured VCL
gbuild command with -Os and -ffunction-sections and the original source
and generated directories as -iquote paths. The two prior objects must
match before replacement. Repeat the 399 independent link, refresh
the exact desktop names, and run the integrated ss2 stage and ISO checks.

    9d796fce4bcb7a15418ca95561db4b04f0c54e1afc3902345e8f133b92ad130c  trial/command-index251.new.o
    716ecf62c3122cb3f714c010e9f2be8caa9f7bb194fb9f14ab402a75fe091c91  trial/commandinfoprovider.o
    3ac46a3555dc11052ad6fe77111d99184655927f84b52935522bd714ddf7a978  trial/soffice.bin

The raw stripped desktop size stayed at 52593656 bytes. Mapped text
increased by 500 bytes. The 75418 text contributions matched the final
executable. Both name checks moved 3435 offsets. The stage audited
230 images and 16 SDK dependencies. Six host launcher cases, diagnostics,
failure propagation and all 3227 files on the ISO passed. Manifest SHA256
is a697dd96d37ea8c2b1c1f5f265cb570988784687e86cac39c2fae745f3ec9b93.

Compare the combined 396 through 400 changes with 395 using the 398
procedure. Check actual navigation, menu activation, command labels,
RAM, paging and first-use cost on the guest before assigning runtime
benefits. Physical tests remain separate.

### Fixed UNO sequence type slots and editor lookup order (401)

Repeat the full ss2 stage from 400 with unchanged inputs. For a control
with only the final shared class pass disabled, run the following from
lo-replay/media251. Use the matching revision for earlier audits.

    python3 -IB - "$inputs400" "$control" "$dt" "$openwin" "$sdk" <<'PY'
    import runpy, sys
    recipe = runpy.run_path('stage-integrated251.py')
    args = recipe['arguments'](['ss2', *sys.argv[1:]])
    args.shared_classes = False
    recipe['assemble'](args)
    PY
    python3 -IB stage-integrated251.py ss2 "$inputs400" "$candidate" "$dt" "$openwin" "$sdk"
    python3 -IB check-shared-classes251.py "$control" "$candidate" "$dt" "$openwin" "$sdk"
    python3 -IB - "$stage400" "$candidate" <<'PY'
    from pathlib import Path
    import runpy, sys
    compare = runpy.run_path('check-shared-classes251.py')['compare']
    compare(*(Path(x)/'tree/libreoffice/program' for x in sys.argv[1:]))
    PY

Keep the executable-first scope and the private client restrictions
from 395. Only bind zero-addend R_SPARC_GLOB_DAT references to the
shared Sequence<T>::s_pType pointer. Require an aligned four-byte weak
definition in zero-filled writable storage. The type itself is still
created on demand. Check storage, segment coverage and executable
resolution for every changed slot. Reject wrong sizes, misalignment,
initialized storage, absolute relocations and nonzero addends in
copies of the desktop and all three editors.

Compute the desktop's surviving requests before grouping editor names.
Group names by first use, including negative probes, preserving prior
string order within each group. Place desktop names last. Comparing
against 400 caught a regression in one of 252 cases when the editor
layout still used the original desktop requests. Keep both comparisons.

Across 54 images the final pass removed 4235 loader writes and 3181
per-image eager names. The 287 additional sequence slots include 61
in the desktop, 25 in Writer, 15 in Calc and six in Draw. The total
includes optional clients. The number of writable relocation pages
in these four images was unchanged. The model measures lookup misses
only. Runtime CPU, paging and memory savings remain unverified.

The 230 office images, 16 SDK dependencies, six launcher cases,
diagnostics, failure propagation, source checks and 3227 files in
the ISO passed. Both comparisons showed fewer modeled misses in all
252 cases. The new audit rejected the 400 package as missing required
bindings. Manifest SHA256 is
810bc207834200cd093845c1ad5cd348d5929b14bfe7fb70405598c27771b3a6.

### On-demand component defaults (402)

Use the combined 394 configuration sources, including sharedKey251 and
flagList251. Start with the 401 package as the control. This change only
marks 14 direct children in eight separately mapped component trees.
The staging pass checks the component and schema, registration count,
single-layer ownership, operation, grammar and span. It rejects external
providers, duplicate indexing and changes to the expected branches.
Removing the new attributes recovers all the original bytes.

The parent owns the request and the mapped source stays alive. Reading
or cloning the members, including during an override, replays the
original XCU fragment on a detached copy at the saved layer. The
configuration lock protects publication. A failed parse retains the
request without exposing partial results. Keep the ordinary node size
and four-word SPARC metadata. Only a wide layer or a pending branch
allocates auxiliary storage.

Repeat the 394 build, substituting branch-data for discovery-keys and
using the completed 394 lists as the input. Run these checks with the
current media251 scripts and a configured cross and native build.
Use separate empty native directories for both object sets.

    bash "$media/config-node-build251.sh" "$lists394" "$lists402" branch-data
    bash "$media/check-filter-discovery251.sh" "$lists402" "$native402" "$registry353" fields
    SST251_CHECK_KEYS=1 SST251_CHECK_DEFAULTS=1 SST251_CHECK_SEQUENCES=1 \
        bash "$media/check-schema-branches251.sh" "$lists402" "$native402" "$registry352" "$registry353" "$paths"

Repeat both native commands with the combined 394 sources and its own
native directory to get the same test driver for the control. Repeat
the 109-unit document link and stage as in 394. Use the two complete
installed share/registry directories and set LD_LIBRARY_PATH to the
native instdir_for_build/program.

    python3 -IB "$media/check-branch-data251.py" "$native402/test-branches" "$registry401" "$registry402"
    python3 -IB "$media/bench-branch-data251.py" "$native394/test-branches" "$registry401" \
        "$native402/test-branches" "$registry402"

The original 428 projections, expansions, missing-provider checks,
261 schema paths, shared keys, flag lists, separators and sequences
passed. The new ASan and UBSan comparison traversed all 14 branches
twice, including sets, clones, localized values and template names.
Parent access created 1832 versus 93 live plain property nodes across
the eight components. First access replayed 122770 bytes of XML once,
with zero replays on parent access or repeat. An invalid second Calc
operation failed twice without retaining the first entry. Its sibling
remained usable. A later override changed the first conversion factor
and preserved the second. The test also exercised wide layers and
clearing descriptions while data was pending.

Ten alternating pairs per component in fresh native Linux processes
gave the following medians. Parent bytes include the shared settings
provider. First access opens every listed branch of that component.
Counts are live allocation bytes under ASan, excluding mapped XML.
The parent CPU measurements include creating the provider.

| Component | Parent bytes before / after | Parent CPU ms before / after | First use CPU ms after | Live bytes after first use before / after |
| --- | ---: | ---: | ---: | ---: |
| Writer | 624040 / 597255 | 20.272 / 17.904 | 1.796 | 628136 / 628311 |
| Calc | 587858 / 574749 | 15.532 / 15.513 | 0.266 | 591954 / 592205 |
| Impress | 581247 / 581030 | 15.471 / 15.524 | 0.239 | 585343 / 589596 |

The prior first use took 0.001 ms in each case. Repeat took at most
0.001 ms in the medians with no additional live bytes. The first
prototype grew ordinary metadata and increased the unused Impress
measurement by 1759 bytes. Sparse storage eliminated that increase.
After full expansion Impress retained one more property and 4253
more bytes. The native timing samples do not establish a CPU gain.

All 70 rebuilt source files matched independent generation. The
539696-byte SPARC control reproduced the 394 input. The new link
measured 544616 bytes. The source export still lacks Git metadata
for the gbuild revision probe. All 109 units linked. Other document
libraries matched in every mode. The shared and ordered pair SHA256 is
5286fc2713a2c94a210aede008f558e4d29d6b236093ec85a0d47bd5e1d83bfc.
Only the eight trees and libconfigmgrlo.so changed in the 3227-file
package. The library grew from 513656 to 515104 bytes, preserving
170 definitions, 212 strong imports, eight weak imports and 18
dependencies. The 230 office images, 16 SDK dependencies, six launcher
checks, diagnostics, failure propagation and ISO passed. Manifest SHA256
is de07c89b67372ea223668589b5493f848a88af39adfcac0b3af4fc574a36987c.

Repeat check-service-startup251.py --check-deferred as in 398. The
395 report reproduced byte for byte. For this package the check also
matches defaults251 to the installed files and unique span lengths.
It rejects duplicate, wrong-length and premature activation events.
The span checks passed 14 synthetic activations and rejected all 42
negative cases. Measure actual first use and repeated access on
Solaris before attributing changes in RAM, CPU or paging.

### Integrated 16 MiB SS2 measurement for 396 through 400 (403)

Repeat the 398 procedure using 395 as the control and the exact 400
manifest, excluding changes in 401 and 402. After the 64 MiB setup
and verification of the installed image, use a separate QEMU SS2
with 16 MiB total RAM, Solaris 2.5.1, eight-plane X, CDE and the
4194304 byte/s virtual disk limit. Launch one editor at a time.
The image, installation manifest and UFS map hashes passed. The
independent reports matched for 31 marked operations and 271 file
records. Also include the three intervals between exit and reopen
from compare-cost251.py. Reads and writes cover the guest. Swap reads
are included in reads. The other counters cover the office process.

| Run | Read MiB | Swap read MiB | Write MiB | CPU s | Major faults | Peak RSS KiB | Heap extent KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 395 | 1256.744 | 273.734 | 210.329 | 102.064 | 149555 | 9640 | 4224 |
| 400 | 1318.305 | 290.773 | 216.195 | 112.142 | 156227 | 9440 | 4160 |
| Calc 400 | 431.857 | 90.938 | 69.861 | 32.521 | 50877 | 9400 | 3320 |
| Writer 400 | 418.092 | 90.176 | 64.393 | 38.205 | 49844 | 9324 | 3344 |
| Draw 400 | 468.355 | 109.660 | 81.941 | 41.416 | 55506 | 9440 | 4160 |

Peak heap extent fell in all three editors. Disk reads increased in
all three. Keep 395 as the lower-traffic comparison. Of the 61.561 MiB
increase, 47.566 MiB occurred over the six launches and reopens. The
largest increase was 20.992 MiB at Draw opening. Compare the per-phase
file counters for these deltas, counting swap and soffice.bin separately
from the rest of the installation. Rounding is independent by column.

| Change from 395 in MiB | Total reads | Swap | soffice.bin | Rest of installation | Other |
| --- | ---: | ---: | ---: | ---: | ---: |
| Launch and reopen | 47.566 | 13.855 | 13.863 | 10.627 | 9.221 |
| Interaction | 8.523 | 2.090 | 1.785 | 1.918 | 2.730 |
| Save | -0.556 | -0.098 | 0.160 | -0.365 | -0.253 |
| Exit | 5.735 | 1.066 | 1.621 | 2.410 | 0.638 |
| Between | 0.291 | 0.125 | 0 | 0 | 0.166 |

Launch traffic inside the installation rose from 518.061 to 542.551 MiB.
Within-launch repeats rose from 380.884 to 404.437 MiB, including
207.484 MiB in code and 82.714 MiB in lookup tables. The installation
ranges read repeatedly in all six launches accounted for 326.528 MiB,
including 171.145 MiB in soffice.bin. Counts include read-ahead.

All 17 content probes and seven preview strips passed. Twenty of 25
full frames matched 395. Four Writer differences were 2 by 16 pixels
and one Draw selection difference was 2 by 17 pixels at the carets.
Calc retained the doubling formula, 21 and 42. Writer preserved both
paragraphs across two pages. Draw retained all 24 pages and its edit.
Each launch indexed 428 filter and type records and expanded two.
All five deferred provider groups had zero attributed reads. Normal
opening does not cover first menu activation or command dispatch.

The launch windows including automation ranged from 116.73 to 176.80
host seconds. The host recorded 84.188 MiB of swap-out during Writer
reopen and 410.813 MiB at Draw opening. QEMU process page-ins were
zero in all six windows. Keep host swap-out separate from guest disk
traffic. The increased guest paging in this comparison warrants a
repeat under quiet host conditions before attributing it to specific
changes. No physical hardware result is implied.

### SS2 desktop service lookup placement (404)

Use the 402 inputs and add desktop/lookup containing the 329 tags52,
reads329 and corresponding soffice.bin. The trace SHA256 is
167785b5dce68b5cc3fa212fd4f32a253df1dd92f4a560d869147b86dd0f3cde.
The trace header must match the reference executable with SHA256
ba83f3e2cd99942246e5a06207e3f104d8df6b971cc7fee501b4611f004d8ee5.
These files stay on the build host. The integrated ss2 preset requires
the profile. For controlled comparisons use the individual options
and omit --service-reads to reproduce 402. For the pre-class control
also omit --shared-classes. Use fresh output directories.

    profile="$inputs/desktop/lookup"
    python3 -IB "$media/stage-integrated251.py" ss2 "$inputs" "$package" "${sdk[@]}"
    python3 -IB "$media/check-shared-classes251.py" --service-reads "$profile" \
        "$preclass" "$package" "${sdk[@]}"
    python3 -IB "$media/check-desktop-names251.py" services "$package402" "$package" "$profile"
    python3 -IB "$media/check-launch251.py" "$package/tree"
    python3 -IB "$ss2/package-ufs251.py" "$package" --iso "$scratch/suite.iso"

Protect each desktop and editor name probed after class placement.
Group the remaining shared requests by first probe. For the other
names distinguish reads present in all six launches. Within this set
keep the prior relative order of optional call names from the first
64 KiB after the protected boundary. Group the other optional probes
by request order and the remaining names by interval count. Matching
11079 complete spellings excludes suffix-only representatives and
removed names. No old absolute addresses or symbol indices transfer
to the current desktop. Pure request order increased page visits in
the old trace. Pure frequency order increased static service costs.

Only soffice.bin changed from 402. Reversing the pool and 6615 name
offset changes recovered every byte. The existing 332 comparison and
seven negative cases passed. The service audit rejected a truncated
trace and a reversed cost comparison. Independent byte and interval
walks agreed over 907 intervals. The table sums pages visited per
interval for the matched portions of the string pool. Distinct pages
are counted separately over each editor's entire run.

| Editor | 4 KiB visits before / after | 8 KiB visits before / after | Distinct 4 KiB pages before / after |
| --- | ---: | ---: | ---: |
| Calc | 7181 / 7035 | 4818 / 4631 | 225 / 216 |
| Writer | 6582 / 6445 | 4357 / 4192 | 225 / 215 |
| Draw | 6603 / 6483 | 4441 / 4302 | 225 / 215 |

The 252 combined editor cases matched 402 exactly and all improved
against the pre-class control. The separate static model improved all
20 service comparisons across five capacities and preserved 30 editor
comparisons. At 64 pages of 4 KiB, shared eager and call misses fell
from 65 and 639 to 55 and 490. Optional eager and call misses fell
from 463 and 19100 to 360 and 18209. The historical intervals informed
layout selection. Neither model establishes Solaris RAM or I/O savings.

The package checks covered 230 office images, 16 SDK dependencies,
six simulated launches, diagnostics, failure propagation and all 3227
ISO files. Manifest SHA256 is
98d5a11e523921c96a2a2e04cfd9f3c27507a05647fef3e263d1eb5934273bc5.

### Allocation lifetimes after builds 382 through 404 (405)

Repeat the 381 observation with the unchanged 404 package and the same
private heap251.so and heap-events251.dylib. Keep the instrumented
installation separate. Its 3228-file manifest has SHA256
28a3828b639dd91b6a82427669c925a12c836087739675aff10cb93ecfb94ea7.
After verifying the halted installation use a fresh QEMU SS2 overlay
with Solaris 2.5.1, 64 MiB, eight-plane X, CDE and a 4194304 byte/s
virtual disk limit. The measurement covers one editor at a time.

Use the 400 trial map with the matching 404 executable. All 75418 text
spans matched digest
3e97bc1c978dbea84db1e47697ac1211031a8f4a5bbc49db140ea5ad996a0685.
Repeat the 381 checks, adding --check-deferred to check-service-startup251.py
with --curve-ram 64. For heap-report251.py use the corresponding full
symbols after confirming matching .text addresses and bytes. The 14
libraries include the 393 Calc link, the 402 ordered configuration
library and the 383 SAL, 396 helper and 397 type library rebuilt from
their final objects without stripping. Stripping those three relinks
reproduced the package inputs before placement. Use the 362 trial order
for the helper and the final 397 type directory.
For the following comparison sum live_B by tag in groups.tsv and check
against the trace totals. At save separately sum startup_B. The 381 and
405 traces report requested live allocation bytes. They exclude
allocator overhead, mapped images and allocations the probe missed.

| Editor and phase | 381 live B | 405 live B | Reduction B | 405 live B from launch |
| --- | ---: | ---: | ---: | ---: |
| Calc open | 2638487 | 2205605 | 432882 | 2205605 |
| Calc save | 3397050 | 2709593 | 687457 | 2157666 |
| Calc reopen | 3174890 | 2489351 | 685539 | 2489351 |
| Writer open | 2371775 | 2084685 | 287090 | 2084685 |
| Writer save | 3149402 | 2845504 | 303898 | 2047860 |
| Writer reopen | 2740649 | 2460233 | 280416 | 2460233 |
| Draw open | 3176017 | 2944971 | 231046 | 2944971 |
| Draw save | 3692314 | 3428432 | 263882 | 2870329 |
| Draw reopen | 3237232 | 3000434 | 236798 | 3000434 |

All 25 sampled phases showed fewer live bytes. Reopen starts a new
process. At save, 97.8 percent of Calc opening bytes, 98.2 percent of
Writer and 97.5 percent of Draw remained live. SAL 4080-byte chunks
accounted for 469200 to 477360 of these bytes per editor and the
configuration manager for 315526 to 347698. This measures retention
across one edit session. The groups can contain required state.
Maximum unmatched and replacement counts by editor were 2 and 65
for Calc, 2 and 72 for Writer and 5 and 157 for Draw. Keep these
probe limitations with the comparison.

The 31 phases completed. Saved data, all 17 content probes and seven
preview checks passed. Of 25 full frames compared with 400, 20 matched
exactly. Four Writer differences were confined to two by sixteen pixels
each, and one Draw selection difference to two by seventeen pixels.
All six launches expanded two of 428 indexed entries and accessed
zero of 14 deferred component defaults. The deferred provider checks
reported zero reads for the monitored Calc add-ins and reflection,
document metadata, registry providers, database and signing files.
Do not use the allocation probe to infer production CPU, disk, RSS or
16 MiB results. This comparison spans builds 382 through 404.

### Shared local file property definitions (406)

Use the 404 inputs. The 405 diagnostic uses the old file provider.
In 405, sum the live requests with insertDefaultProperties in the
resolved origin from heap-report251.py by cohort at save. Calc held
12420 bytes in 15 requests, Writer 38880 in 64, and Draw 38340 in
63 including 25920 bytes in 48 requests after startup. These are
observed allocations at that call site before changing the provider.

Rebuild the active document group as in 402 with the current
document-link251.py. Use the unmodified file sources in
ucb/source/ucp/file. The generator copies that directory's C++ sources
and headers to the private object tree. Compile every provider unit
twice from the same overlay, once normally and once with individual
function sections. The arrangement check compares the ordered and
sectioned versions with the matching new unplaced build. The stage
still checks the original service binary and the ordered replacement
against the pinned pair, all exported objects, symbol bindings,
imports and dependencies.

From a host with Clang and the corresponding source checkout run

    python3 -IB "$media/check-file-properties251.py" "$src/ucb/source/ucp/file" "$src/include"

Both implementations use the actual property constructors, accessors,
default insertion code and o3tl sorted vector with host adapters for
strings, UNO values, the registry and type declarations. The new one
uses the checkout's rtl::Reference with host atomic operations. ASan
and UBSan passed for 1000 paths, repeated insertion, load failure and
retry, custom handles, declared types, existing ContentType, independent
values and states, copying, moving and destruction of the original.
The test checks the shared definition address and stable property
storage on repeat. It does not exercise a live persistent provider.

The SPARC compiler measured 36 and 20 bytes per MyProperty. To verify,
use the corresponding filtask.cxx command from the generated commands
file for each tree. Compile a unit including that source and defining
a byte array of sizeof(fileaccess::TaskManager::MyProperty). Read its
symbol size in decimal with sparc-sun-solaris2.7-nm -S -t d. Shared
definitions require a separate allocation per distinct definition.
File values and state remain independently owned. Use the name directly
for queries, insert missing paths once and reserve only for missing
properties after loading persistent values. The sorted vector keeps
the existing entry when a key is already present.

The std::shared_ptr prototype added eight exported symbols and three
imports. Reject it. The rtl::Reference version and direct copy retained
169 definitions, 153 strong and 11 weak imports and 18 dependencies.
The file provider text fell from 306672 to 306024 bytes and the installed
library from 417116 to 416856 bytes. The ordered image contained 293
matched functions, covering 43 pages compared with 64 in the unplaced
build. The 31 phase page counts summed to 567 versus 928. The previous
ordered image covered 42 pages and summed to 571 with 295 matches.
These profiles have different function sets and cannot establish a
paging improvement.

The source export's gbuild revision probe again reported absent Git
metadata. All 109 units compiled and the unchanged document libraries
matched in every mode. Replace only runtime/documents/ordered/libucpfile1.so
in the 404 inputs. Use the 404 ss2 stage, launcher, source and ISO checks.
The check rejected the stale 404 provider supplied as the replacement.
Only libreoffice/program/libucpfile1.so changed after packaging. The
230 office images, 16 SDK dependencies, six launcher simulations,
diagnostics, error propagation and 3227 ISO files passed. Manifest
SHA256 is 52e72f87cb77e56c83d0f74b62f587e62bb10aa88464a96c39a98af2df051568.
Verify edits, save, reopen, file properties, notifications and paging
with this new provider on Solaris before assigning runtime savings.

### Read-only metadata for the private UNO helper (407)

Start with the 406 package. In the 405 diagnostic, opening Calc and
Writer each retained 45107 bytes across 436 requests with
typelib_typedescription_newMIInterface on the stack. Draw retained
46893 bytes across 455 requests. The frames included generated
cppu_detail_getUnoType functions. In the 400 launch trace the helper's
text represented 13.832 MiB of repeated reads, including read-ahead.
A whole SAL string chunk can serve multiple callers. Neither figure
measures the cost of the generated names alone.

Keep the comprehensive bootstrap interfaces, methods, dependency
order, registration and provider callbacks. In the helper's private
include tree only, replace constant ASCII name construction with
compile-time UTF-16 SAL literals. Use one record per declaring header
for its private names and one shared record for names used in at least
four headers. The 70 common fields occupy about 4 KiB. Use the standard
_ustr operator for names shared across two or three headers. Runtime
type arguments and provider-supplied names continue to use their
original storage. The helper must stay loaded while its type data is
in use, as it does in the fixed desktop.

#### Reproduce the helper

Use the 396 registry inputs and the 362 ordered helper. In addition,
supply the helper-order251.sh command log, the service storage source
tree from 310 and the 320 query-bases.py source tree. The service and
query roots each contain cppuhelper/source. The registry reader from
344 supplies the type manager. The current registry command supersedes
the four-argument invocation in 396. Use fresh output directories.

    bash "$media/registry-unwind251.sh" "$standard/shared" "$reader" "$helper" "$work" \
        "$commands" "$service" "$query"
    bash "$media/check-helper-literals251.sh" "$work/include" "$native"
    for mode in baseline control unwind shared; do
        mkdir -p "$inputs/runtime/registry/$mode"
        cp "$work/$mode"/lib*.so* "$inputs/runtime/registry/$mode/"
    done

Reproduce the original 26 SPARC helper objects and the ordered helper
link before substituting the private generated headers. Preserve the
service manager's final -Os override after gbuild's -O2. Omitting that
override failed the control object comparison. The overlay recognized
4321 declarations across 337 UDK headers. Build all 15 registry links.
The other four libraries in each mode matched 406 byte for byte.

The native comparison uses the real host UNO and SAL libraries and
compiles both sets of declarations with ASan and UBSan. All 222
interfaces, 592 direct methods and attributes, and 115 other types
matched on first and repeated use. The comparison covers inheritance,
member order, argument names, types and direction, return types,
exceptions, attributes, compound layouts and enumerations. It includes
the four parameterized structures. Of the distinct name addresses
visited, 17 used static storage in the control versus 1323 in the
trial. This exhaustive test exercises more types than a normal edit
session and cannot establish an application heap reduction.

#### Cross-build and package

| Helper variant | Text bytes | Read-only data bytes | Dynamic relocations | Shared file bytes |
| --- | ---: | ---: | ---: | ---: |
| 406 | 771100 | 43152 | 4054 | 1050280 |
| Separate literals | 654484 | 62424 | 4526 | 961292 |
| Per-header records | 649356 | 62424 | 4288 | 952148 |
| Shared and per-header records | 644168 | 64032 | 4267 | 946904 |

The selected image adds 213 relative relocations and 1068 writable
bytes across .got and .data before page rounding. The relocation
counts above are for .rela.dyn. The 1238 absolute and 45 global data
relocations were unchanged. Check the exception frames and all three
links as in 396. For the helper also verify the baseline against the
original installation and the pinned four-image digest. Substituting
a stale image at each position failed verification.

Use the same ss2 stage, launch, source and ISO checks as in 406.
The only installed change was libreoffice/program/libuno_cppuhelpergcc3.so.3.
The 638 definitions, 217 strong and eight weak imports, and 16
dependencies remained unchanged. The package checked 230 office
images, 16 SDK dependencies, six launcher simulations, diagnostics,
error propagation and 3227 files including execute permissions.
Manifest SHA256 is
76504498840bc8ea6d3378299f8b4c8b87f47c60253b61455b5355b70712fe3d.
Measure the combined 401 through 407 package against 400 and 395
under 16 MiB before drawing conclusions about paging.

### Share generated UNO type bodies within each SPARC link (408)

Use the 407 package as the control. The SPARC compiler specialized
inline type getters by dropping a dummy overload parameter. The
resulting local .isra functions occupied separate text in each object.
In the full desktop link 1035 local functions shared 71 combinations
of mangled spelling and length. They covered 1945636 text bytes.
Relocations and machine instructions can differ between instances.
The linker must select definitions through C++ linkage. Never merge
code by name or length alone.

type-accessors251.py puts the GCC noclone attribute on the generated
getter and its construction operator. Keep normal optimization for
the callers and all other code. Leave parameterized types alone.
For the permanently linked helper, use the 407 procedure and updated
helper-literals251.py on the comprehensive headers. The desktop uses
only the 84 ordinary bootstrap definitions in its private include tree.
The installed headers and upstream generator remain unchanged.

#### Desktop rebuild

Start with the 367 desktop sources and profile updated through 400,
including the current command provider. The original trial directory
must contain exec, soffice.bin and exec.map from the same link.
Use the original source tree and configured gbuild directory.

    python3 -IB "$media/type-desktop251.py" "$src" "$build" "$work/desktop" \
        "$work/desktop/profile" "$work/linked/trial" "$work/types" 3

The recipe matches the full symbol image to the stripped text digest,
walks the GNU link map and checks the selected object list. It requests
the original compiler commands from gbuild. Require byte-identical
control objects before replacing any profile inputs. Review the new
contributor set after an upstream or toolchain change. For this run
377 stock and 134 customized units matched. The source export had no
Git metadata. The permanent recipe selected the same contributors
and reproduced all 1022 build and control commands after translating
source and output directories. The command provider source and header
were also compared byte for byte.

Use the 384 independent link with the new profile and preceding
entry, bind, pool and adapter objects. Check the adapter and both
control hashes before running the regular class-runtime251.sh link
in a new directory. Use the following control.sha256 for this profile.

    5b151298cc198ca6772009aa37d2b03a1c2ed2c5064e00be3b995f8888bf302a  control/soffice.bin
    2784706b83fcc5f568b4cf1bcdd10b7c8a5f3df7ebbf2f346790953ce021d6e9  control/libsofficeapp.so

The stripped trial SHA256 was
a7032f4d48216a6a04195ebbe5156447b74b25229eb52e26f7a786e336fb5bfa.
Compare dynamic symbol multiplicities by name, binding, type,
visibility, definition status and version. Both pairs matched,
17842 entries for control and 17851 for trial. For the plain programs
use the corresponding 407 and 408 stage scripts and inputs, following
384 with shared_classes disabled and service_reads set to None as well.
Run the exact refresh from 387. Both checks moved 3435 offsets.
Replace the desktop pair, names.order and the 407 registry group.
Use the normal ss2 stage with all bindings and lookup passes enabled.

#### Results before runtime measurement

| Image | Original .text bytes | New .text bytes | Original file bytes | New file bytes |
| --- | ---: | ---: | ---: | ---: |
| soffice.bin | 39104908 | 36544836 | 52593656 | 49981528 |
| libuno_cppuhelpergcc3.so.3 | 644168 | 573284 | 946904 | 878320 |

The generated type functions are only part of the change. To inspect
it, iterate block-order251.py functions with binding=True, group by
file offset and size and exclude spans with aliases. Count local names
containing cppu_detail_getUnoType, TypeclEv or static_typeEPv. Their
desktop spans went from 2267912 to 264808 bytes. Other code and
exception tables also changed. type-desktop251.py duplicates returned
no matching groups in the final desktop. The full 407 symbols with
the new executable and the new attribution map with the 407 executable
were rejected. All 74896 contributions matched the installed desktop.

The helper retained its ABI. Four stale helper substitutions failed
verification. The host ASan and UBSan comparison covered 337 types
and 592 direct members on first and repeat access. All 62 installed
images that changed retained dependencies, SONAME, definitions, strong
imports and weak imports. Only the two images above changed length.
The stage audited 230 images and 16 SDK dependencies. Six launcher
cases, diagnostics, failure propagation, source checks and all 3227
ISO file checks passed. The manifest SHA256 is
39f8d129e326eab3f6a512deb06d85a2b2141b9e3ea49dbe1eaa492f7662063f.
Measure the new executable and libraries together before assigning
any change to RAM, guest reads or latency.

### Integrated SS2 measurement of 401 through 407

This run measures 407 before the 408 compiler changes. Repeat the 403
procedure with the 407 package manifest and 400 as the reference.
Use the 395 run as the prior lower-traffic comparison. The 64 MiB
installation was shut down before measuring a separate 16 MiB SS2
overlay in QEMU with Solaris 2.5.1, CDE, eight-plane X, 43 fonts and
a 4194304 byte/s disk ceiling. The ceiling limits throughput only.
No physical machine was tested.

The 31 phases and 269 attributed file rows agreed with the trace.
The 400 run had 271 rows. The two absent paths were the Solaris
automountd executable and librpcsvc.so.1, totaling 76 KiB in 400.
Count reads and writes over the guest, including swap in total reads.
The CPU, fault and peak columns cover LibreOffice. Runs include both
launches per editor, editing, scrolling, saving and exits, one editor
at a time. The peaks are sampled.

| Build or editor | Read MiB | Swap read MiB | Write MiB | CPU s | Major faults | Peak RSS KiB | Heap extent KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 395 | 1256.744 | 273.734 | 210.329 | 102.064 | 149555 | 9640 | 4224 |
| 400 | 1318.305 | 290.773 | 216.195 | 112.142 | 156227 | 9440 | 4160 |
| 407 | 1241.919 | 269.301 | 204.276 | 141.058 | 146397 | 9784 | 4112 |
| Calc 407 | 396.490 | 79.781 | 63.368 | 31.021 | 46755 | 9784 | 3288 |
| Writer 407 | 399.911 | 86.848 | 62.184 | 52.693 | 46838 | 9352 | 3304 |
| Draw 407 | 445.518 | 102.672 | 78.725 | 57.344 | 52804 | 9416 | 4112 |

Against 400, the six launch intervals saved 67.200 MiB of reads.
Interaction saved 12.362 MiB. Save and exit traffic rose by 1.285
and 2.524 MiB respectively. Against 395 only Calc reduced overall
reads. The difference across the whole suite was 14.825 MiB.
The six launch intervals read 505.467 MiB from the installation with
368.173 MiB repeated during the same launch. Of that, 292.361 MiB
came from ranges repeated during every launch, including 151.914 MiB
in soffice.bin. Counts include filesystem read-ahead.

Keep the CPU regression open. Writer save alone rose from 2.695 s
to 14.036 s with 3895 and 3784 major faults respectively. In the 407
writer-open.txt sample stream, subtract sample 289 from 290. One
12-second guest interval contributed 11.729 s user and 0.340 s system
CPU with 1251 major faults. Independently, run cpu-windows251.py
host_context between the last writer-back and writer-save markers.
The 407 host recorded 246.188 MiB of swap-out in this window, versus
zero in 400. The QEMU process had zero page-ins in both. The counters
have different clocks and do not identify the cause of the burst.

Draw open
and reopen rose by 6.426 s and 5.796 s. A low-priority cross-build
overlapped part of the run. In the six host launch windows QEMU page-ins
were zero, while the host recorded 890.5 MiB of swap-out across Calc
reopen, Writer reopen and Draw open. The windows spanned 104.58 to
136.44 host seconds including automation and settling. Recheck CPU
under quiet host conditions before attributing the increase.

All 17 content probes and seven preview checks passed. Calc retained
the doubling formula, 21 and 42. Writer retained both paragraphs and
two pages. Draw retained the edit and all 24 pages. Twenty of the 25
full frames matched 400 exactly. Four Writer differences occupied two
by sixteen pixels and Draw selection differed by two by seventeen at
the carets. All six launches expanded two of 428 indexed records and
opened zero of 14 deferred defaults. The ordinary provider checks
reported no attributed reads for the monitored Calc add-ins and
reflection, metadata, registry providers, database and signing files.
These workloads do not exercise optional operations on first use.

### Shared bootstrap types in the three editor links (409)

Use the 408 input set. Keep editor code in each loadable library. For
each editor supply its original private full link, stripped private
link, response list and section order as NAME, NAME.stripped, NAME.list
and NAME.ld in one directory. Use the 319 Writer, 393 Calc and 341 Draw
inputs. The split directory holds the original module-split251.sh
objects under sw, sc and sd. Preserve all application-specific generated
objects and private source overlays.

    python3 -IB "$media/type-editors251.py" "$src" "$build" "$split" "$links" "$out" 3

As in 408, match the full symbol image against the stripped text before
using local functions. Select stock and split C++ objects contributing
candidate types. The recipe leaves the other objects in the original
link lists, including 25 customized units with matching type symbols.
Require all original objects to match before regenerating the lists
and section selectors. Keep both application visibility maps, the
relative relocation helper, the ordered exception cleanup and the
per-editor prelink inputs. Reproduce the visible and raw links once
with the original lists and once with the new lists and orders.
The visible variant uses the map before private symbol localization.

All six control links matched. The three new visible and three raw
links preserved dependencies and dynamic symbol contracts. The source
export lacked Git revision metadata. The shared compiler recipe produced
all 1022 desktop commands and 566 editor commands after translating
paths. The editor lists and section orders matched after substituting
the new object paths. Each editor rejected unrelated full symbols.

| Editor | Control objects | Raw .text before | Raw .text after | Duplicate groups before | Groups after |
| --- | ---: | ---: | ---: | ---: | ---: |
| Writer | 117 | 14516260 | 14065200 | 20 | 2 |
| Calc | 83 | 12982152 | 12636540 | 18 | 3 |
| Draw | 83 | 5404632 | 5046760 | 20 | 2 |

Repeat lookup-layout251.py, lookup-demand251.py and lookup-reuse251.py
in sequence on all four raw libraries. First reproduce the 408 placed
images byte for byte. Check the fixed service image is unchanged in
the candidate. Replace the three editor images in each of raw, visible
and placed under engine. Keep the 408 desktop and names.order. Repeat
the ss2 stage and package checks.

    d59b1efd002dd209bdbb7a41f40a06a876ba8937dd3f34f4a11cca4d9f89d963  raw/libswlo.so
    795c8ada98cae11f3979aae1fba5e43e1f796c060cd5986de84cf0d70046cce9  raw/libsclo.so
    c06ba87259317c11d3244a4cd30f377cbcb9907c04b5f93ddc6676b0775aac68  raw/libsdlo.so

Only the three installed editor libraries changed relative to 408.
Their combined installed size fell by 1173920 bytes. Against 407 the
five images together lost 3785500 bytes of executable text and 3854632
bytes of installed storage. All 62 changed images retained SONAME,
dependencies, definitions, strong and weak imports, and permissions.
The desktop map matched all 74896 contributions. Source checks,
230 office images, 16 SDK libraries, six launcher cases, diagnostics,
failure propagation and 3227 ISO files passed. The manifest SHA256 is
b53cef59b52c8f273bd790c7ee34d87e863980f42fda24059492114553b195a9.

These are cross-build and packaging results. The combined changes
need a 16 MiB guest comparison including CPU, scrolling, save, reopen,
rendering, repeated reads and swap. Separate physical tests remain
outstanding.

### Integrated SS2 measurement of 408 and 409

Use the 407 measurement procedure with the complete 409 package and
407 as reference. Shut down the 64 MiB installer before starting the
16 MiB QEMU SPARCstation 2 with Solaris 2.5.1, CDE and eight-plane X.
Limit disk throughput to 4194304 bytes per second. The cap does not
reproduce physical device latency. Keep the cross-build idle during
the run. All 3227 installation files verified, and the UFS trace
matched 31 phases and 269 attributed file rows.

Each editor ran alone through launch, editing, scrolling, save, exit,
reopen and exit. Reads cover the guest including swap and read-ahead.
CPU seconds, major faults and sampled peaks refer to LibreOffice.

| Run | Read MiB | Swap read MiB | Write MiB | CPU s | Major faults | Peak RSS KiB | Heap extent KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 395 | 1256.744 | 273.734 | 210.329 | 102.064 | 149555 | 9640 | 4224 |
| 407 | 1241.919 | 269.301 | 204.276 | 141.058 | 146397 | 9784 | 4112 |
| 409 | 1222.164 | 265.547 | 203.593 | 99.506 | 145088 | 9496 | 4112 |
| Calc 409 | 408.654 | 86.105 | 66.604 | 30.747 | 47809 | 9496 | 3288 |
| Writer 409 | 388.562 | 82.699 | 60.427 | 31.823 | 45961 | 9408 | 3304 |
| Draw 409 | 424.947 | 96.742 | 76.562 | 36.936 | 51318 | 9372 | 4112 |

Guest reads fell by 19.755 MiB, including 8.932 MiB at exit. Across
the six launches reads fell by 7.792 MiB but major faults rose from
98336 to 98372. Interaction read 152.008 MiB and save read 85.505 MiB.
Calc alone read 12.164 MiB more overall and had 1054 additional faults.
The 288 KiB lower suite peak was in Calc. Writer's peak rose by 56 KiB.

The six launch intervals spanned 104.19 to 144.79 host seconds each,
including automation and settling. QEMU page-ins and host swap-out
were zero in those windows. Writer save used 2.539 CPU seconds versus
14.036 in 407 and 2.695 in 400. The earlier spike did not recur.
Host activity differed across runs. Avoid assigning the entire CPU
difference to the code change.

Run shared-reads251.py on the matching map, guest and installation
for each build. Count the first read of each sector separately in
each launch. The sections below include only installation paths.

| Six launches, MiB | 407 | 409 |
| --- | ---: | ---: |
| Total | 505.467 | 503.551 |
| Repeated | 368.173 | 367.503 |
| Repeated code | 190.167 | 187.994 |
| Repeated lookup tables | 70.651 | 72.459 |
| Repeated read-only data | 55.047 | 54.736 |
| Other repeated bytes | 52.309 | 52.315 |
| Repeats in ranges repeated on every launch | 292.361 | 294.671 |

Of those common repeats, soffice.bin contributed 152.695 MiB. The
drop in installed code size translated to a small reduction in total
repeated traffic. Most of the reduction in repeated code reads was
offset by additional lookup table traffic.

Calc preserved 21, the doubling formula and 42. Writer retained both
paragraphs on two pages. Draw retained the edit and 24 pages. All
17 content and seven preview checks passed. Seventeen of 25 frames
matched 407 exactly. The seven changed Writer frames differed in
2 by 16 pixel rectangles, and Draw selection in a 2 by 17 rectangle,
consistent with caret positions. Each launch expanded two of 428
indexed records and accessed zero of 14 deferred defaults. The
ordinary checks reported zero attributed reads for the monitored
add-ins, reflection, metadata, registry, database and signing files.
First use of optional features and physical checks remain separate.

### Private SPARC class address points (410)

Use the 409 inputs and SDK, including the same lookup profile. Repeat
the pre-class control from 401 with both args.shared_classes = False
and args.service_reads = None. Build the normal ss2 candidate as in
404 and run check-shared-classes251.py with --service-reads against
the control. Repeat the 401 compare function using the 409 and 410
program directories. Verify the launcher and package the full ISO.

Only clients already requiring the fixed desktop participate. Keep
standalone tools, both SAL paths, and independent optional modules
out of the change. Recheck the executable's SysV search chains, the
three GCC class tables and their type descriptors against the matching
libstdc++ and the scope of every other possible provider. Require an
unversioned strong undefined object reference with a SPARC R_SPARC_32
relocation and an addend of eight in writable .data.rel.ro. This is
the address just past the two table header words. Leave the desktop
GOT, dynamic imports and function calls intact. Only these three tables
permit a nonzero addend.

The first candidate repacked only the editors' string pools after
fixing the class pointers. It improved all 252 lookup cases against
the pre-class control but made 13 worse against 409, left 105 equal
and improved 134. Reject that layout. In the final class pass, repeat
the existing symbol and string placement for the remaining requests.
Order the eager requests first, then pending calls, including failed
desktop lookups in both groups. Only in the remaining full-binding
tail, order the names by decreasing probe count with first occurrence
breaking ties. Keep local symbol numbers fixed, reorder versions with
the global symbols and translate the SysV chains and relocation
symbol numbers. Keep PLT calls and loader search order intact.

The independent check walks the executable hash chains for every
removed entry and reconstructs the original files. Negative cases
include altered import binding and visibility, relocation type,
offset, destination, seed, and a table header. The check derives
the inverse global ordering by name from the two images and restores
the earlier table and relocation numbers before the byte comparison.

All 252 modeled costs improved against the pre-class control. Against
409, 223 improved and 29 stayed equal. In the combined desktop-first
eager model with 4 KiB pages and capacity 64, misses fell from 128 to
104 for Writer, 116 to 105 for Calc and 88 to 85 for Draw. At capacity
4096 those page counts went from 82 to 79, 78 to 76 and 72 to 71.
These are projections under the specified access patterns.

Only 60 libraries changed from 409. The desktop remained byte-identical.
For each changed image, restore_symbols and restore_names on the three
editors before running the relocation audit against 409. Check the
symbol definitions, strong and weak imports and dependencies, and
sum writes from check-resident-core251.py before and after. The
additional 9117 fixed addresses removed 178 eager name requests.
Non-PLT writes including the private initializer fell from 433906 to
424789. The destination count remained 712 distinct 4 KiB pages across
those libraries. Restricting the set to the 15 changed libraries with
positive open or reopen bytes in the 409 files.tsv gives 1980 fewer
writes and the same 346 destination pages. Each library counts once.
File reads alone do not establish whether every library initialized.

The package passed the 230-image and 16-dependency checks, six
launcher cases, diagnostics and failure propagation. The ISO verified
3227 files. The manifest SHA256 is
1f6352d6cc40c3259d4d86ec6721c4d175cd25e98f515be02b8862d917ab575c.
Repeat the integrated guest workload after the next batch. Runtime
savings, optional first uses and physical performance remain unverified.

### Immutable names and short values in the configuration parser (411)

Use config-node-build251.sh with the complete 402 source tree, an
empty output location, registry-words and the absolute path of the
410 installed share/registry directory. Keep that directory identical
for both builds. The generator reads the top-level XCD files at build
time. It skips deferred bodies and does not read user profiles.
The parser checks the full string before using a static SAL literal.
Other values retain their normal decoding and bounded cache behavior.
The literal table holds no configuration nodes or provider references.

Repeat check-filter-discovery251.sh in fields mode. Set
SST251_WORDS_REGISTRY to the same absolute registry path and enable
SST251_CHECK_KEYS, SST251_CHECK_DEFAULTS and SST251_CHECK_SEQUENCES
when running check-schema-branches251.sh with the 353 fixtures.
The native sanitizer tests covered 841 static words, 831 equal-hash
changes, Unicode, embedded zeros, length limits, parser destruction,
invalid lists, malformed groups, sibling access and layered overrides.

Compare the two native discovery binaries with bench-filter-fields251.py
--groups and the installed registry. Ten alternating pairs gave these
live allocation counts in bytes.

| Stage | Prior | Indexed |
| --- | ---: | ---: |
| Initial | 565056 | 523654 |
| Discovery | 722230 | 668252 |
| Expanded | 1017671 | 924753 |

Both retained 922 initial and 3605 expanded properties. Initial
allocation requests fell from 9653 to 8064 and discovery requests
from 4989 to 4667. Median discovery CPU time increased from 6.2235
to 6.519 ms. In bench-branch-data251.py the Writer, Calc and Impress
configuration paths retained the same node counts and showed no
additional live bytes on repeated access. These are host fixtures.

Rebuild document-link251.py twice at the identical absolute path,
once per source tree. Compare every non-configuration library in all
four modes byte for byte. The file provider embeds its build path.
Keep the existing 406 provider and all other 410 inputs. Review the
shared and ordered configuration links with the frame and placement
checks, compare both interfaces to 410 and update the reviewed pair
digest in shared-unwind251.py. Install the new control in libraries
and all four corresponding links in runtime/documents. Repeat the
410 integrated build, launcher check and ISO verification.

Only libconfigmgrlo.so changed among 3227 files. The shared and
ordered links each added 43912 read-only data bytes and 376 bytes
of code. The dynamic relocation table, GOT, writable data and
.data.rel.ro sizes stayed unchanged. The packaged library grew
from 515104 to 562876 bytes. All 230 images, 16 SDK dependencies,
six launcher cases, diagnostic and error propagation checks passed.
The verified ISO manifest SHA256 is
63ba82d355fc690fa126102825da5bbdba1ec1c78b218c5323b2c76a5753db34.
Measure the trade between immutable pages and heap in the next
integrated guest workload. SPARC runtime savings remain unverified.

### Read-only configuration access across all editors (412)

Apply config-node-build251.sh to the complete 411 lists with mode
config-access. The overlay changes the shared configuration provider.
Enumerate the member directory in its existing order, then include
valid pending entries in transaction order. Size the result once.
Name and property existence tests use the directory and the transaction
without acquiring a child. Keep wildcard locale selection on getChild.
Plain value reads may share frozen defaults. Writes and descriptor
resolution still detach. For object reads use the resolved node when
acquiring the child so a second search is unnecessary.

Use the 411 sanitizer recipe, including the configuration overlays,
invalid field, missing provider, sequence, registry word and branch
tests. For a paired access check run check-schema-branches251.sh with
the matching lists and a directory of its 31 sanitized objects. Pass
the absolute 411 installed registry for arguments three and four and
use unused access prior as the final three arguments for 411. Repeat
with unused access current for 412. Use separate object directories
and compare access-order.log byte for byte. The driver uses temporary
in-process contexts. It removes the existing PresenterScreen job
before testing the empty set and commits the test transactions.
Leaving the job removal pending in the initial control fixture caused
a sanitizer leak report. Both completed transactions passed. Abandoning
pending updates remains a separate lifecycle question.

The 1724 ordered lines matched across initial and repeated queries,
empty, inserted, renamed and removed entries, changes before and after
commit, localized labels and drawing settings. Ten rounds listing
and checking all 243 filters and 185 types required 9820 and 7500
allocations respectively on 411. Both required 10 on 412, one result
sequence per round. Querying the drawing settings detached 11 default
properties on 411 and zero on 412. Changing the Calc overlay flag left
the Writer default unchanged.

Run bench-filter-fields251.py with the two native test-discovery
binaries, each followed by the same 411 registry path. Across ten
alternating pairs requests fell from 4667 to 3793. Median process
CPU time went from 6.549 to 5.0895 ms. Both retained 144598 additional
allocated bytes in this test. Run bench-branch-data251.py in the same
argument order with test-branches and the native program directory
on LD_LIBRARY_PATH. The Writer, Calc and Impress configuration cases
retained the same node counts and showed no additional live bytes
on repeat. These measurements are from native sanitizer fixtures.

Repeat the 411 document link, pair review and package procedure with
the 411 inputs and the four rebuilt configuration links. Exports,
strong and weak imports, and dependencies matched. Only libconfigmgrlo.so
changed among the 3227 files. Its code grew by 1596 bytes, and the
packaged file went from 562876 to 562868 bytes. The 230 images,
16 SDK dependencies, six launcher checks, diagnostics, failure
propagation and ISO verification passed. Manifest SHA256 is
8fe1da1ca5beaf6b90d5e7f78f58514c9bf19e9c646e07c4d53884db28ff375e.
Guest CPU, paging and physical performance remain unverified.

### Shared service name storage and compact registration links (413)

Every 409 launch reserved 36864 bytes for service names and 16384
for registration slots. Generate an immutable directory of the 1471
unique ASCII spellings in the two packaged XML files. XML continues
to determine all registrations, constructors, origin information,
singleton behavior and provider order. A name in the directory alone
cannot open a provider. The directory has 125 shared dotted prefixes
and 1024 buckets. Compare full names on every match. Keep other names
as owned OUStrings, including Unicode, embedded zeros and long names.

Use three 16-bit fields for a common registration. The unused owner
value 3 marks a full-width record in the extension vector. The other
two fields then hold its 32-bit index. Preserve the original collision
chains, reversal order, duplicate checks, retirements and expansion.
Only a requested implementation acquires a live entry.

#### Build and independently check the service registry

Repeat the 407 registry-unwind251.sh command with the 408 headers.
Supply the base libreoffice/program directory as the eighth argument.
Keep service-catalog.inc and service-names.py in the parent directory
of media251. The original service manager remains the control input.
The helper build requires the exact catalog source before replacing
its private representation. Rebuild all 26 units in both modes.
The control objects reproduced the original ordered inputs. Compared
with 412 only servicemanager.o changed among the 26 trial objects.
The baseline helper and all non-helper registry libraries matched.

Run check-helper-literals251.sh as in 407. The native test matched
337 types and 592 members. For check-service-catalog251.py set
CPLUS_INCLUDE_PATH to the configured workdir_for_build/UnpackedTarball/boost.
Use the installed program path and --bench. Run the 412 version of
the check separately on the same two registries without --bench.

Both sanitizer fixtures matched 871 implementations, 1963 registrations
and 5868 constructor bytes. Checks include forced collisions, provider
order, duplicate rejection, wide names, missing lookups, repeated
access, removal and full expansion. The candidate also exercised
70000 extended records and a partial catalog with reordered aliases.
It checked that an empty catalog resolved none of the packaged names.

The cost fixture uses the normal length-seeded name hash and both
catalog implementations in separate native -Os executables with the
same decoded records. Alternate process order in ten pairs of 100
trials each. After the 29 singleton owners, use a fixed stride of 89
over the registration order for 100 requests, skipping singleton keys.
Both opened 114 implementations total. Ten repeat passes and 1000
absent lookups opened no more. Median CPU times in microseconds follow.

| Operation | Control | Shared names |
| --- | ---: | ---: |
| Registration and ordering | 376 | 299 |
| Singletons | 37 | 37 |
| First requests | 70 | 71 |
| Ten repeats | 107 | 109 |
| 1000 misses | 51 | 51 |

The host adapter uses standard strings and mock origins. These timings
exclude XML decoding, component construction beyond catalog entries,
library loading, storage and Solaris paging.

#### Integrated SPARC package

Use the reviewed registry links in the 412 input tree. Update the
helper digest after checking exports, imports, versions and dependencies.
Reject a stale input in each of the four positions. The stage verifies
the encoded text, prefix offsets and bucket offsets against the final
registry names in big-endian order. The base and installed inputs yielded
the same directory. Altered XML names, a reversed text pool and the
old helper were rejected. Replaying check-service-startup251.py on the
409 capture reproduced the previous report exactly. In the new storage
trace fixture, changing any one of the six fields was rejected.

For these inputs the name vector reservation falls by 36864 bytes,
the inline prefix directory by 1024 and the slots by 4096. The three
immutable tables occupy 37715 bytes. The SPARC shared link added
37720 read-only data bytes and three relative relocations, and lost
268 bytes of code. The installed helper grew from 878320 to 912840
bytes. All 638 definitions, 217 strong imports, eight weak imports
and 16 dependencies matched. Only this library changed out of 3227
files. The 230-image audit, SDK checks, six launcher cases, diagnostics,
failure propagation and ISO verification passed. Manifest SHA256 is
37b06690eda8ebbfc11ba6a1962c5e957c88396e9e5b009a34dbafa33e7449d1.

The 41984 bytes of avoided private storage are a layout calculation.
Reading the packed names can fault in the entire dictionary. Verify
actual capacity, live services, first use, CPU and paging in the next
integrated SS2 run. No hardware measurement has been made.

### Integrated SS2 measurement of builds 410 through 413 (414)

Repeat the 409 procedure with the 413 package and 409 control. All
3227 files verified before shutting down the 64 MiB installer. Run the
three editors separately on a 16 MiB QEMU SPARCstation 2 with Solaris
2.5.1, CDE, eight-plane X and a disk throughput limit of 4194304 B/s.
The disk cap does not reproduce physical SCSI latency. Keep the build
idle. Use report-suite251.sh --host-context with the two matching UFS
maps and captures. The trace matched 31 phases and 271 file records.

Reads and writes cover the guest and include swap and read-ahead.
CPU, major faults, peak sampled resident memory and peak sampled heap
extent refer to LibreOffice. The editor rows describe build 413.

| Run | Read MiB | Swap read MiB | Write MiB | CPU s | Major faults | Peak RSS KiB | Heap extent KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 392 | 1301.141 | 284.781 | 216.066 | 106.392 | 156255 | 9756 | 4248 |
| 409 | 1222.164 | 265.547 | 203.593 | 99.506 | 145088 | 9496 | 4112 |
| 413 | 1226.608 | 261.281 | 200.692 | 98.241 | 145740 | 9516 | 4008 |
| Calc | 415.392 | 85.945 | 66.838 | 30.459 | 49242 | 9516 | 3168 |
| Writer | 390.129 | 81.211 | 61.318 | 31.375 | 45884 | 9448 | 3176 |
| Draw | 421.088 | 94.125 | 72.536 | 36.407 | 50614 | 9460 | 4008 |

Against 409, heap extent fell by 120, 128 and 104 KiB respectively.
Peak RSS increased in all three. Launch and reopen together read
824.285 MiB, up 0.256 MiB. Interaction read 156.710 MiB and saving
read 86.524 MiB. Each launch window took 116.22 to 152.81 host
seconds including automation and settling. No QEMU page-ins or host
swap-out were observed during these windows.

Compare the calc-down and calc-back rows from compare-cost251.py.
Together they read 12232 KiB versus 6887 KiB. Additional reads
included 1788 KiB of swap, 880 KiB of soffice.bin, 832 KiB of
libXm.so.3 and 620 KiB of libsclo.so. Major faults on return
increased from 76 to 565. With visual-nav251.py --settled, the first
recurring exact viewport samples for Page Down and return appeared
at 2.039 and 2.046 seconds in Calc, 1.028 and 0.513 in Writer and
1.016 and 0.517 in Draw. Calc previously took 1.534 and 1.027 seconds.
Samples are about half a second apart. Recheck the regression before
assigning it to a particular code change.

#### Cost of moving names out of private storage

From lo-replay/ss2-16, run check-table-reads251.py and then
table-reads251.py TREE MAP VM using the 413 installation tree, UFS
map and guest capture. The tool reconstructs the five big-endian
tables and requires a unique match within each library's read-only
data. It splits sectors at the actual table boundaries and checks
each library against compare-cost251.py and startup-reuse251.py.
The fixture checked 1536 byte positions and rejected four invalid
maps, including a duplicate sector masking an equal-sized gap.
The 409 tree failed the table match as expected.

Across the six launches the 81627 bytes of tables accounted for
3.593 MiB of reads, including 3.126 MiB repeated within a launch.
All six launches used zero private bytes for packaged service names.
The installation as a whole read 507.356 MiB, including 371.605 MiB
repeated versus 367.503 in 409. Repeated read-only data rose from
54.736 to 58.305 MiB. Table overlap includes read-ahead. It does
not establish the net cost of the change or measure live memory.

All 17 content probes passed. Calc retained 21, the doubling formula
and 42. Writer retained two paragraphs on two pages and Draw retained
its 24 pages. Preview checks passed. Of 25 captures, 21 matched 409
exactly. The remaining four Writer differences fit 2 by 16 pixel
rectangles consistent with the caret. Each launch expanded two of
428 indexed entries and touched zero of 14 deferred defaults.
Ordinary use passed the deferred provider checks. This run covers
neither first use of optional providers nor physical hardware.

### Share variable-sized UNO methods across desktop and editor objects (415)

Run the 408 and 409 procedures from their original full symbol links.
The profiled desktop input must include changes through 400. Use the
complete generated sources from the desktop-objects251.py build.
For the three editors use the original lists and section orders from
409 before type substitution. The comparison package is 413.

On SPARC, GCC can specialize one inline method into many local
functions with the same name and different lengths. The old selection
by name and length missed all 23 local XPropertySet getters remaining
in the 413 desktop. Their code totaled 86940 bytes. Matching the
413 launch trace against the executable text digest and function
intervals placed 722372 repeated read bytes in those intervals,
including read-ahead. This does not establish execution counts.

Match local scalar clones by name for source selection and retain
each individual length for mapping to the contributing object.
Exclude ambiguous aliases and preserve the dedicated native and
data compilation recipes. Never substitute code or relocations from
a different function. Use the original C++ definitions and let the
linker choose shared inline definitions.

#### Build controls and ABI checks

An initial private experiment used -fno-ipa-sra on the selected
translation units. It changed the dynamic symbol contract. The
desktop gained 244 entries and lost five. Writer, Calc and Draw
gained 66, 54 and 22 respectively. Calc lost three and Draw lost
one. Discard these links.

The selected build retains the 84 private bootstrap headers and
applies the GCC noclone attribute at six definition sites in the
private copies of Sequence.hxx, Reference.hxx, interfacecontainer4.hxx
and instance.hxx. Only the selected compilations see these files.
Removing the attributes reproduced each original header byte for
byte. The staged SDK and upstream headers are unchanged.

Use the 408 and 409 commands for type-desktop251.py and
type-editors251.py. The desktop recipe now regenerates the seven
changed source files and configuration header for comparison and
checks DocumentMetadataAccess.cxx before compiling. Check against
the 393 version that supports non-seekable streams. The full build
and selected builds use the same menu wrapper include paths.

Two older scratch snapshots failed to reproduce compbase.o and
DocumentMetadataAccess.o. Restore the source overlays using the
367 procedure updated through 400, including the command table.
Check the regenerated metadata and command definitions against 393
and 400 respectively. Tests rejected a changed configuration cache
header, component lookup source, metadata source and static helper
definition. The source export lacks Git revision metadata.

For this comparison reuse controls only after comparing all 834
desktop and 332 editor objects byte for byte with the originals.
The compiler command pairs differed only by the two private include
paths after normalizing output names. Replay each original and new
editor link under both visibility maps. The six original links
reproduced exactly. The six new links kept dependencies, imports,
exports and dynamic symbol contracts.

| Editor | Objects | 413 text bytes | 415 text bytes | Repeated local bodies before | After |
| --- | ---: | ---: | ---: | ---: | ---: |
| Writer | 140 | 14065200 | 14031172 | 114 | 22 |
| Calc | 94 | 12636540 | 12607160 | 100 | 34 |
| Draw | 98 | 5046760 | 5005840 | 68 | 9 |

Counts use the expanded selector for both sides. They include all
members of each family with at least two eligible local definitions.

#### Combined link

Repeat the independent desktop control and class-runtime251.sh
procedure in 408. Verify control.sha256 contains these digests.

    14fa72ed77e9dbaced2aa25d93841e3da7f296078dc627b351a94606ae95c440  control/soffice.bin
    2784706b83fcc5f568b4cf1bcdd10b7c8a5f3df7ebbf2f346790953ce021d6e9  control/libsofficeapp.so

The stripped trial executable has SHA256
265695cc55624d8bc24cc68826b2ea755db2c57c7ce8942427cb6f8e55efcea9.
The desktop links retained all 17842 and 17851 dynamic symbol
entries respectively, checked by name, binding, type, visibility,
definition status and version. The desktop text section fell from
36544836 to 35835040 bytes. Total text in the desktop and the three
raw editor libraries fell from 68293336 to 67479212 bytes. Read-only
data size was unchanged. The eleven nonempty desktop compiler logs
matched the original diagnostics after normalizing source paths.

From media251 run the following check using each desktop's matching
full exec symbol image. The old selector fails the mixed-length
control. Passing the old build twice also fails.

    python3 -IB check-type-desktop251.py "$program413/soffice.bin" "$full413" \
        "$program415/soffice.bin" "$full415"

The expanded selector counted 131 families and 1312 local bodies
occupying 470368 bytes in 413, and 76 families and 424 bodies
occupying 45876 bytes in 415. The 23 different local sizes for
XPropertySet no longer formed a repeated family. The test rejected
both swapped symbol images. These sizes are included in the total
text figure and cannot be added again as separate savings.

Repeat the three lookup passes from 409, checking the existing
placed libraries first. Use the 413 control inputs to generate the
plain package with the 408 switches. Replace the desktop pair and
all three editor variants, reproduce the plain package, refresh the
exact name order and run the normal ss2 stage.

The name refresh moved 3435 offsets. The desktop map verified
73980 contributions against the installed executable. All 61 changed
images retained dependencies, SONAME, definitions, strong and weak
imports and file modes. Only the desktop and three editor files
changed length. The total installed reduction was 866168 bytes.
The 230-image audit, 16 SDK dependencies, six launcher cases,
diagnostics, failure propagation and 3227 ISO file checks passed.
The manifest SHA256 is
9684abc92296389c6ee6dff110b62a4362f8cf75f221b54d77700a0d85a57ea2.

#### Navigation comparison for the next guest run

Use compare-cost251.py with the corresponding UFS map and
visual-nav251.py --settled for the first recurring exact viewport.
The six earlier 16 MiB SS2 captures show substantial variation on
return from Page Down in Calc. The readings below include read-ahead.
Wall observations are sampled about every half second.

| Build | Return major faults | Return read KiB | First recurring sample in seconds |
| --- | ---: | ---: | ---: |
| 392 | 94 | 788 | 1.526 |
| 395 | 229 | 2009 | 1.532 |
| 400 | 84 | 760 | 1.027 |
| 407 | 502 | 5003 | 2.044 |
| 409 | 76 | 2386 | 1.027 |
| 413 | 565 | 5061 | 2.046 |

The two slower returns include a run predating the registry tables.
Only 1584 read bytes on the 413 return overlapped the selected
desktop clone families. Recheck navigation separately from startup.
Build 415 has no new guest or physical measurements yet. Do not
infer runtime memory, latency or paging savings from link sizes.

### Lossless runs for disk-backed Draw thumbnails (416)

The 342 navigation log showed eight to eleven colors for all 24
writes and 17 reads. Each 95 by 123 preview occupied 12741 bytes
of indexed cache storage, including 1024 bytes for a full palette.
Peak retention was 114669 bytes. The 405 allocation trace separately
showed seven live 11685-byte pixel buffers. Neither measurement
includes every cost of rendering or keeping a document open.

Keep the original native words for the colors actually used. Store
each run as a length minus one and a literal palette index. Runs can
span rows. They stop at 256 pixels and the next run starts immediately.
Keep at most 512 pairs in scratch storage. On the next run expand
the prefix once into literal indices and finish in that representation.
The existing eligibility check requires more than 1024 pixels, so the
two lengths are unambiguous. Validate the length, decoded pixel count
and palette references before exposing a restored index. Offscreen
entries still release their live pixels. The disk block allocator,
high-color storage, document export and visible range are unchanged.

#### Reproduction

Use the 341 source as the control in a control subdirectory. In each
directory regenerate the source with preview-demand251.py and the
same pages251.list. Compile SlsBitmapCache251.cxx under its original
basename using the command in preview-demand251.sh and the matching
ui-flags251.sh. Use the desktop251 Python module path from 415 for
the linker. Supply the 415 editor directory with its exact response
and order files, the 341 map directory and the directory containing
the 415 raw and visible trial links.

    python3 -IB check-preview-index251.py SlsBitmapCache251.cxx
    python3 -IB check-preview-storage251.py
    python3 -B preview-index-link251.py "$tables303" "$editors415" "$preview341" "$links415"

The control matched both the 341 source and object byte for byte.
The two stripped control links matched 415. The trial retained the
dependency and symbol contracts under both visibility maps. The
sanitized host tests passed for 16 color and format combinations,
four sizes, five exclusion or error cases, and 511, 512 and 513 runs.
The solid 95 by 123 example required 96 bytes of disk payload. Wrong
run totals in either direction, invalid colors, odd and oversized run
lengths, truncated records and missing blocks were rejected. These
are host tests with stand-ins for the native bitmap and DIB codec.

Repeat the three lookup passes and integrated ss2 stage from 415.
Only libsdlo.so changed in the installation. It grew by 600 bytes
and retained the previous SONAME, dependencies, definitions, strong
and weak imports and file mode. The audit covered 230 office images,
16 SDK dependencies, six launcher cases, diagnostics and error
propagation. All 3227 files verified on the ISO. Manifest SHA256 is
f82edaaece25e2f78a1115dcced98b9dd1abc9f65f71623fae354bdf7e99f267.

For the separate 64 MiB development run use preview-trip251.sh as
in 342. The --runs check accounts for individual variable-sized
additions and retirements and requires at most nine live previews
for this screen and fixture. The 342 trace passed --indexed and
failed --runs as expected. Compare the 16 MiB workload separately
against 413. Cache payloads do not measure filesystem traffic or RSS.

### Integrated SS2 measurement of builds 415 and 416 (417)

Verify the 416 manifest from the ISO and the private UFS installation.
All 3227 files passed. Use the same installed base with separate fresh
overlays. Run one guest at a time under QEMU with Solaris 2.5.1, CDE,
eight-plane GX and a 4194304 B/s disk throughput limit for each test.
A throughput cap does not reproduce the latency of physical SCSI.

#### Draw navigation at 64 MiB

Run preview-trip251.sh with the 24-page fixture. Compare the full RGB
frames named first, out8, out16, last, back16, back8 and return with
342. All seven matched exactly. Both runs rendered 24 thumbnails once
each and issued 24 writes and 17 reads. Each image used eight to eleven
colors. The normal pool retained zero bitmap bytes and the compactor
never started.

| Cache counter in bytes | 342 | 416 |
| --- | ---: | ---: |
| Live storage per thumbnail | 12741 | 292 to 316 |
| Peak retained bitmap storage | 114669 | 2772 |
| Record payload per thumbnail | 11717 to 11729 | 252 to 276 |
| Total written | 281332 | 6360 |
| Total read | 199281 | 4488 |

The cache counters exclude temporary rendering, allocator overhead
and disk block rounding. Initial rendering still produced 46740 bytes
per page. Busy or high-color images can cost much more. This test
measures the preview cache on the development guest only.

#### Application workload at 16 MiB

Repeat 414 with the 413 control and the 416 package, including the
matching UFS maps and report-suite251.sh --host-context. Solaris
confirmed 16 MiB and eight display planes. All 31 phases and 269 file
records matched. Guest reads and writes cover the whole system and
include swap and read-ahead. CPU, faults, peak sampled RSS and heap
extent cover LibreOffice. The editor rows describe 416.

| Run | Read MiB | Swap read MiB | Write MiB | CPU s | Major faults | Peak RSS KiB | Heap extent KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 386 replay | 1355.002 | 301.113 | 231.122 | 182.307 | 158815 | 9360 | 4360 |
| 413 | 1226.608 | 261.281 | 200.692 | 98.241 | 145740 | 9516 | 4008 |
| 416 | 1245.530 | 267.340 | 202.882 | 100.450 | 148211 | 9448 | 3928 |
| Calc | 414.886 | 86.289 | 66.576 | 30.700 | 48589 | 9368 | 3184 |
| Writer | 393.998 | 82.914 | 60.280 | 31.569 | 46981 | 9448 | 3176 |
| Draw | 436.646 | 98.137 | 76.025 | 38.181 | 52641 | 9336 | 3928 |

Against 413, the six launches read 849.791 MiB, up 25.506 MiB.
Interaction dropped from 156.710 to 154.290 MiB and saves from
86.524 to 82.121 MiB. Reads from the installation during launches
totaled 516.737 MiB including 381.893 MiB repeated within a launch.
Repeated text reached 194.46 MiB versus 188.61 previously. This
comparison found no net paging improvement from the smaller build.

Launch windows ranged from 116.95 to 184.97 host seconds including
automation and settling. No QEMU page-ins were observed. The host
swapped out 1437.81 MiB during the three initial opens combined and
zero during the reopens. The 413 launch windows recorded no host
swap-out. These runs cannot isolate code effects on latency or CPU.

Calc Page Down and return read 4741 KiB versus 12232 in 413. Return
faults fell from 565 to 80. The first recurring viewport samples
appeared at 1.535 and 1.028 seconds for Calc, 0.518 and 0.510 for
Writer, and 1.029 and 0.518 for Draw. The sampling interval was
about half a second. The earlier 409 run also had a fast Calc return.

All 17 content checks passed, including save and reopen. Calc kept
21, the doubling formula and 42. Writer kept both paragraphs on two
pages and Draw kept the edit and 24 pages. All seven Draw preview
columns matched. Of 25 frames, 19 matched 413 exactly. The remaining
differences were confined to five 2 by 16 rectangles in Writer and
one 2 by 17 rectangle in Draw, consistent with the caret. The ordinary
deferred-provider checks passed. Optional first use and physical
hardware remain unverified. All three guests were closed and their
private disk overlays retired after validation.

### Refresh executable and editor code placement together (418)

The 416 guest trace contained 194.46 MiB of repeated .text reads
within the six launches. Of that, 85.78 MiB came from soffice.bin.
Only 1365764 repeated bytes overlapped the 118 remaining stock
CxxObject inputs seen by the launch trace. Keep the existing compiler
settings. In the 2817 ordinary C++ inputs reviewed, 2586 referenced
the shared stack guard. Fixed desktop addresses do not imply that
external data can be bound statically.

#### Diagnostic build and trace

Use the unchanged 416 ISO. Recheck all 3227 files on a fresh private
UFS overlay and follow 327 for a 64 MiB, eight-plane SS2 guest, CDE,
Solaris 2.5.1 and a disk limit of 4194304 bytes per second. The QEMU
plugin is the 327 build of the unchanged executed251.c. Derive the
bounds from the installed .text. For this image the arguments after
phase=phase52 were windows=visits327,low=187120,high=23b3dc0.

The trace ended with 987941 block records and zero drops. All 31
operation labels matched. Use counters(vm,curve_ram=64) on the
diagnostic and counters(vm,curve_ram=16) on 416 in compare-suite251.py.
Its default comparison correctly refused to compare the different
memory sizes. Run saved, samples, check_render and check-preview-pixels251.py
separately. All 17 content probes and seven preview columns matched.
Of 25 frames, 23 matched exactly. The two differences in Writer fit
2 by 16 pixel rectangles. The instrumented run supplies no timing,
paging or resident memory comparison.

#### Regeneration and integrity

Use the matching 415 class-runtime251.sh profile and linked directory,
the 416 editor response and ordering files, the raw module maps before
lookup placement and the installed program. Preserve the raw control
and trial directories and their maps. From media251 run

    python3 -IB check-window-order251.py
    python3 -IB ../ss2-16/check-windows251.py "$program/soffice.bin"
    python3 -IB desktop-windows251.py arrange "$program/soffice.bin" \
        "$prior/linked" "$prior/desktop/profile" "$vm" "$out/order.ld"
    for lib in libsclo.so libswlo.so libsdlo.so; do
        python3 -IB editor-windows251.py arrange "$program/$lib" \
            "$raw/$lib.layout" "$scripts/$lib.ld" "$vm" "$out/$lib.ld"
    done

The desktop used 208719 verified block locations and 12555977
entries across 7056 intervals. A repeated block contributes its first
entry within each interval of 32768 block entries. Exchange equal-sized
inputs with identical operation sets only when wholly contained in
4 KiB pages. Count split inputs at their original entry offsets and
include neighboring pages in the 8 KiB score. Leave the four private
class runtime objects to their own link. Keep the data order intact.

The module model uses operation masks because the fixed interval range
excludes dynamically loaded code. Require matching fingerprints of
at least 16 bytes at a unique text offset and evidence from both
launches. Two load addresses matched Calc and one each matched Writer
and Draw. A system-wide trace does not establish process identity or
execution of every instruction in a block.

| Image and metric | Calc 4 KiB | Writer 4 KiB | Draw 4 KiB |
| --- | ---: | ---: | ---: |
| Desktop interval sum | 96070 to 92479 | 62054 to 58983 | 201314 to 193436 |
| Desktop first launch | 818 to 792 | 766 to 745 | 963 to 941 |
| Desktop reopen | 938 to 908 | 877 to 856 | 1015 to 994 |
| Editor phase sum | 2337 to 2112 | 3695 to 3471 | 1273 to 1186 |
| Editor first launch | 375 to 335 | 543 to 519 | 286 to 266 |
| Editor reopen | 508 to 468 | 712 to 679 | 305 to 286 |

Both page sizes passed the interval, distinct, phase, launch and
reopen checks. These are page counts for the same recorded entries.
They do not account for other processes, data access, read-ahead
or the Solaris replacement policy.

Repeat the 415 independent control link and class-runtime251.sh under
a new root with the new desktop/profile/order.ld as the only input
change. Refresh control.sha256 from the independent link before running
class-runtime251.sh. Reuse the exact editor response files and substitute
only their ordering files in both visibility variants from 415 and 416.
Run the module verifier once per editor and variant on stripped images
and their matching GNU maps.

    python3 -IB desktop-windows251.py verify "$prior" "$new"
    python3 -IB check-window-order251.py "$prior" "$new"
    python3 -IB editor-windows251.py verify "$oldImage" "$oldMap" \
        "$oldOrder" "$newImage" "$newMap" "$newOrder"

Both desktop and six editor control links reproduced byte for byte.
The new orders moved 73979 of 73980 desktop contributions, 13600 of
13638 in Writer, all 14741 in Calc and all 6577 in Draw. Section
extents, dependencies and dynamic symbol contracts matched. Checks
covered every exported function including weak symbols, the ELF entry
and DT_INIT. The verifier rejected changes to a strong and a weak
function address, program entry, DT_INIT and contribution size.
The 415 and 418 trial links have identical text, data and BSS sizes.
The refreshed trial soffice.bin SHA256 before staging is
3f7e55639b5325ea4553574349a512a070c68bee92c921f5a73cd6f740e58a88.

Repeat the three lookup passes, plain stages, name refresh and full
SS2 stage from 415. The 61 changed files matched all sizes, modes,
SONAMEs, dependencies, definitions and strong and weak imports. The
audit covered 230 office images, 16 SDK dependencies, six launcher
cases, diagnostics, failure propagation and all 3227 ISO files. The
installation manifest SHA256 is
b7acce6cbc5cb88084b7f944b5acadc126909685aed7ed3a3962703c7960911e.
Run the 16 MiB workload against 416 to measure actual paging.

### SS2 comparison after desktop and editor placement (419)

**Failed Writer rendering. Keep 416 as the last passing reference.**

Repeat the 417 application workload with the 418 manifest. Verify the
3227 files on the ISO and installed UFS tree, then run the Solaris 2.5.1
SS2 guest with 16 MiB, 8-bit GX, CDE and 4194304 bytes/s disk limit.
Use the 416 and 419 captures and their respective UFS maps. Both
compare-suite251.py --check-render and the report-suite251.sh comparison
rejected 419. Keep both failures. The underlying phase and file checks
matched 31 phases and 271 file records.

Calc preserved 21, the formula and 42. All eight frames matched 416.
Draw preserved the edit and all 24 pages. Its seven frames and seven
preview strips matched. Writer saved both paragraphs and both reopened
views matched 416 pixel for pixel. Five of the 17 content probes failed,
all in Writer. Verify the failure with these comparisons at 1152 by 900.

* Compare the RGB crop (181,154,946,650) of Writer Second with Home,
  Back and Save in each run. In 419 the whole crop stayed identical to
  Second on all three frames. In 416 it changed each time. The scrollbar
  returned to the top in 419 while the first paragraph disappeared.
  All three independent page margin checks failed.
* Compare the Writer Second and Down frames against 416. Of 79 and 78
  changed pixels respectively, 78 and 77 went from white to shades of
  red below the second paragraph. Check navigation separately from the
  underline and caret.

This reproduces the symptoms of 239 with the 240 viewsh.o still in the
Writer link. Neither a causal link to code placement nor the cause of
the missed repaint has been established. Retain the original probes
and require a correct return to page one before accepting the build.

For diagnosis only, use the raw measure, combine and metrics functions
in compare-cost251.py with each map and capture. Guest I/O includes
swap and read-ahead. CPU, major faults, peak sampled RSS and heap
extent are for LibreOffice. Editor rows describe 419.

| Run | Read MiB | Swap read MiB | Write MiB | CPU s | Major faults | Peak RSS KiB | Heap extent KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 416 | 1245.530 | 267.340 | 202.882 | 100.450 | 148211 | 9448 | 3928 |
| 419 failed | 1221.569 | 262.562 | 203.036 | 97.228 | 146319 | 9604 | 3920 |
| Calc | 416.354 | 87.535 | 67.401 | 30.590 | 49813 | 9296 | 3168 |
| Writer | 386.674 | 80.941 | 62.424 | 30.668 | 45898 | 9496 | 3376 |
| Draw | 418.541 | 94.086 | 73.211 | 35.970 | 50608 | 9604 | 3920 |

The six launch windows read 831.210 MiB. shared-reads251.py attributed
506.636 MiB to the installation, including 373.498 MiB repeated within
a launch. The ordinary deferred provider checks passed. cpu-windows251.py
--host-context recorded no QEMU page-ins or host swap-out in these
launches. The host did swap out during 416. The runs cannot establish
a speedup. Both test guests exited and their private overlays were
removed. Physical hardware remains untested.

### Direct Writer page jumps and on-demand shape hyphenation (420)

Run apply-source.sh on an extracted tree. For an incremental replay,
run drawing-buffers.py viewport on the 139 Writer source with the
PaintBuffer guard and no 240 viewport edit. The old generator on this
input reproduced the 240 source. Recompile viewsh.cxx with ui-flags251.sh,
the Writer includes from info251.sh before VCL, SW_DLLIMPLEMENTATION
instead of VCL_DLLIMPLEMENTATION, -Os, -ffunction-sections and
-fdata-sections. With the old source the object reproduced SHA256
97798353695d4df24894d609efacdb0c957d5d797d5a6388698da39ae20c9a63.

Replace that object in the 418 list and ordering script for both
visibility variants. The two control links reproduced exactly. The
two new links kept the dynamic contracts and grew by 224 bytes each.
Repeat the three lookup passes from 409. The four original placed
images matched byte for byte. Only Writer changed in this first stage.

    python3 -IB media251/check-writer-viewport251.py "$writerSource"

The 240 code entered the normal scroll path for a 658-unit upward
jump in a 740-unit viewport. The new host dispatch check passed 144
cases. On large vertical moves with fixed dimensions, the unbuffered
window schedules a full paint after changing the origin. Avoid forcing
delivery inside an action or recursive paint. Leave short moves,
smooth scrolling, locked, tiled and double-buffered paths to Writer.
The host check exercises cut points and order, without X pixels.
Repeat the full 419 visual comparison against 416.

The 416 execution trace placed GetBackgroundTextForwarder in phases
23, 28 and 30. In unoshtxt.cxx the background outliner requested the
real hyphenator directly at creation. Use the standard EditEngine
proxy already used by Draw. Keep the fuzzing guard and let the proxy
obtain the service on the first locale or hyphenation operation.

Regenerate desktop-objects251.py changed_sources before the full or
selected desktop build. For this incremental comparison recompile
svx/source/unodraw/unoshtxt.cxx with the 418 profile and original
gbuild command via type-desktop251.py command. Check the original
65788-byte object against the active profile. Substitute the new
50636-byte object, then repeat the independent desktop and class
runtime links from 418. Both symbol contracts matched, with 17842
entries for the control and 17851 for the trial. Trial text decreased
by 188 bytes and exception tables by four. The source export lacked
Git metadata. The control object still matched byte for byte.

    python3 -IB media251/check-shape-hyphenation251.py "$source" \
        "$changed/svx/source/unodraw/unoshtxt.cxx"

The host ASan and UBSan test exercised the real setup and EditEngine
proxy method bodies with a counted manager. Two outliners made zero
initial requests and shared one proxy. Missing service, failure,
retry, repeated locale queries, changed provider state, fuzzing and
shutdown passed. Four stale or unexpected source edits were rejected.
This does not measure a real dictionary or provider startup.

The extended check-service-startup251.py --check-deferred requires
libhyphenlo.so installed and unused in the standard documents.
The 419 negative control failed with 817152 bytes across five Draw
operations. Keep automatic spelling enabled. The observed spelling
calls in the 416 trace included real word checks.

Stage both desktop variants with the new Writer, using the 418 plain
package for the 387 name refresh. The 3435 offset changes passed the
static comparisons. Run the integrated ss2 preset, check-launch251.py
and package-ufs251.py. All 61 changed images kept dependencies, SONAME,
definitions, strong and weak imports and modes. Only soffice.bin and
libswlo.so changed length, by -200 and +224 bytes respectively.
The audit checked 230 images, 16 SDK libraries, six launcher cases,
diagnostics, failure propagation and all 3227 files on the ISO.
Installation manifest SHA256
02c52084feb5adbafbfc730b21f51923b71a7f9445780d28ea89060c3b6b3763.
Guest rendering, first and repeated provider use, paging and physical
hardware require separate validation.

### Integrated SS2 comparison after Writer and Draw changes (421)

Install the 420 manifest from the preceding section in a private
64 MiB setup guest. All 3227 files verified. Shut down and run the
419 workload on a fresh overlay with 16 MiB total RAM, Solaris 2.5.1,
CDE and eight-plane GX at 1152 by 900. QEMU limited disk throughput
to 4194304 bytes/s. Physical SCSI latency remains untested.
Use 416 as the passing control because 419 lost visible Writer text.
Run report-suite251.sh --host-context, the 419 margin and scrollbar
comparisons and check-service-startup251.py --check-deferred.

All 31 phases and 268 file records matched. The 17 original content
checks and seven Draw preview strips passed. Writer showed the first
paragraph again at Home, on return and at Save. All margin and scroll
checks passed. Against 416, all eight Calc and seven Draw frames and
five of ten Writer frames matched exactly. Each remaining difference
occupied a 2 by 16 pixel rectangle consistent with the caret. One
successful cycle cannot exclude a recurrence of the intermittent
repaint failure. Reopening preserved both Writer paragraphs, Calc's
21 and formula result 42, and the Draw edit in the 24-page file.

The installed hyphenation library recorded zero attributed reads in
all three editors, down from 817152 bytes in the failed 419 run.
Spelling remained active. The monitored Calc add-ins, reflection,
metadata, registry providers, database and signing groups also had
zero attributed reads. Real first and repeated hyphenation and a
missing provider still need guest coverage. The 420 manager tests
used host fixtures.

Guest disk counters include swap and read-ahead. CPU, major faults,
peak sampled RSS and heap extent cover LibreOffice. Per-editor rows
cover the 420 workload, one editor at a time.

| Run | Read MiB | Swap read MiB | Write MiB | CPU s | Major faults | Peak RSS KiB | Heap extent KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 416 | 1245.530 | 267.340 | 202.882 | 100.450 | 148211 | 9448 | 3928 |
| 420 | 1319.211 | 295.973 | 217.232 | 103.119 | 158037 | 9724 | 3928 |
| Calc | 429.911 | 92.551 | 69.629 | 32.515 | 51227 | 9724 | 3184 |
| Writer | 425.111 | 92.176 | 66.453 | 32.522 | 51039 | 8640 | 3176 |
| Draw | 464.188 | 111.246 | 81.150 | 38.082 | 55771 | 8888 | 3928 |

Each editor's peak heap extent matched 416. Total reads rose 5.9%
and swap reads rose 10.7%. The six opens and reopens accounted for
47.555 of the 73.681 MiB increase, rising from 849.791 to 897.346 MiB.
Of 536.598 MiB read inside the installation during these windows,
403.599 MiB repeated within a launch. Ranges repeated across all six
accounted for 329.395 MiB, up from 307.426 MiB. Calc's scroll down
and return read 8817 KiB compared with 4741 KiB. Writer's return
read 32 KiB with zero major faults.

The six launch windows lasted 116.61 to 132.78 host seconds each,
including automation and settling. During those windows 420 recorded
no QEMU process page-ins or host swap-out. The host swapped out
during 416. These single runs establish neither a causal explanation
for the regression nor a speedup. Both guests exited and their private
overlays were removed. Physical SPARC qualification remains pending.

### English resource startup and pre-launch memory measurements (422)

The 416 execution trace included Boost.Locale generator, backend and
message loading code. The 420 package contains no .mo files. On an
ordinary Translate::Create cache miss for en_US.UTF-8, check the
requested domain in both en_US/LC_MESSAGES and en/LC_MESSAGES below
the configured resource root. Only two ENOENT results permit a source
domain. Keep the existing locale generator for catalog files, errors,
encoding suffixes, other locales and unsupported paths. Preserve the
textdomain binding, locale information and the original cache. Boost
can discard non-ASCII source bytes without a message facet. Install
a UTF-8 identity facet and let Boost select singular and plural forms.

Use apply-source.sh for a fresh export. For a desktop replay, rerun
desktop-objects251.py changed_sources on the 420 input before
type-desktop251.py. Compare the complete set of generated paths with
the desktop inventory. The earlier count of seven was stale after
the 420 shape change. All nine matched the source replay. Removing,
substituting and adding one path per contributor failed in 27 cases.

For the incremental build, compile unotools/source/i18n/resmgr.cxx
with the original utl recipe and desktop flags. The source export
lacks Git metadata. Its 39308-byte control matched the 420 object
exactly. Substitute the 50204-byte object in a copy of that profile.
Before the independent control and class-runtime251.sh links, from
lo-replay run the following with an unused output path.

    python3 -IB source-messages.py --order "$old/order.ld" "$fresh"
    cp "$fresh" "$profile/order.ld"
    python3 -IB media251/check-source-messages251.py "$source" "$changed" "$hostBoost"

The host test compiles the generated branch with a fixture for the
resource path and cache key, Boost.Locale, ASan and UBSan. Five empty
domains, Unicode, plurals, locale fields and repeat access passed.
Two real msgfmt catalogs in the respective search directories returned
custom text on first use and retained it on a cache hit after removal.
The test checks error and override routing and rejects changed source
anchors and invalid link selectors. The in-place edit and desktop
overlay generated identical resource sources.

An initial emplace edit lost a weak hash lookup export. Retain the
original assignment in both paths. The first unplaced link failed
check-class-runtime251.py at offset 1582880. The two new local
read-only data sections must precede the trial-only class descriptors.
After ordering, all 6602 fixed pointers passed. The control and trial
retained their 17842 and 17851 dynamic symbol contracts. Trial text
grew by 1068 bytes. Repeat the 420 plain stage, name refresh and
integrated SS2 stage using the new trial, control and rebuilt watcher.

    bash media251/watch251.sh "$watchBuild"
    python3 -IB media251/check-launch251.py
    python3 -IB ss2-16/check-usage-reports251.py

Build the watcher in a copy of media251 and supply watch251 as the
native phase watcher before staging. All six launcher cases, unmarked
launch, error propagation and seven reporting tests passed. The 3435
name offsets passed static checks. All 61 changed office images kept
dependencies, SONAME, definitions and strong and weak imports. Only
soffice.bin grew, by 1544 bytes. The separate watcher gained fprintf
and strcmp from libc and grew by 480 bytes. The integrated stage
checked 230 office images, 16 SDK dependencies and 3227 files.
Staged manifest SHA256
f51aa0481c61f052db498450103b8ce20d513c5bcea6c1070d8dc0c9f41b3d16.

For the next integrated English workload, include --check-launch-context
alongside --check-deferred in check-service-startup251.py. Require a
single available251 before the first watch251 sample and source-only
messages251 events for each open and reopen. The short-lived watcher
reads the Solaris physical and available page counters after document
staging and before executing LibreOffice. The counters include that
watcher's own presence. Treat its I/O as part of the launch window.
Older guests lack this sample. Do not infer pre-launch free memory from
the first vmstat row, which includes statistics since boot. Guest
compatibility, provider activity, performance and physical hardware
remain unverified for this build.

### Shared font alias lookup and XML import tables (423)

In the 416 execution trace, GetEnglishSearchFontName and
SvXMLImport::initializeNamespaceMaps appeared in every launch.
The former had entries in 650 execution intervals across the full
workload. That count includes the initial ASCII normalization. It
does not establish how often non-ASCII translation was needed.

Run apply-source.sh on a fresh source export. Use the 422 profile,
including its updated order.ld, for incremental desktop replay.
Regenerate desktop-objects251.py changed_sources. All eleven paths
matched the exact compiler inputs. Recompile unotools/source/misc/fontdefs
with utl and xmloff/source/core/xmlimp with xo as in 422. The source
export lacked Git metadata. Both original objects reproduced byte
for byte at 120636 and 475800 bytes.

    python3 -IB media251/check-startup-tables251.py "$source" "$changed"

Generate a sorted table of UTF-16 names with 16-bit offsets from
the existing initializer. Keep the surrounding font normalization
code and search only on the non-ASCII path. Replace the allocated
dictionary with two immutable arrays. The pinned GCC 15.3.0 library
inserts unique keys in initializer order, retaining the first match.
The host sanitizer fixture compiled the generated search with
std::u16string in place of OUString. It checked 155 original entries,
153 distinct keys, the two conflicting aliases, prefixes, mutations,
embedded zero and absent supplementary characters. It also compared
all 78 XML token triples in source order and the original registration
lambda. The XML maps still have their original ownership and lifetime.

The initial loop lost a weak operator export. Keep its template
instantiation and verify the linker discarded the unused anchor with
the target nm on trial/exec. Repeat the 422 independent links and
stage. Both variants preserved symbol versions and contracts at
17842 and 17851 entries. All 6602 class pointers verified. The two
lookup tables occupy 5652 and 612 bytes. XML registration uses
936 bytes of constant triples.

| SPARC link measurement in bytes | 422 | 423 |
| --- | ---: | ---: |
| Font name function | 12824 | 916 |
| Namespace initializer | 11792 | 708 |
| Desktop .text | 35835920 | 35810960 |
| Desktop .rodata | 4496176 | 4499904 |
| Desktop .got | 90156 | 89544 |

These function sizes exclude separate helper bodies. Neither linked
section sizes nor execution interval counts measure resident memory.

After the 3435 name offset refresh, run stage-integrated251.py ss2,
check-launch251.py and package-ufs251.py with --iso. All 61 changed
ELF files preserved dependencies, SONAME, exports, strong and weak
imports and modes. Only soffice.bin changed size, from 49229616 to
49209800 bytes. The host checks verified 230 office images, 16 SDK
libraries, six simulated launches, error propagation and 3227 ISO
files including execute bits. Installation manifest SHA256
ca64884b4499cadf9bbd0d517cc406ba099baf119331dd2172b5916f1fa8a9d3.
Use the 422 launch context check with the next integrated workload.
Guest rendering, CPU, RAM, paging and physical hardware remain open.

### Construct shared drawing attributes on demand (424)

The 416 execution trace reached the 24004-byte drawing package
constructor during all six launches. The original array constructed
249 default values, plus two border items initialized separately.
Three more entries require per-pool values. Preserve the latter five
paths and defer only the 249 constructor expressions. The 254 IDs,
slots and flags stay available to every pool from registration.

Run apply-source.sh on an extracted source tree or regenerate
desktop-objects251.py changed_sources before the desktop build.
The separate-library source pass uses SVL_DLLPUBLIC for the new
registration function. The merged SPARC executable hides the same
function. The two generated pairs matched apart from visibility.
Only the merged configuration was linked. The package publishes
the stable item array once. The item pool checks the record address
and ID together. Cloning, overrides and teardown can then preserve a
static record without forcing its value. Actual reads use the existing
virtual getExistingItemInfo method, with synchronized construction,
publication after success and ownership in the original ItemInfoStatic.
Slot IDs and surrogate flags do not force values. Preserve the user
override when a caller explicitly asks for the underlying pool default.

    python3 -IB media251/check-drawing-defaults251.py "$src" "$changed"
    python3 -IB ss2-16/check-usage-reports251.py

The host fixture compares the generated triples and expanded factory
cases against the original source and checks the separate constructor
paths. It compiles the generated lookup, registration, user override,
copy helpers and cleanup with the actual item information classes,
counted stand-ins for drawing values and a single target pool per
lookup. With ASan and UBSan, the unused case constructed zero of 249
deferred items. Requesting all entries constructed 249, including
a failure and retry, concurrent first requests for one value, and
lookup of an overridden default. A different package with a coincident
ID kept its callback. All counted items were released. These checks
cover lifetime and dispatch. Rendering needs the actual editors.

For the 423 incremental profile, repeat the original recipes for
svx/source/svdraw/svdattr.cxx and svl/source/items/itempool.cxx
with the svxcore, svx and svl command lists. The source export lacked
Git metadata. Both controls reproduced byte for byte at 485504 and
75308 bytes. All thirteen desktop source overlays matched the inputs
used by the compiler. Substitute the two changed objects, keep the 423
order and run the independent links and class-runtime251.sh as in 422.
The trial with separate cases grew .text by 3372 bytes. Grouping
constructors differing only in their typed ID retained compile-time
ID type checks and reduced .text by 3156 bytes against 423. Read-only
data grew by 1560 bytes, BSS by 344 bytes and exception tables shrank
by 1212 bytes. Both symbol contracts matched and all 6602 class
pointers verified.

Repeat the plain and integrated stages, launcher check and ISO
verification from 423. All 3435 name offsets passed the refresh.
All 61 changed ELF files retained dependencies, SONAME, definitions,
imports and modes. Only soffice.bin changed size, decreasing by 5672
bytes. The marked exercise also collects drawing251 at shutdown.
All 230 office images, 16 SDK dependencies, launcher simulations,
eight reporting tests and 3227 ISO files passed. Manifest SHA256
bf5e6f6db3eac7154d20250a8c64fbfcf10361d46664dd2f8f4d6589a06314c5.

Use --check-launch-context and --check-deferred as in 422. For a
package with drawing counters require one valid line for each editor
process. Report the constructed count including any values first
used during save or shutdown. Avoid assigning heap or paging savings
to these counts. Guest and hardware results require separate checks.

### Integrated SS2 workload for 422 through 424 and counter correction (425)

Use the 424 manifest, the 421 procedure and build 420 as control.
Verify all 3227 files and five font caches in a separate installation
step. The measured QEMU SPARCstation 2 reported 16 MiB, Solaris
2.5.1 and eight X planes under CDE at 1152 by 900. Run each editor
separately with a disk limit of 4194304 bytes/s. This limit does
not reproduce physical SCSI latency. Hardware checks remain pending.

The two reports agreed on 31 phases and 270 file records.
compare-suite251.py --check-render passed all 17 content probes.
Calc preserved 21, the formula and 42. Writer retained both paragraphs
and showed the first paragraph on return. Draw retained the edit and
all 24 pages. check-preview-pixels251.py matched all seven preview
strips. All eight Calc and seven Draw frames matched 420 exactly.
Five of ten Writer frames matched exactly, including Home, Back and
Save. Each remaining difference fit a 2 by 16 pixel rectangle
consistent with the caret.

Use compare-cost251.py including the interval before reopen.
Guest reads include swap and read-ahead. CPU, major faults, peak
sampled RSS and heap extent refer to LibreOffice. The last three
rows cover the individual editors in 424.

| Run | Read MiB | Swap read MiB | Write MiB | CPU s | Major faults | Peak RSS KiB | Heap extent KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 395 | 1256.744 | 273.734 | 210.329 | 102.064 | 149555 | 9640 | 4224 |
| 409 | 1222.164 | 265.547 | 203.593 | 99.506 | 145088 | 9496 | 4112 |
| 413 | 1226.608 | 261.281 | 200.692 | 98.241 | 145740 | 9516 | 4008 |
| 420 | 1319.211 | 295.973 | 217.232 | 103.119 | 158037 | 9724 | 3928 |
| 424 | 1209.954 | 263.855 | 199.498 | 98.931 | 142880 | 9784 | 3912 |
| Calc | 404.323 | 85.531 | 66.312 | 30.550 | 47600 | 9784 | 3160 |
| Writer | 391.062 | 82.570 | 60.132 | 31.615 | 45752 | 9324 | 3168 |
| Draw | 414.568 | 95.754 | 73.054 | 36.766 | 49528 | 9484 | 3912 |

The six launches read 822.545 MiB versus 897.346 in 420. Within the
installation, shared-reads251.py attributed 495.277 MiB and 362.079
MiB repeated within a launch, down from 536.598 and 403.599.
Repeated executable text accounted for 182.51 MiB, dynamic names,
symbols, hashes and versions for 71.22 MiB and read-only constants
for 57.76 MiB. The repeated total in 409 was already 367.503 MiB.
The smaller heap has not produced a clear reduction in peak RSS.
Swap reads still exceeded 413 by 2.574 MiB.

report-suite251.sh --host-context recorded 807.63 host seconds
combined for open and reopen versus 743.27 in 420. Draw reopen grew
from 116.61 to 176.85 seconds. The windows include automation and
settling. Neither run recorded host swap-out or QEMU page-ins during
launch. First recurring viewport samples on page down and return
were at 1.527 and 1.026 seconds for Calc, 0.515 and 0.508 for Writer
and 1.028 and 0.509 for Draw, sampled about twice a second.
These single runs cannot isolate the effects of individual changes.

check-addins251.py --ordinary and check-service-startup251.py
--check-deferred passed. The six monitored groups recorded zero
attributed reads. Each launch expanded two of 428 indexed definitions.
Optional first use and missing-provider handling need separate checks.

The combined --check-deferred --check-launch-context check **failed**.
Both Writer logs lacked drawing251. Preserve the failure with both
the original checker and the updated one. The updated checker reports
all affected launches before failing. The available memory samples
before open and reopen were 1068 and 588 KiB for Calc, 568 and 872
for Writer and 884 and 752 for Draw. These are Solaris snapshots.
Calc constructed 88 and 14 of the 249 values, Draw 118 and 48.
Writer's counts are unknown. No memory saving is inferred from them.

The 424 counter lived in the drawing package destructor. An editor
that never registers that package cannot emit its count. In 425 the
first item pool registration arms an exit check for marked runs
without invoking drawing code. Only a process that never registered
the package can report it as unregistered. A registered package
still has to emit its actual count. Missing or conflicting events
remain errors. Repeat both host tests from 424. The sanitizer
fixture exercises two unrelated pools without a drawing package,
a registered package with zero requests and all 249 values, with
marks both enabled and disabled. All cases and eight reporting
tests passed.

Repeat the two 424 object recipes, links and class pointer checks
against the 424 package. The source export lacked Git metadata.
The original objects reproduced byte for byte. Both changed sources
matched the compiler inputs. The 17842 and 17851 symbol contracts
matched and all 6602 pointers verified. The trial executable grew
296 bytes including 224 bytes of text. The guest results above
predate the counter change. Verify it in the next integrated run.

Run the plain and integrated stages, refresh all 3435 name offsets
and run check-launch251.py as in 423. Both stages materialized
3227 files. Checks covered 230 office images, 16 SDK dependencies,
six simulated launches, diagnostics and error propagation.
The 425 installation manifest SHA256 is
0290bb8ddfb2837fd043896d18d4b2b93cc009f96cb1bfe119beb5851b7057ce.
Both 424 guests were closed and their private disk overlays retired.

### Shared allocation code and compact mandatory layers (426)

In the six 424 launch windows 292.076 MiB of repeated installation
reads came from sectors reread in every window. The configuration
provider accounted for 14.004 MiB of that overlap. These are sector
observations including read-ahead. The 405 allocation trace also
identified separate page allocations for node types and directories.

Apply config-node-build251.sh in config-pages mode to the complete
412 tree. Use compact251.hxx from this revision. Share the allocation
methods across five kinds of nodes, directory entries and directory
pointers. Preserve each pool's lock, page directory and free lists.
Advance the page cursor in bytes. Computing the offset with a variable
multiply introduced a new .umul import in the shared and ordered
SPARC links and failed the import comparison.

Storing every mandatory layer separately added 57 initial requests
in the native filter benchmark and failed its allocation check.
Instead, use five bits in the common header for layers 0 through 29
and two sentinel values. Preserve out-of-range layers in the existing
auxiliary storage, independently of wide node layers and deferred
branches. The SPARC compiler measured GroupNode at 44 bytes versus
48 and SetNode at 60 versus 64. To reproduce, declare byte arrays of
sizeof each class with the config-node-build251.sh compilation flags
and check their decimal sizes with the target nm -S -t d. Node,
PropertyNode, LocalizedPropertyNode and LocalizedValueNode remained
16, 28, 36 and 28 bytes respectively.

Compile check-compact251.cxx with both headers using C++17, -O1,
-pthread, -fsanitize=address,undefined and -fno-sanitize-recover=all.
Both kept eight pages after sparse release and drained the pool.
Checks covered alignment, partial pages, map swaps and concurrent
allocation and release. Repeat the 412 native provider checks with
the 411 registry and use access current on both providers. Both runs
passed the mandatory layer and clone tests, including wide and negative
layers, reset, descriptions and finalization. All 1724 access lines
matched. The field, missing-provider, override, registry word, key,
sequence and deferred branch checks passed.

Run bench-filter-fields251.py --groups with both native test-discovery
binaries and the same registry. Across ten alternating pairs, the
initial allocation requests fell from 8064 to 8061. Discovery stayed
at 3793 requests. The median CPU time rose from 5.3505 to 5.529 ms.
The populations stayed at 922 initial and 3474 expanded properties.

| Native live allocation bytes | 412 | 426 |
| --- | ---: | ---: |
| Initial | 523654 | 513590 |
| Discovery | 668252 | 658188 |
| Expanded | 916705 | 907921 |

Repeat bench-branch-data251.py with both test-branches binaries.
Writer, Calc and Impress configuration fixtures retained 5816, 10016
and 10040 fewer bytes after first use. Neither implementation retained
additional bytes on repeat. The Impress fixture covers configuration
only. These are host sanitizer measurements.

Repeat the 411 paired document links at the same absolute path.
The source export still lacked Git metadata. All 109 units were
accounted for and all non-configuration libraries matched between
the paired builds. Update only the reviewed configuration pair in
shared-unwind251.py. Use the four configuration links and the new
control in libraries with the other 425 inputs. Stage ss2 and run
check-launch251.py. The host verified 230 images, 16 SDK dependencies,
six launch simulations, diagnostics and error propagation. All 3227
file modes matched and only libconfigmgrlo.so changed. Its 18
dependencies, 170 definitions, 212 strong imports and eight weak
imports matched. Text fell from 344508 to 336800 bytes and the
packaged library from 562868 to 554676 bytes. Manifest SHA256
efb918ec44ae58db2bab9725da5333cb37a38ffb5b325e090c82f47c383f97de.

Include the 425 launch context check in the next combined guest
workload. No guest or physical runtime saving is established here.

### Reuse inherited UNO members in the SPARC runtime (427)

The 405 heap samples attributed long strings to
typelib_typedescription_newMIInterface in all three editors. In
the 407 analysis of these stacks, 29 direct UDK callers in generated
getUnoType or static_type frames supplied the list in
inherited-types251.list. Exclude XExceptionThrower outside that API.
Use the comprehensive headers from this build and XInterface from
static_types.cxx. Including ancestors gives 34 derived interfaces.

A single completed parent supplies a deduplicated member array.
Walk it directly instead of allocating sets and a vector to walk
the ancestor graph again. Multiple direct parents still require
the existing graph traversal. For one parent, use the generated
read-only name only when owner, member count and full parent member
text match. The position determines the remaining suffix. Dynamic
descriptions keep their actual names. No interface is registered or
instantiated by the table.

Run type-directory251.py from /tmp/check with an absolute output
directory. Run bash check-inherited-names251.sh with that directory
and a fresh results directory. Both native builds used the original
comprehensive headers. GCC rejected the constant OUString array
with sanitizer instrumentation in the unchanged static_types.cxx.
Compile that unit once without instrumentation. Keep address and
undefined behavior checks on both versions of typelib.cxx and the
test driver.

All 337 types and 592 direct members matched on first and repeat
use. Nine interfaces emitted members from additional bases. Extra
cases covered a child of XPipe and alternate parents with equal
and unequal counts for XNameContainer. All 144 generated inherited
names appeared in the original output. Static string counts rose
from 17 to 161, representing 510 versus 34258 bytes of string data
including headers and terminators. This measures storage class in
the host fixture. It does not measure live guest heap or RSS.

Repeat the baseline, control, unwind and shared libuno_cppu.so.3
links in service-unwind251.sh with the 426 runtime. Compare the
independently generated header and source against compiler inputs.
Both matched. The original object and stripped baseline reproduced
byte for byte. The three links retained their respective imports,
exports and dependencies. In the shared link .rodata grew from
2702 to 41366 bytes and .rela.dyn remained at 1692 bytes.

Stage ss2 and run check-launch251.py. Host checks passed for 230
images, 16 SDK dependencies, six simulated launches, diagnostics
and error propagation. The 3227 paths and modes matched 426.
Only libuno_cppu.so.3 changed, from 196084 to 235340 bytes including
596 more bytes of text. Its 13 dependencies, 121 definitions, 132
strong imports, 11 weak imports and version contract matched.
The installation manifest SHA256 is
5e555c14e80c5d4a92345104a1f0af745abe261c39647306e0e09ac366e2b2aa.

The read-only table increases the potential file working set.
Compare library rereads and swap in the next combined 16 MiB run.
No new guest or physical measurements are attributed to this build.

### Shared document argument conversion (428)

The 416 launch trace identified TransformParameters and TransformItems
in the shared desktop. The media path previously created an item for
each of 29 formal arguments before looking for its value. For simple
built-in arguments, record the first matching property before calling
the factory. The caller still controls the order of additional
properties and duplicates. Three names occur in both lists. Keep
both indices and compare all UTF-16 units, including embedded zeros.
Retain the original complex and non-media handling.

In TransformItems only the zero/nonzero result of the preliminary
count is used in release builds. Stop when a formal or additional
entry establishes that result. Retain full counts for DBG_UTIL.
Preserve the separate HasItem check for the filter provider. Group
consecutive output assignments by type, conversion and parent lookup.
Leave frame, signed conversion, inverted flags and list handling intact.

Apply media-arguments.py through apply-source.sh in the source export
or regenerate desktop-objects251.py changed_sources for incremental
replay. Compare the two generated appuno.cxx files. The canonical
overlay produced 14 units, matched the paired compiler input for
sfx2/source/appl/appuno.cxx and rejected missing and extra units.

    python3 -IB media251/check-media-arguments251.py "$source" "$changed"

The host fixture extracts the simple argument loops, the lookup and
the preliminary count loops. It uses stand-ins for values, factories,
slot IDs and item sets. It checks all 62 additional conversion bodies
against the original and expands the ten typed output tables to
compare output order, keys and conversions. Both ASan and UBSan
runs passed 4502 name checks and 8192 paired input and count cases
per configuration. Cases included invalid first values, duplicate
names, parent items, provider-only state and every single slot.
The four-property URL, FilterName, InputStream and Hidden example
called two formal factories versus 29. Preliminary item probes fell
from 483328 to 178589 in the release fixture. Both debug variants
performed 483328. These are synthetic call counts. They do not
measure the number of real requests or the cost of their conversions.

Repeat the 425 desktop links with the 427 package and the 425
desktop profile. Use type-desktop251.py command with the sfx recipe
and the same private headers as the profile. The source export lacked
Git metadata. The original 235700-byte object reproduced exactly.
The candidate measured 228020 bytes. The SPARC symbol sizes from
nm -S -t d for TransformParameters and TransformItems went from
14504 and 8348 to 12400 and 4064 bytes. The separate name lookup
measured 204 bytes. Both links preserved their 17842 and 17851
symbol contracts and all 6602 fixed class pointers verified.

Use the plain stage and desktop-names251.py refresh for all 3435
offsets before stage-integrated251.py ss2 and check-launch251.py.
The linked desktop lost 6056 bytes of text and 16 bytes of GOT,
adding 1520 bytes of read-only data and 568 bytes of data.rel.ro.
Only soffice.bin changed size, from 49204424 to 49202160 bytes.
The 61 changed ELF files retained their symbol contracts. All 3227
paths, modes and manifest hashes checked. Host checks covered 230
office images, 16 SDK dependencies, six simulated launches, diagnostics
and failure propagation. Installation manifest SHA256
fef988142bb146881f5e227cee53e46ccfb422de0378160e98da815228278b35.

Check real open, save and reopen behavior across all editors in the
next integrated workload. No guest CPU, paging, heap or physical
hardware improvements are inferred from the host checks.

### Per-attribute EditEngine defaults and independent script fonts (429)

The 416 launch trace attributed 266640 repeated bytes to
getItemInfoPackageEditEngine across six launches. In 405 the eerdll
object had 57 and 56 small allocations at Calc and Writer open.
These counts do not tell us which values the documents required.

Use drawing-defaults.py in the existing apply-source.sh pass or
regenerate desktop-objects251.py changed_sources. Share the directory
and constructor generator between drawing and text. Register the two
stable item arrays independently, checking record identity as well
as ID. The text pool keeps all 61 slot and flag records available.
Preserve the original per-pool numbering rule for its shutdown
lifetime. Delay the other 60 values until a pool reader requests
them. The first text construction uses the recursive Solar mutex
because default fonts and bullets can enter VCL. Each of the three
font factories uses the original device request at its own index.
Keep the public three-font helper and its original call order.

    python3 -IB media251/check-drawing-defaults251.py "$src" "$changed"
    python3 -IB ss2-16/check-usage-reports251.py

Check the two metadata arrays, expanded constructors, numbering and
border special cases and the original font type, language and
property assignments. The host ASan and UBSan fixture uses the item
info classes, generated lookup and pool methods with counted values,
a simulated recursive UI mutex and a font selector recording each
requested index. Registering and cloning both pools constructed zero
of 309 deferred items. First Latin lookup failed once and retried.
Concurrent first complex-script requests reused one result and the
CJK override kept its underlying value dormant until explicit access.
Full traversal constructed 249 drawing and 60 text values. Tests
included unregistered packages, diagnostics off and cleanup.
All nine reporting tests passed. The updated launch checker still
rejects both missing Writer counters from 424. A missing report
cannot establish that a package was unused.

Repeat the 428 desktop recipe with editeng, svl, svxcore and svx.
Build the 428 drawing and pool overlay as the control. Replace those
two units and editeng/source/editeng/eerdll and
editeng/source/items/textitem together. The source export lacked Git
metadata. All four control objects reproduced byte for byte. The 16
changed units passed the overlay check, the four changed sources
matched the compiler inputs and the source pass agreed apart from
the expected visibility of the registration helper. Missing and extra
units and five source drift cases were rejected.

Both link contracts matched at 17842 and 17851 symbols. All 6602
fixed class pointers verified. The linked desktop .text fell from
35801972 to 35799760 bytes. Read-only data grew 456 bytes and BSS
grew 120. Repeat the 3435 name offset refresh, stage-integrated251.py
ss2 and check-launch251.py. Check the ISO with package-ufs251.py
--iso. The 61 changed images preserved the checked symbol contracts
and no installed file changed size. Host checks passed for 230 images,
16 SDK dependencies, six simulated launches, diagnostics and failure
propagation. All 3227 file hashes and modes verified. Manifest SHA256
ba5868b25799c9b0be07f69430ab9f6d4bdd4b32df22195e3f8fdae9ac6b6917.

The following guest workload must cover the integrated 425 through
429 changes including launch context, rendering, save and reopen.
These host checks do not establish guest or physical savings.

### Integrated SS2 workload for 425 through 429 and trace collection (430)

Repeat 425 with the 429 manifest and 424 control. The installation
step used 64 MiB. The measured QEMU SPARCstation 2 reported 16 MiB
total and eight X planes at 1152 by 900 under Solaris 2.5.1 CDE.
Run the editors separately at 4194304 disk bytes/s. Physical SCSI
latency and hardware operation remain unverified.

The reports agreed on 31 phases and 268 file records. All 17
compare-suite251.py --check-render probes passed. Calc kept 21,
the formula and 42. Writer retained both paragraphs and repainted
the first on return. Draw kept the edit and 24 pages. All seven
preview strips matched with check-preview-pixels251.py. Against
424, eight of eight Calc frames, seven of ten Writer frames and
six of seven Draw frames matched exactly. Differences occupied
2 by 16 pixels in each affected Writer frame and 2 by 17 pixels
in Draw Select, consistent with caret timing.

Use compare-cost251.py with the interval before reopen. Guest
traffic includes swap and read-ahead. CPU, major faults, sampled
peak resident memory and heap extent cover LibreOffice. The
last three rows are the individual sessions in 429.

| Run | Read MiB | Swap read MiB | Write MiB | CPU s | Major faults | Peak RSS KiB | Heap extent KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 409 | 1222.164 | 265.547 | 203.593 | 99.506 | 145088 | 9496 | 4112 |
| 424 | 1209.954 | 263.855 | 199.498 | 98.931 | 142880 | 9784 | 3912 |
| 429 | 1175.613 | 253.570 | 191.458 | 94.642 | 139337 | 9640 | 3872 |
| Calc | 396.953 | 81.578 | 64.409 | 29.748 | 46725 | 9380 | 3120 |
| Writer | 380.288 | 80.617 | 57.436 | 29.798 | 44902 | 9116 | 3128 |
| Draw | 398.372 | 91.375 | 69.613 | 35.096 | 47710 | 9640 | 3872 |

Each heap peak fell 40 KiB from 424. Draw's peak RSS rose 156 KiB.
The six launches read 780.124 MiB, down 42.421 MiB. Interaction
fell 2.194 MiB while saves rose 4.126 MiB and shutdown rose
6.898 MiB. Of 476.407 MiB from installed files in launch windows,
343.980 MiB repeated within launches, down from 362.079 MiB.
Repeated text accounted for 171.93 MiB, dynamic lookup tables
66.91 MiB and read-only data 55.83 MiB. shared-reads251.py
attributed 276.778 MiB of repeats to 10550 KiB of sectors that
repeated in every launch. This includes read-ahead.

All six launch windows passed check-cpu-windows251.py. They
totaled 719.22 wall seconds versus 807.63, including harness
polling and settling. No host swap-out was recorded in either
set of windows. With roughly half-second screen sampling the
first matching down and return frames occurred at 1.54 and 2.05
seconds for Calc, 0.53 and 0.51 for Writer and 1.54 and 0.52 for
Draw. Calc return took 1.03 seconds and Draw down 1.03 in 424.
Solaris reported 960 and 164 KiB available before Calc, 220 and
584 before Writer and 456 and 1072 before Draw. Starting memory
varied. Single runs cannot isolate the contribution of each change.

Ordinary add-in and deferred-service checks passed. The combined
--check-deferred --check-launch-context check **failed**. The
marked exercise251.sh omitted editdefaults251 from its serial
selector. After the final measured phase, collect parents251 and
editdefaults251 with grep across /var/tmp/lo251.*/log. Match each
unique parents251 line to the corresponding launch. Verify against
the six logs read directly from the stopped UFS image. Keep the
original serial records and failed result intact.

Calc constructed 56 and 57 of 60 text defaults, Draw 51 and 36.
Drawing counts matched 424 at 88 and 14 for Calc and 118 and 48
for Draw. Both Writer files lacked both diagnostics, including
the explicit unregistered markers. Writer counts remain unknown.
Both private guest disks were retired after evidence verification.

Add editdefaults251 to the marked selector. Run check-launch251.py
with no argument, then with the installed tree. The marked fixture
checks exact forward counts for unregistered, zero and full
construction and excludes a similar tag. The 429 tree failed the
new test as expected. Restage the same inputs with
stage-integrated251.py ss2. Both host launcher modes passed,
including error propagation. Verify all 3227 hashes and modes.
Only the exercise251.sh selector changed. No office binary changed.
The 430 manifest SHA256 is
e24c071ba04ea3c089f9987015eebf922721c708d3fc1b93f0551f010a40e236.
Verify the corrected selector and investigate missing Writer
diagnostics in the next integrated guest workload.

### Packed scalar declarations in deferred schemas (431)

Use the 426 configuration source and config-node-build251.sh with
schema-scalars. Stage the config library and registry together. An old
provider rejected the new main.xcd with a missing property name.
The private marker applies to empty elements in mapped schema replays.
Only adjacent canonical nonlocalized boolean, short, integer, empty
string and void declarations are eligible. Recompute nested byte spans
from the inside out. Other declarations retain their original XML.
Component data, overrides, user and extension layers stay unchanged.
Share frozen defaults of the same kind, value, layer and nillability
across successful groups of one Data instance. Writes still detach.

The first SPARC link introduced .udiv. Checking the last decimal digit
at the 32-bit bound removed that import. The new FontSize span is 100
bytes. Subtracting one would change the width of the length field.
Damage that length by one in the direction that preserves its width.

Repeat the 426 native sanitizer tests with SST251_CHECK_SCALARS=1
and the 431 registry as the candidate. Keep the 352 reference and
353 path list. check-schema-branches251.sh calls check-schema-scalars251.py
for marked registries. Compare its audit(candidate, reference) with
the installed 430 registry. Expanding the runs and restoring the length
markers reproduced all original files. Coverage was 22 changed files,
261 groups, 242 runs and 1363 declarations, saving 92687 file bytes.
The first traversal compared 3756 properties, including clones, and
the second created no additional properties. Cross-group writes,
sibling access, independent clones and layer overrides passed.
Each of 14 malformed runs failed twice without publishing a partial
group. Other checks covered missing providers, individual filter
fields, registry words and sequences. All 1724 access lines matched.
Repeat check-branch-data251.py against the same compact files without
and with default markers. All 14 branches loaded only when requested.

Run bench-branch-data251.py --schema with the 426 native test-branches
binary, 430 registry, 431 binary and 431 registry. Use the same command
without --schema for the optional configuration fixtures. These ten
alternating native pairs measure configuration calls under sanitizers.
The parent phase includes global setup. First use requests the member
directories selected by the script. No case added live bytes or nodes
on repeat.

| Settings | First CPU ms before | After | First live bytes before | After | Live properties before | After |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Common | 0.3195 | 0.1970 | 530113 | 530097 | 954 | 924 |
| Writer | 0.2025 | 0.1800 | 554117 | 554101 | 971 | 928 |
| Calc | 0.1855 | 0.1550 | 535935 | 535919 | 950 | 918 |
| Draw | 0.1350 | 0.1225 | 528957 | 524893 | 936 | 912 |

Repeat the two 426 document links at the same absolute output path.
The source export lacked Git metadata. Both sets covered 109 units
and matched for every unrelated library. The four configuration links
kept their interface. Pin the reviewed shared and ordered pair in
shared-unwind251.py and stage the control plus all four links as in
426. Text grew by 2120 bytes and the packaged library by four bytes.
Its 18 dependencies, 170 definitions, 212 strong and eight weak
imports matched. The 3227 file modes and hashes verified. The only
changes were the configuration provider and 22 registry files. The
six host launches, diagnostic and error cases passed. Manifest SHA256
8816ee7861b65f75f92a483e2617c158738cc9cd677be239f790a25b03a59b66.

Check the application workloads in the next combined SS2 run.
There is no guest or physical saving established by these tests.

### Reporting absent packages without starting a pool (432)

Run the 429 drawing and usage checks with the additional no-pool,
drawing-only and text-only lifetimes. The previous callback depended
on an item pool registration. The new host fixture with no pool and
diagnostics enabled produced empty stderr with the previous code.
Place the check in the desktop termination list and inspect only
the two registration flags. Avoid constructing either package.
All six lifetimes passed with marks both enabled and disabled
under ASan and UBSan. All nine report checks passed. Missing
Writer markers in 429 remain unexplained pending guest verification.

Reproduce the four 429 objects and relink the desktop with the new
itempool.o. Only that object changed. Text fell by 84 bytes, BSS
fell by eight and .dtors grew by four. Locate reportUnusedPackages251
with nm on the full trial link and verify that its address occurs
once in .dtors in the stripped link. Repeat the 429 name refresh and
integration with 431 inputs. Manifest SHA256
4db721954dbcf1a8f8fad54b4eaf9ba6ba8672e81f29634afcce317d76b02304.

### Integer alpha conversion in the SPARC desktop (433)

Use the intersection of repeated sectors from the six 429 launches
in shared-reads251.py. Compare .rodata in the installed desktop and
its unstripped link byte for byte. Translate each sized local symbol
to its file interval using the section base and file offset. Merge
identical intervals, reject overlaps and use core-traffic251.py
attribute on the repeated sectors. The 64 KiB premultiply and
unpremultiply arrays overlapped 1132 and 984.5 KiB of repeated
reads respectively. These totals include read-ahead.

Use alpha-rows.py in apply-source.sh or the desktop source pass.
Only the two bitmap and Cairo units use these table getters in this
profile. Use the upstream scalar call sites without changing the
global build flags. Share one 24 KiB constant table of partial
products and quotient/remainder pairs. Opaque destinations with a
fully opaque or transparent XOR source bypass the conversion.
The generic path trades extra instructions for a smaller table.

Repeat the 432 desktop build. Reproduce BitmapTools.o and CairoCommon.o
before substituting the two modified objects. Inspect the SPARC
disassembly of both channel functions with objdump -dr. Neither uses
a multiply or divide helper. Repeat the termination and ABI checks.
Both links kept their 17842 control and 17851 trial symbol records.
Trial text grew 212 bytes and .rodata fell 106496 bytes. The installed
soffice.bin shrank from 49202168 to 49095672 bytes.

    python3 -IB media251/check-alpha-rows251.py "$src" "$changed" \
        "$old/program/soffice.bin" "$new/program/soffice.bin"

Use original sources and the two generated units. Set old and new
to the 432 and 433 installed libreoffice directories. The host
sanitizer fixture compared both conversions with upstream arithmetic
for every byte pair and tested 16777216 RGB pixels over all pairs
of opacity values. It verified the old arrays and the new big-endian
table in the stripped and installed binaries. Repeated application,
changed rounding, swapped getter, channel mismatch and unexpected
directives were rejected.

Repeat stage-integrated251.py ss2 and check-launch251.py for both
builds. Check 6602 class pointers and refresh 3435 name offsets.
Both runs verified 230 office images, 16 SDK dependencies and all
3227 hashes and modes. Each changed 61 images with preserved interfaces.
The host launcher checks passed including failure propagation.
The 433 manifest SHA256 is
410c9e879fa96f2396338048a4b69fedb68524830c96528658baed03565d60ce.
Check guest CPU, paging, Writer diagnostics and rendering with the
next combined workload. File size alone does not establish RAM savings.

### Share the physical unit matrix within each SPARC link (434)

In the 429 intersection from 433, the fourteen 3200-byte o3tl
aLengthMDArray symbols overlapped 566.6 KiB of repeat reads including
read-ahead. Count matching local symbols in the 433 desktop and 420
Writer and 418 Calc and Draw links. The counts were 14, 2, 2 and 1.
Use one hidden inline constexpr variable in unit_conversion.hxx via
startup-tables.py. The original calculation, types and indexing stay
unchanged. No new shared object or runtime initialization is required.

For the incremental profile, run length_overlay from startup-tables.py
on the source and a fresh directory. Identify the objects carrying
the local symbol _ZN4o3tl6detailL14aLengthMDArrayE in the desktop
body and editor lists. Repeat their original commands with the
overlay include directory first. Retain the original private headers,
speed and split settings, Writer web settings and generated desktop
sources. Without drawing-demand251.py the svdmodel control differed.
All 19 controls reproduced with the original settings. Compare both
source paths with the in-place startup-tables.py pass. Repeat the
423 host check for font aliases and XML registration.

Relink both desktop variants with the 433 profile and both editor
visibility variants with the 420 and 418 scripts. Substitute the
object paths in both the lists and placement selectors. The first
Calc link failed with missing ScHeaderControl methods despite the
definitions in header251.o. Copy that object unchanged into local
build storage and update both paths in both Calc links. Its SHA256
was 8528552753700dabc495fd857e0f94b61263e50a268be6695689650b4fadea61.
Both control links then reproduced byte for byte. All six editor
inputs matched the preceding package. All trial interfaces matched.
The desktop lost 41624 bytes of .rodata and added one four-byte GOT
entry. Each final link has one local symbol. No text growth in the
desktop.

Repeat lookup-layout251.py, lookup-demand251.py and lookup-reuse251.py
on both raw sets. Verify control placement before replacing the three
editor inputs. Repeat the 433 integrated build and name refresh.
Use the original source, generated header and installed program
directories from 433 and 434 with

    python3 -IB media251/check-length-table251.py "$src" "$header" "$old" "$new"

The check generated all 400 exact factors from independent millimetre
ratios. It verified one full big-endian matrix per installed binary
and rejected stale header changes. Removed 48000 bytes of duplicate
data. The desktop file shrank by 40960 bytes, Writer by 2880 and Calc
by 3176. Draw grew by 12 bytes. All 3227 hashes and file modes, 230
office images, 16 SDK dependencies and host launcher checks passed.
Manifest SHA256
7b4156a4ff0f6c30e1d279ecc53d77c861deb2839b6411f146e1e819381c441a.
Measure the combined effects on paging and document output in the
next SS2 workload.

### Configuration listeners on first registration (435)

Use config-node-build251.sh in config-listeners mode with the 431
schema-scalars tree. The private provider collects five observer
containers on demand under the original mutex. Validate arguments
and disposal state first. Release storage after the last listener
is removed. Preserve recursive delivery, root change aggregation,
the unmodified transaction and commit paths and disposal order.
Base Access retains the strong shared reference to the same mutex
through the derived destructors. RootAccess keeps its separate
changes listener list.

In 405 complete/sites.tsv, group requests from libconfigmgrlo.so
at Access::createUnmodifiedChild with 284 bytes per block and
createInstanceWithArguments with 308 bytes per block. At open these
accounted for 102, 106 and 102 live objects in Calc, Writer and Draw
and at save 113, 112 and 109. The SPARC compiler now measures 196 and
220 bytes respectively. Check by compiling arrays sized with sizeof
on ChildAccess and RootAccess using the config-node-build251.sh flags
and inspecting nm -S -t d. The old trace does not count registrations.

Repeat check-filter-discovery251.sh fields and check-schema-branches251.sh
with the 431 registry, prior word checks and SST251_CHECK_SCALARS=1.
Exclude AppleDouble files from the build transport. The first native
run rejected an extra ._draw.xcd. Verified all 155 original files
against 431 and used its clean registry. Overrides, missing services,
malformed input, lists, keys and field checks passed.

Run check-schema-branches251.sh in access current mode on both native
ASan/UBSan providers. The standalone test needs the comprehensive
offapi ElementChange definition to deliver a ChangesSet without the
office type manager. Without it the original provider aborted during
sequence construction. Use separate processes for read-only checks
and mutations. The latter detach the frozen defaults. All 1724 access
lines matched. The original fixture left two transactions outstanding
and LeakSanitizer reported 3994 bytes on the original provider. Verify
explicit commit and the survival of pending edits across disposal
before committing the second transaction. Both providers passed with
leak detection on. This does not establish reclamation of abandoned
transactions.

The tests cover invalid properties, null observers, five listener
collections, wildcard and specific listeners, removal from inside a
callback, a child under an unobserved parent, root changes, repeated
disposal and registration after disposal. Both produced four individual
callbacks, two batches, two replacements, one aggregate change and five
disposal callbacks.

Alternate ten native runs per provider using SST251_CHECK_OBSERVERS=1
and test-access check read access with the same CONFIGURATION_LAYERS.
The 100 new roots requested 61600 versus 44000 bytes. After resolving
the paths, one event listener per root added 800 versus 17600 live
bytes. After removal the increments were 800 and zero. Median CPU
clock ticks per 100 first registrations were 30.5 and 44.5, and 17
and 44 after removal and re-registration. The 431 schema benchmark
showed identical node counts, eight more live bytes per process and
no additional live storage on repeat. These are host measurements.

Repeat the paired 431 document links with identical runtime and filter
inputs. The exported source tree still lacked Git metadata. All four
configuration controls reproduced. All unrelated libraries matched.
Update the reviewed shared and ordered pair in shared-unwind251.py.
The ordered SPARC size tool reported 304 more text bytes and identical
data and BSS. The installed provider size remained 554680 bytes.
Stage the four links and control with the 434 inputs. Only
libconfigmgrlo.so changed. All 3227 hashes and modes, 230 office images,
16 SDK dependencies, host launches and error paths passed. Manifest
SHA256 cc24f561d413ce40450b8b28b6fa17b314be5d01422264be40716471c2c97846.
Measure guest CPU and paging with 430 through 435 together.

### SS2 results for 430 through 435 and launch code coverage (436)

Repeat 430 with 429 as the reference. Verify the 435 installation,
including all 3227 files and the font caches, on a private 64 MiB
overlay. Stop it before running the 16 MiB QEMU SPARCstation 2.
Solaris 2.5.1 reported 16 MiB and eight X planes at 1152 by 900.
Use CDE and one editor at a time, with a 4194304 byte/s disk limit.
This does not reproduce physical SCSI latency. No hardware checks.

The reports agreed on 31 phases and 270 file records. Calc saved 21,
the formula and 42. Writer retained both paragraphs and Draw kept the
edit and all 24 pages. All 17 content probes and seven preview strips
passed. All eight Calc and seven Draw frames matched 429 exactly.
Seven of ten Writer frames matched. Each difference fit a 2 by 16
pixel rectangle in Second, Down and End, consistent with caret timing.

Include the interval before reopening. Reads and writes cover the
guest, including read-ahead and swap. CPU, major faults and sampled
peaks cover LibreOffice. Last three rows are the sessions in 435.

| Run | Read MiB | Swap read MiB | Write MiB | CPU s | Major faults | Peak RSS KiB | Heap extent KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 429 | 1175.613 | 253.570 | 191.458 | 94.642 | 139337 | 9640 | 3872 |
| 435 | 1181.974 | 252.426 | 191.643 | 96.818 | 139432 | 9612 | 3864 |
| Calc | 400.729 | 82.836 | 63.461 | 31.178 | 46546 | 9612 | 3112 |
| Writer | 381.453 | 80.078 | 58.656 | 30.067 | 45233 | 9272 | 3120 |
| Draw | 399.792 | 89.512 | 69.525 | 35.573 | 47653 | 9548 | 3864 |

Each editor's peak heap extent fell by 8 KiB. The peak RSS moved
from Draw to Calc. Across six launches, guest reads grew by 18.122
MiB to 798.246. Save, interaction and exit reads fell by 5.345,
1.289 and 5.510 MiB respectively. Of 488.116 MiB of installed files
read during launch, 356.314 MiB repeated within a launch. That was
343.980 MiB in 429. Repeated text accounted for 180.84 MiB, dynamic
lookups 69.56 MiB and read-only data 55.47 MiB. The 10339 KiB of
sectors repeating in every launch accounted for 286.872 MiB of
repeated reads. No clear paging win.

All six CPU windows passed. Wall intervals including automation
totaled 679.23 s versus 719.22. Writer reopen overlapped 122.31 MiB
of host swap-out. No QEMU page-ins were recorded in the windows.
Solaris available KiB before launches were 996 and 964 for Calc, 932
and 684 for Writer and 992 and 728 for Draw. Avoid attributing changes
in wall times to individual changes in this single pair of runs.
First exact matches to recurring settled viewports in visual-nav251.py
were at 2.05 and 1.03 s for Calc, 1.03 and 0.52 s for Writer and 1.03
and 0.52 s for Draw. These are the observation times, sampled roughly
twice a second. The interval start in the live log is the prior sample.

#### Incomplete Writer counters

The ordinary and deferred checks passed. The combined deferred and
launch-context check **failed** for both Writer launches. Match the
six unique parents251 markers to /var/tmp/lo251.*/log on the stopped
measured disk with ufs-map251.py and qcow-read251.py. All forwarded
drawing251 and editdefaults251 events agreed with the original logs.
Calc constructed 88 and 14 of 249 drawing defaults and 56 and 57 of
60 EditEngine defaults. Draw constructed 118 and 48, and 51 and 36.
Neither Writer log contained either count or an unregistered marker.
Do not record a zero or assume those packages were absent. Both
private disks were retired after the evidence checks.

#### How much repeated code traffic overlaps observed entry points

Use the original 416 disk workload and the separate 418 diagnostic
of the same package. The manifest SHA256 for both is
f82edaaece25e2f78a1115dcced98b9dd1abc9f65f71623fae354bdf7e99f267.
Run in ss2-16 with the two stopped guest evidence directories.

    python3 -IB check-launch-coverage251.py
    python3 -IB launch-coverage251.py "$install416" "$ufs416" "$vm416" "$diagnostic418"

Verify both manifests, UFS map, image digests, 31 phase tags and final
trace counts. Use the six start bits set by mark-executed251.py. Map
the desktop at its linked address. Infer shared library bases from
unique 16-byte prefixes at 64-byte boundaries on at least eight pages.
Retain a block only when its full fingerprint has one position in
that image. Blocks shorter than 16 bytes count separately. Partition
repeated text bytes on 4 KiB file pages, counting the first read of
each sector separately on each launch. Check against the independent
ELF section walk. The fixtures reject wrong manifests, maps, RAM,
incomplete labels, dropped events, weak support and ambiguous offsets.
The real 435 manifest and reversed guest roles were also rejected.

| Evidence on the corresponding launch | Repeated text MiB |
| --- | ---: |
| More than four distinct matching block starts on page | 168.434 |
| One through four matching starts on page | 7.631 |
| Only short block matches on page | 2.004 |
| Match on other half of aligned 8 KiB range | 6.834 |
| Match on same page in a different launch | 1.012 |
| Other pages in located image | 4.380 |
| No strong match in image for this launch | 4.168 |

Of 194.46 MiB, 90.5 percent overlapped pages with matching block
starts of at least 16 bytes. In soffice.bin this was 83.62 of 85.78
MiB. The observations include read-ahead. A page match cannot prove
which read served execution, and an unmatched page can still be
required. The system trace lacks process IDs. The 64 MiB run supplies
no timings or paging data for this comparison.

In the 418 diagnostic, compare the full 415 link with the matching
installed .text. Use executed251.py records with function spans from
.symtab. The drawing constructor and EditEngine package accessor both
had matches at Writer startup. The trace showed package destructor
entries at Calc and Draw shutdown. It showed none at Writer shutdown.
This historical result motivates checking lifetime reporting before
static destruction. It supplies no 435 counts.

### Solaris 2.5.1 exit handler registration and reclamation (437)

Use the archived private libsolcompat from the 416 and 435 installations.
The indexed file in both has SHA256
031e31a79fb7d4954d94cd00d7985bf4c64d340175d38d03cfe4befe6a5978cb.
Disassemble __cxa_atexit and match the 418 diagnostic blocks with
ss2-16/executed251.py. The inferred base was 0xef250000. The branch
after comparing the registration count with 1023 leads to the failure
return at 0xb520. Only Writer phases occurred in that block's mask.

| Block offset | Observed entries |
| --- | ---: |
| 0xb478 function entry | 5057 |
| 0xb4ec accepted registration | 4671 |
| 0xb520 full table | 386 |

These are aggregate matches in the older 64 MiB diagnostic. The
eight-byte failure block is short. The entry and success counts
independently give the same difference. The fixed table can explain
the absent Writer shutdown reports in 435. Recheck them in the next
integrated guest workload before attributing specific missing events.

In media251, run the following against the original SDK source.

    bash native/check-cxa251.sh "$original/src/cxa_atexit.c"

The control rejected registration 1025. With address and undefined
behavior sanitizers the revised implementation delivered 12000 callbacks
once each in reverse order, releasing all 144 overflow blocks. Checked
mixed DSO unloads, reuse, recursive finalization, registration from
callbacks, failure and retry for both the exit hook and allocation,
and concurrent callers. Changed source input and the old staged library
were rejected by their respective preparation and staging checks.

Rebuild both versions with compat-build.sh and identical companion
objects. The control reproduced the original unstripped and stripped
libraries byte for byte. The private replacement keeps 83 records in
a static block and grows by 1008 bytes per block on SPARC. On the last
scan it reclaims empty blocks and packs surviving registrations in order.

| Stripped SPARC image | Text bytes | Data bytes | BSS bytes |
| --- | ---: | ---: | ---: |
| Control | 356418 | 3760 | 20704 |
| Revised | 356854 | 3760 | 5328 |

Both files measure 361896 bytes. Checked 600 definitions, 268 references,
five weak references and nine dependencies. Verified the installed
definition index, launcher checks and all 3227 hashes and modes. Only
libreoffice/program/libsolcompat.so.1 changed relative to 435. Its
installed SHA256 is
7fb71de995207fd9c4cf7698ea95fe811d2feea23d17c17a504faf9eb1316dbb.
The manifest SHA256 is
c8a17cff68a75ae1a13c1a5d5d900804313b74b0e16854e1ff5165fe0909b58b.

The BSS difference excludes overflow allocations. Additional callbacks
can also increase shutdown work. No new guest or hardware measurements.

### Share the standard stream lifetime within each SPARC link (438)

The GCC 15.3 iostream header for this target declares a private
ios_base::Init per translation unit. The linked C++ runtime increments a
common count and checks the previous count on destruction. Compare the
SPARC InitC1Ev and InitD1Ev implementations and __do_global_ctors_aux in
the four links. The CRT loads from the high end of .ctors towards the
leading -1. Keep the last matching object in link order. Its registration
occurs first and covers the full lifetime of every omitted pair. Retain
all mixed constructors, archive members and other instruction schedules.

In media251 run the matcher tests against the original unsplit Writer
object and split VCL object. Both were in the 434 profile.

    python3 -IB check-stream-init251.py "$crsr/BlockCursor.o" "$app/gendisp.o"

Both schedules matched. The test excluded 134 mutations across the two
objects and checked reversed order, mixed input, a single object and
ambiguous ownership. The matcher compares all 17 instructions and 14
code relocations, the local instance and the single .ctors relocation.

Repeat the 434 desktop link with class-runtime251.sh. For the editors
repeat both the raw and private links with the same object lists, maps,
visibility settings and ordering files. Compare the ordinary links with
434 before relinking. In each of the six output directories run

    python3 -IB "$media/stream-init251.py" prepare "$original/$name.layout" "$PWD/streams.ld"

Add the following argument alongside the read-only frame linker script,
keeping the object list and all other flags identical.

    -Wl,-T,"$PWD/streams.ld"

Check the unstripped output and its complete linker map before placement.

    python3 -IB "$media/stream-init251.py" verify "$original/$name" "$original/$name.layout" \
        "$PWD/$name" "$PWD/$name.layout"

Compare the stripped ABI with module-private251.py contract. The original
trial desktop and six editor links reproduced exactly. Removing only
.ctors retained the unused functions. Literal filenames in the discard
script also changed which weak definitions won, bringing an extra
__cxa_call_terminate reference into Calc. The final one-character class
matches only the exact object name without opening it early. Verified
every surviving text section's owner, name, size and order as well as the
actual constructor and destructor sequences. Both Draw links reproduced
byte for byte. The desktop retained the package reporting destructor.

| Link | Constructors before | After | Text bytes removed | Relative relocations removed |
| --- | ---: | ---: | ---: | ---: |
| Desktop | 192 | 152 | 2720 | 0 |
| Writer | 580 | 32 | 37264 | 548 |
| Calc | 149 | 19 | 8840 | 130 |
| Draw | 14 | 14 | 0 | 0 |

Repeat the 434 placement and name refresh with the private 437 runtime.
The integrated ss2 profile rejected the original links. Rebuilt with
--shared-streams, the 230 office images and 16 SDK dependencies passed
the staging checks. Compared 3227 hashes and modes with 437. The installed
desktop, Writer and Calc shrank by 8304, 63864 and 15080 bytes. Draw and
57 other libraries had changed address-bearing data and identical .text.
Both desktop ABIs and all changed library dependencies, definitions and
references agreed. Launcher, diagnostic and failure checks passed.
The SHA256 of the installation manifest is
ec493f24426ad34540c9a6f7b9efc7f240ea03c3b8145a15023cb751e0143c02.

The existing source verifier failed on the 437 checkout. Compared with
419, the two outdated recipe entries cover the 420 Writer viewport fix
and six transformation calls added through 433. Updated those two
source digests only. python3 -IB verify-source.py checked 87 replay and
four initial inputs plus Python and Bash syntax. The external build
archives were not tested.

These measurements count linked code and installed bytes. Repeat the
full 16 MiB workload including both Writer shutdown reports, save and
reopen, visual checks, CPU and paging with the next combined package.
No new guest or physical measurements.

### Ordinary file paths and small string storage (439)

Use the native configuration objects and registry from 435 and the
same private Solaris build settings as 383. In media251 run

    bash string-trace251.sh "$lists" "$native" "$registry" "$out"
    c++ -std=c++17 -O2 -pthread -DSST251_COMPACT_STRINGS -DSST251_STRING_BANDS \
        -I"$headers" bench-string-pages251.cxx -o "$bench"
    for trace in "$out"/{control,trial}/*.events; do "$bench" "$trace"; done

Repeat with the 438 and current header directories. Trace strimp
allocation and release only. Match addresses in the pipe and record
allocation numbers and sizes. Capture three observations per schema
and four for filter discovery. Compare the same private conversions
for UTF-8, ASCII, Latin-1, Windows-1252 and Shift-JIS, including a
thread encoding change, malformed escapes, all byte values, long
paths and randomized names. Error codes and results matched exactly.
The two existing converters retain their independent first-use
encodings. Only unescaped ASCII or URI-safe bytes with a known
identity mapping skip the conversion buffers.

First observation in each native Linux fixture, in bytes. Requests are
cumulative. Live counts include large strings and agree at every
observation. Pool backing counts requested chunks and any external
directory, excluding the fixed directory, hints and malloc metadata.

| Fixture | Requests before | After | Live both | Pool before | After |
| --- | ---: | ---: | ---: | ---: | ---: |
| Common | 3246636 | 408434 | 98449 | 114240 | 103632 |
| Writer | 3266451 | 424071 | 107321 | 114240 | 107696 |
| Calc | 3253203 | 410825 | 100379 | 114240 | 105664 |
| Draw | 3249739 | 407361 | 98957 | 114240 | 103632 |
| Discovery | 3242202 | 403997 | 98249 | 114240 | 103632 |

Each trace lost 312 requests for 8202 bytes through that observation.
Linux PATH_MAX is 4096 here. The Solaris SDK uses 1024. The native
build also lacks the private Solaris buffer changes from 383.
The last discovery observation after expansion retained 144864 live
bytes on both sides and 171360 versus 144272 bytes of pool backing.
First use and repeat agreed on 903 live properties, expansion on 3455.

The four occupancy bands use 2032-byte chunks in place of 4080.
A 512-byte index cache avoids a directory search on a validated hit.
On the revised Writer trace the median host CPU cost per allocator
replay was 126.95 us with 438, 150.86 us with smaller chunks alone
and 113.04 us with the index cache. These are nine batches of 100
replays including cleanup, excluding parsing and path conversion.
Smaller chunks can cost more for dense classes. The 24000 by 128
byte stress case required 1600 chunks versus 775. Test all eight
combinations of compact strings, bands and statistics with

    c++ -std=c++17 -O1 -Wall -Wextra -Werror -pthread -fsanitize=address,undefined \
        -fno-sanitize-recover=all "${flags[@]}" string-pages-test251.cxx -o "$test"
    "$test"

All passed, including directory growth and shrinkage, stale indices,
foreign allocations and release from other threads. The heap report
test passed. The usage reader accepted all four statistics runs and
rejected incorrect chunk sizes. For new banded runs specify 2032
with --control-chunk or --compact-chunk as applicable.

Run string-pages251.sh with SST251_COMPACT_STRINGS, SST251_STRING_BANDS,
SST251_SIZED_BUFFERS and SST251_READONLY_FRAMES set to 1 and the same
SST251_CONTROL as 383. Regenerate commands to include file_url.cxx.
The old recipe reproduced the previous library exactly and the
original file_url object matched the new compiler command byte for
byte. The stripped SPARC candidate grew from 450884 to 456500 bytes,
including 1563 more text bytes. BSS grew by 512 bytes. The SAL
contract passed. The SS2 staging and launcher checks passed. Verified
all 3227 hashes and modes. Only pipewake/libuno_sal.so.3 changed,
with identical dependencies, definitions and references. The new
manifest SHA256 is
0971219b750e9bf9cdcceb2b5679c329d37987c2d931cf4e3a753e166f9fe999.

No new guest or hardware results. Repeat the integrated 16 MiB
workload including the outstanding Writer counters. The host replay
does not measure Solaris memory, editor CPU time or paging.

### Service registration and shared XML decoding (440)

During the 435 blank Calc launch 99 of 871 implementations opened.
Keep XML in charge of every registration and retain lookup precedence
and extension behavior. Copy indexed ASCII attributes up to 96 bytes
into a parser-local UTF-16 array. The packaged maximum is 92. Compare
full names and own any unrecognized spelling before advancing. The
dictionary and the live registration chains now use the same hash.
Reducing 2048 live heads to 1024 removes 4096 bytes from each catalog
on 32-bit SPARC. Longer names, non-ASCII and mutable registrations use
the XML span converter. No new provider starts with the catalog.

#### Cross build and native comparison

Repeat the 413 registry-unwind251.sh build, including type-accessors251.py
and service-attribute251.inc beside service-bank251.py. All 26 original
objects matched, and only servicemanager.o changed among the trial
objects. The baseline and other registry libraries matched. Repeat
check-helper-literals251.sh with the new include directory. All 337
types and 592 direct members matched on first and repeat access.

    export CPLUS_INCLUDE_PATH=/tmp/check/workdir_for_build/UnpackedTarball/boost
    python3 -IB "$media/check-service-catalog251.py" "$program" --bench
    bash "$media/check-service-xml251.sh" "$helper" "$program" \
        "$previous/servicemanager.cxx" "$work/servicemanager.cxx" "$out"

The XML comparison compiles the actual generated parser, catalog and
data structures with the corrected native reader for both variants.
Use the 413 generated manager as previous and the original ordered
helper source tree as helper. Include both registries in program.
Run with AddressSanitizer and UndefinedBehaviorSanitizer. The 1363722
byte dumps agreed with each other and the original reader. They include
service order, names, constructors, origins and singleton declarations.
No implementation opened while parsing. Resolving singletons opened 29.
All 1963 records, 871 implementations, repeated access and full expansion
passed. Both mutable and indexed paths agreed on long, escaped and Unicode
names, duplicate attributes, duplicate registrations and missing files.

Medians of 20 native Linux runs after one warmup. Count allocator calls
from catalog creation to the end of parsing. The counters exclude first
use, launch overhead, and cleanup. The host uses 64-bit indices.

| Registration metric | Previous | Revised |
| --- | ---: | ---: |
| Allocation calls | 2255 | 430 |
| Cumulative requested bytes | 338545 | 167869 |
| Additional live bytes | 142802 | 134610 |
| CPU microseconds | 2994.5 | 2311.0 |

The separate collision fixture deliberately forces every live name
onto one chain while retaining dictionary checks. Retirement, missing
services, late registrations and large indices passed. For a matched
timing control use bench-service-catalog251.py compare with the 413
service-bank251.py catalog(program) as its third argument. The default
--bench control predates the dictionary. On identical decoded inputs,
each opened 114 implementations including singletons. Median host CPU
microseconds over ten alternating batches of 100 runs were 320 to 263
for registration, 38 to 38 for singletons, 73 to 74 on first use,
116 to 119 for ten repeats and 53 to 70 for 1000 probes of the same
missing name. Shorter chains in the previous table can help misses.

#### XML reader correction

A valid hexadecimal reference for U+1F600 exposed a defect in the
original XmlReader. Its hexadecimal loop replaced the whole scalar
with each digit, including the sentinel at the semicolon. Accumulate
digits and retain the existing Unicode range and XML character checks.
Span::convertFromUtf8 now releases a partial string before throwing.
With the original native libxmlreaderlo.so, both `test.&#x1F600;` and
test. followed by byte FF produced a 28-byte LeakSanitizer report.
The revised reader accepts the first and rejects the second without a
leak. Verify decimal, upper and lower hexadecimal and literal equality
for U+0041, U+00E9, U+03B2, U+1F600 and U+10FFFF. Empty, malformed,
surrogate, forbidden and out-of-range references were rejected.

Run the XML portion of service-unwind251.sh, including the stock
baseline and the three links using xml-reader251.py. The two original
objects reproduced byte for byte. Keep baseline/libxmlreaderlo.so
with the control, unwind and shared inputs. The helper baseline
matches the ordered libraries input. The XML baseline matches base.
Both four-link checks rejected damage to any one input and substitution
of the previous shared library. The definitions, dependencies and
strong and weak imports matched in every corresponding link.

Stage the ss2 profile and run check-launch251.py and verify-source.py.
The audit covered 230 office images and 16 SDK dependencies. Six host
launcher cases, diagnostics and failure propagation passed. Verified
3227 hashes and modes against 439. Only the helper and reader changed,
growing by 840 and 208 installed bytes respectively. Manifest SHA256
d7afa0267ecda2e414f08523a02bf1e56e71697a94876a300aee8c9f2b791af4.

package-ufs251.py --iso checked the archive contents, hashes and owner
execute bits for all 3227 files. SHA256 of the local ISO is
ce9421e4e084e0b7badab00a733befe8f35cfca6b9878fd0b0529ed5d6b91c1e.

No guest or physical results from this change. Include the 437 through
440 package in the next integrated 16 MiB run. Recheck both Writer
shutdown counters, service and configuration use and interaction costs.

### Integrated SS2 comparison for 437 through 440 (441)

Repeat the 436 procedure with the 435 and 440 manifests. The installer
ran in a private 64 MiB QEMU guest. The first 16 MiB attempt stopped
before login and supplied no measurements. On the completed run the
Solaris 2.5.1 guest reported 16384 KiB in each launch. Use CDE on the
SPARCstation 2 with eight X planes and the same 4194304 byte/s limit.
This test does not establish physical hardware or SCSI timings.

The reports agreed on 31 phases and 268 file records. All 17 content
probes and seven Draw preview strips passed. Calc retained 21, the
doubling formula and 42. Writer kept two paragraphs across two pages.
Draw retained its edit and all 24 pages. Eight of eight Calc frames,
four of ten Writer frames and six of seven Draw frames matched 435.
The six Writer differences each fit a 2 by 16 rectangle. The Draw
selection differed in a 2 by 17 rectangle. Both match caret dimensions.

Include the interval before reopening. Reads and writes cover the
guest, including read-ahead and swap. CPU, major faults and sampled
peaks cover LibreOffice. The last three rows are the 440 sessions.

| Run | Read MiB | Swap read MiB | Write MiB | CPU s | Major faults | Peak RSS KiB | Heap extent KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 429 | 1175.613 | 253.570 | 191.458 | 94.642 | 139337 | 9640 | 3872 |
| 435 | 1181.974 | 252.426 | 191.643 | 96.818 | 139432 | 9612 | 3864 |
| 440 | 1187.355 | 254.664 | 196.248 | 103.266 | 141046 | 9796 | 3848 |
| Calc | 395.364 | 81.613 | 64.529 | 31.045 | 46373 | 9492 | 3096 |
| Writer | 394.921 | 83.395 | 60.860 | 31.457 | 46733 | 9540 | 3120 |
| Draw | 397.070 | 89.656 | 70.858 | 40.764 | 47940 | 9796 | 3848 |

The six launch windows read 802.232 MiB. Interaction, save and exit
read 149.604, 80.282 and 154.568 MiB. Installed files accounted for
482.396 MiB of launch reads with 350.480 MiB repeated within a launch.
Of these repeats 177.00 MiB covered code, 55.54 MiB read-only data
and 69.61 MiB symbol names, records, hashes and version information.
The 10421 KiB of sectors repeated in every launch accounted for
281.736 MiB of repeated reads including 142.871 MiB in soffice.bin.
Choosing 429 as the performance reference retains the lowest read
total of these three runs. No whole-suite paging or CPU win in 440.

The six wall windows including automation totaled 754.57 s compared
with 679.23 s in 435. No host swap-out or QEMU page-ins were recorded
in the six 440 windows. The 435 Writer reopen had host swap-out.
Solaris available KiB before launches were 936 and 800 for Calc, 944
and 592 for Writer and 708 and 996 for Draw. First matching recurring
frames on Down and Back were seen at 1.55 and 1.55 s for Calc, 0.53
and 0.53 s for Writer and 1.03 and 0.52 s for Draw. These observations
have roughly half-second resolution.

The ordinary, deferred and launch-context checks passed. Both Writer
shutdown logs now contain both default counts missing in 435. Writer
constructed 87 then 7 of 249 drawing defaults and 39 then 30 of 60
EditEngine defaults. Calc constructed 88 then 14 and 56 then 57.
Draw constructed 118 then 48 and 51 then 36. After verifying the
reports and screenshots, retire the three private disk overlays.

### Remaining executable lookups across Writer, Calc and Draw (441)

The executable alone accounted for 22.06 MiB of repeated symbol names,
10.39 MiB of records and 4.14 MiB of hash data in the 440 launch
windows. In the static common eager stream, the desktop defines only
nine of 257 distinct requested names. Unsuccessful searches also visit
hash chains, symbol records and names. After the fixed calls and class
bindings, the remaining names and the records they identify used
different lookup orders.

The ss2 profile now includes --desktop-records. Keep the dynamic
strings in their current positions. Place records for surviving eager
requests and pending calls first. Include both source and probed
records in the desktop. Follow with common eager and call probes, then
optional eager probes. For the remaining records, keep optional call
probes and full binding in request order within two groups. Use the
404 profile and match the complete spelling of each symbol observed in
the 329 symbol table or corresponding chain slot. Count an interval
once even if several fields were read. Group records seen in at least
14 of 907 intervals before less frequent records. This threshold was
selected on this profile. Keep all locals, lookup precedence, versions,
relocation order, fixed calls and exported addresses unchanged.
The build reads the provider inventory offline. It adds no application
startup code, data file or preload.

Use the unchanged 440 inputs and SDK. The control for the isolated
comparison is 440. To reproduce it with individual switches, omit
--desktop-records. For the pre-class comparison also omit --service-reads
and --shared-classes. Use separate empty destinations.

    python3 -IB "$media/stage-integrated251.py" ss2 "$inputs" "$package" "${sdk[@]}"
    python3 -IB "$media/check-launch251.py" "$package/tree"
    python3 -IB "$media/check-desktop-names251.py" records "$package440" "$package" "$inputs/desktop/lookup"
    python3 -IB "$media/check-shared-classes251.py" --desktop-records --service-reads "$inputs/desktop/lookup" "$preclass" "$package" "${sdk[@]}"

Comparing the installed packages, only soffice.bin changed. Reversing
the index permutation recovered every byte of 440. Corruptions of a
symbol value, hash link, version, eager relocation, call relocation
and instruction were rejected. Both page walks matched across 17647
observed symbols. The table counts symbol record and chain pages
visited per interval, summed across each editor's complete session.
It excludes the fixed bucket heads and unchanged string pool.

| Editor | 4 KiB visits before / after | 8 KiB visits before / after | Distinct 4 KiB pages before / after |
| --- | ---: | ---: | ---: |
| Calc | 4637 / 4214 | 2856 / 2452 | 88 / 88 |
| Writer | 4143 / 3843 | 2555 / 2221 | 88 / 88 |
| Draw | 4332 / 4167 | 2728 / 2448 | 88 / 88 |

The separate static model had fewer misses in all 252 combined editor
cases and 50 desktop probe cases compared with 440. With 64 pages of
4 KiB and desktop-first eager lookup, Writer went from 104 to 64,
Calc from 105 to 62 and Draw from 85 to 59. In the separate desktop
probe streams the common eager result went from 55 to 51 and common
calls from 490 to 244. A prototype that omitted the full-binding
group improved the interval results but increased misses in 30 of the
252 cases and was rejected. These are placement models. Neither the
old trace nor the static streams demonstrate a guest paging reduction.

All 3227 files and modes checked. The package checks covered 230
office images, 16 SDK dependencies, six simulated launches, diagnostics
and error propagation. Manifest SHA256
c4d0c0aede9ced61c2f583832d3b303e5fc35cd44e66ba1d406ed810f05e000e.
No new ISO, guest or physical measurement. Compare the next integrated
workload with 429 and 440.

### Add-on UI configuration and clipboard formats on demand (442)

In the historical 418 trace at 64 MiB, the six launch windows reached
all ten AddonUI readers. Public callers in those windows used the menu,
menu bar, help, menu merge and status merge paths. The same windows
covered 12716 of 12736 instruction bytes in the format initializer.
These are observations of executed code, not counts of disk reads or
measurements of the current package.

The SPARC overlay keeps the existing notification and locking paths.
Cache each add-on section, including an empty section, on first demand.
A posted configuration update discards the cached results. Assign the
property names only when there are rows. When creating popup IDs,
honor the order of earlier popup producers. Search image sources in
the existing priority order even if the groups were requested in a
different order. The clipboard directory uses constant names and type
tags for the 151 predefined formats. Request the matching UNO type
when returning a complete data flavor. Dynamic registrations retain
the upstream path.

Run against the pinned source and the staged package.

    python3 -IB "$media/check-addon-demand251.py" "$src" "$package/tree/libreoffice/share/registry"
    python3 -IB "$media/check-exchange-demand251.py" "$src"
    python3 -IB "$media/../.."/verify-source.py

The sanitizer fixtures use generated C++ with observable readers and
stand-ins for UNO values. The empty startup sequence queried five sets
once each, with no row readers, image maps or property assignments.
Tests covered all ten installed roots, 512 image source combinations,
popup order, invalidation and retries after failures in the toolbar
and two merge readers. Three changed inputs were rejected. First
registration by name went from 151 type requests to zero. Both
implementations agreed on first and repeat results for all 151 rows,
MIME parameters, aliases, dynamic formats and unregistered IDs.

Use the 434 profile with the 438 stream consolidation. Rebuild
framework/source/fwe/classes/addonsoptions and sot/source/base/exchange
with the configured fwk and sot commands from desktop-objects251.py.
The gbuild dry run reported missing Git metadata in the source copy.
Both unaltered objects reproduced byte for byte. Check the full
20-unit overlay inventory and replace the pair together. Relink both
desktop images with class-runtime251.sh, checking the control first.
The first add-on prototype added four weak exports and was rejected.
The revised merge readers clear partial results on failure and rethrow.
Both final symbol inventories match 441, with 17842 and 17851 records.
Both links retained 152 constructors in order after consolidation.

Refresh the desktop name offsets between pre-order packages using
desktop-names251.py refresh and the previous names.order. Keep the
441 SDK and other inputs. Stage the ss2 profile and run check-launch251.py.
All 3227 file hashes and modes were checked, including 230 office
images and 16 SDK dependencies. The host launcher simulations,
diagnostics and failure propagation passed. The executable changed
along with 60 libraries whose dependency and symbol inventories were
unchanged. Compared with 441, executable text fell by 12356 bytes,
BSS by 1824 and GOT by 1116, while data.rel.ro grew by 1760.
Installed soffice.bin shrank from 49046408 to 49038816 bytes. Manifest
SHA256 1aa017f716a5f8904ae0c117de355befeab0ad035d431426fdc0958ab5590557.

No new guest or hardware results. Check actual menu updates and
clipboard exchange with CDE on first and repeat use in the next
integrated workload. Compare paging and CPU with 429 and 440.

### Constant initialization of ODF conversion tables (443)

The 418 execution trace recorded all 44 of the removed shared XML
startup functions in all six launch windows. Their covered instruction
ranges totaled 19236 bytes. This is historical coverage at 64 MiB.
It does not measure disk traffic or memory saved.

Use the upstream token and string map constructors unchanged apart
from constexpr. The casts, field widths, enum values, string lengths,
ordering and sentinels remain in the upstream definitions. A new
source export gets the header through the existing startup-tables.py
step of apply-source.sh. That step now applies the 442 add-on and
clipboard edits as well. The original three files matched the pinned
bed95d99799e source blobs. Ran the startup step on a disposable subset.
Compared the generated header, add-on and clipboard sources and the
previous font and namespace edits with the actual cross-build inputs.
This did not exercise a clean gbuild of the entire suite.

For the incremental replay, use the unchanged configured source and
442 desktop profile, the generated and changed source directories
under the profile source root, the 415 narrow desktop and editor
headers and the 434 ordered Writer input list. Use an empty output.

    python3 -IB "$media/check-xml-enums251.py" "$src"
    python3 -IB "$media/build-xml-enums251.py" "$src" "$build" "$profile" "$sources" "$narrow" "$writer_list" "$out" 4

The host sanitizer fixture checked both header versions using integer
stand-ins of the declared widths. It covered the complete 16-bit
signed and unsigned ranges, boolean and enum values, names, lengths
and sentinels. Three changed declarations or duplicate applications
were rejected. The dry run reported missing Git metadata in the
source export. All 50 gbuild controls reproduced byte for byte and
the two builds of all 50 changed objects agreed. The compiler accepted
constinit on all 189 definitions in a separate syntax pass against
the selected source files. Only the header needs to change in a
fresh build.

Use the output object list to replace the 49 corresponding inputs in
a private desktop profile. Substitute the Writer xmlithlp.o in both
its list and ordering script. Repeat the 442 desktop link and the 438
Writer raw and private links. Use each new unspecialized Writer map
for stream-init251.py prepare and verify. Check both desktop variants
and both Writer variants against 442 and the matching 438 editor links.

    python3 -IB "$media/check-xml-initializers251.py" "$src" "$previous_desktop" "$desktop" "$previous_editors" "$editors"

The four SPARC constructor lists lost only the expected XML entries.
Other constructors retained their original order. Both termination
lists and all dynamic symbol contracts matched. The desktop control
and trial retained 17842 and 17851 dynamic records. The SS2 profile
now requires --constant-xml with --shared-streams. The shared desktop
ABI reference still has 192 constructors before stream consolidation.

| Link measurement | 442 | 443 |
| --- | ---: | ---: |
| Fixed desktop constructors | 152 | 108 |
| Writer constructors | 32 | 31 |
| Desktop text bytes | 35784812 | 35760568 |
| Desktop read-only data bytes | 4355368 | 4361160 |
| Desktop BSS bytes | 151560 | 144464 |
| Desktop data.rel.ro bytes | 1899348 | 1900572 |

Recomputed 438 lookup placement, matching the control before replacing
Writer. Refreshed 3435 name offsets from the 442 pre-order package.
The intermediate desktop had 1856 dynamic relocations in both builds.
After final binding, compare the non-PLT relocations by target section,
type, symbol and non-relative addend. All 753 desktop records matched.
Writer lost one relative relocation. At 4 KiB the final desktop targets
span 58 pages versus 56, and Writer 56 versus 55. At 8 KiB the counts
remain 33 and 36 respectively. These are page locations, not fault
counts. Check the extra 4 KiB page exposure in the next integrated run.

Staged the ss2 profile and ran check-launch251.py and verify-source.py.
All 3227 files, modes and checksums passed with 230 office images, 16
SDK dependencies, six host launcher simulations and error propagation.
The source checks covered 91 replay and four initial inputs plus Python
and shell syntax. External build archives were outside this check.
Compared with 442, soffice.bin shrank by 22728 bytes and libswlo.so by
584. The other 59 changed libraries retained identical text. All changed
images retained their dynamic contracts. Installation manifest SHA256
f520af0be2dabe777cf321046887678f2670ff48e6592f8512ace42bc66f2a7e.

No new guest or hardware measurement. Recheck field codes, style and
animation import and export, Writer table formatting and the usual
16 MiB workload with the next combined package.

### Deferred document metadata and fixed path variables (444)

The historical 418 trace reached document metadata initialization and
path substitution during all six launches. Reverse substitution was
outside those windows. Counts of calls and current resident pages cannot
be inferred from that coverage.

Use the 443 profile and SDK. Run startup-tables.py on a clean subset of
the source export and compare the two generated files with the overlay
from desktop-objects251.py. The 22 desktop units matched the inventory.
A missing pair and an extra file were rejected. Rebuild the original
and changed sfx2/source/doc/SfxDocumentMetaData and
framework/source/services/substitutepathvars with the sfx and fwk
commands. The source copy lacks Git metadata and both compilations of
the path service warned about the unused constructor. Both original
objects reproduced byte for byte. Both path objects define the UNO
factory and contain impl_initialize. Replace the pair together in a
private profile and repeat the 443 desktop links.

Blank properties use default values until a write requires the tree,
or cloning or serialization requests it. Existing metadata remains in
its original DOM. Collect the first singleton and all list occurrences
during one sibling walk. Keep unknown fields and duplicates in place.
Capture PATH at initialization and convert it once on demand. Snapshot
the original reverse-search lengths before transient work values can
change. Sort only on reverse lookup.

Use the ss2 profile with --metadata-slots, --constant-xml and
--shared-streams. For this transition only, use desktop-names251.py
metadata with 443's pre-order program, order file, the new pre-order
program and the output order file. Use refresh for later identical
inventories. Stage both packages with the same inputs and check the
updated name order and diagnostics. With each comparison directory
holding inputs, newplain and install, run

    python3 -IB "$media/check-metadata-demand251.py" "$src" "$previous" "$current"
    python3 -IB "$media/check-launch251.py" "$current/install/tree"
    python3 -IB "$media/../../verify-source.py"

The host sanitizer fixture uses generated methods with stand-ins for
UNO nodes and path conversion. The last rotation of 136 children took
2365 child visits with the repeated reference scans and 136 in the
new index. This counts visits, excluding field comparisons. Covered all
27 fields, wrong namespaces, first versus repeated values, reset,
missing provider and parent creation failures, retry and reuse. Checked
20 fixed names, direct case sensitivity, folded substitution, repeated
initialization, reverse ordering, excluded variables and PATH failure
recovery. Four upstream mutations were rejected.

The initial strict link comparison detected five disappearing weak
functions from the two removed private map types. No new exports.
The migration requires exactly these five additional weak definitions
to disappear relative to 443, alongside the previously reviewed four
AutoCorrect functions relative to the original shared core. Compared
both raw links and both packages. The control had 17842 then 17837
dynamic records, the trial 17851 then 17846. Neither package's 228
shared libraries contained a removed name, strong or weak import.
Extra or partially removed symbols failed the comparison.

Trial text decreased by 3108 bytes and dynamic strings by 852. Read-only
data grew by 936, data.rel.ro by 248 and GOT by 4. The 108 constructors
remained. The same 753 non-PLT relocation records by section, type,
name and non-relative addend span 55 versus 58 previous 4 KiB pages
and 32 versus 33 previous 8 KiB pages. Actual faults are unmeasured.

Verified all 3227 files and modes, 230 office images, 16 SDK dependencies,
six host launch cases and failure propagation. The executable decreased
by 552 installed bytes. The other 60 changed images retained identical
text and dependency and symbol contracts. The source verification covered
92 replay and four first-build inputs plus shell and Python syntax.
Installation manifest SHA256
e86bd060569c3b8aa2ad8ad7be13b748afbf6a20208af479ea729a4efee61b00.

No new guest or hardware measurement. Include real UNO property listeners,
cloning, user-defined fields, metadata round trips, path substitution
and the prior UI and clipboard checks in the next combined workload.
Check launch and first-use latency, allocations, CPU and paging against
429 and 440 before attributing savings.

### Integrated 16 MiB SS2 workload for 441 through 444 (445)

Install the 444 manifest in a private 64 MiB QEMU overlay as for 440.
The ISO SHA256 was
98d1d8be9629f925d373dd4165f2d39792f81d7c8580f885f2a7aac301f40dde.
All 3227 files verified on the ISO and installed UFS volume. After font
setup and shutdown, use a separate overlay for the 16 MiB session.
Solaris 2.5.1 reported 16 MiB, CDE used an eight-plane 1152 by 900 GX
screen and QEMU limited the disk to 4194304 bytes/s. The guest ran one
application at a time. No physical SPARC or physical SCSI measurements.

Repeat the 440 checks with 440 as reference. Also run

    python3 -IB "$u/check-saved-properties251.py" "$vm440" "$vm444"

Require the complete properties tree of the standard fixtures, including
generator, cycle count, namespaces and statistics. Validate both clock
values separately. This also passed on 435 versus 440. Changing Writer's
page count, cycle count, duration, date or root was rejected. The saved
files retained Calc 21, its doubling formula and 42, both Writer paragraphs
and the Draw edit and 24 pages. This exercises real serialization. Custom
fields, metadata cloning and listeners still need separate coverage.

**Rendering failed.** Keep the 173 probes and compare-suite251.py
--check-render unchanged. Two of the 17 checks failed on Writer's second
page after entry and Down. Both RGB regions at (254,656,328,678) matched
419 exactly with SHA256
cbe927755ec170281eb9de80872948829989b33ee6381dcecfed8276e0df04c3.
Relative to 440 there were 78 and 77 new red pixels respectively under
the word Second. The other differences fit the caret. The cause of the
intermittent underline remains open. The lost first paragraph from 419
did not recur. Navigation, margin and scrollbar checks and all seven
Draw preview strips passed. All eight Calc frames, five of ten Writer
frames and six of seven Draw frames matched 440 exactly.

The aggregate comparison also rejected the render mismatch. For
diagnosis retain the independent phase and file reports (31 phases,
267 file records). Use measure, combine and metrics in compare-cost251.py
as for 419 and run cpu-windows251.py --host-context, the deferred provider
and launch-context checks independently. Guest I/O includes swap, read
ahead and the interval between launches. CPU, faults and sampled peaks
cover LibreOffice. The 444 rows are diagnostic only.

| Run | Read MiB | Swap read MiB | Write MiB | CPU s | Major faults | Peak RSS KiB | Heap extent KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 429 | 1175.613 | 253.570 | 191.458 | 94.642 | 139337 | 9640 | 3872 |
| 440 | 1187.355 | 254.664 | 196.248 | 103.266 | 141046 | 9796 | 3848 |
| 444 | 1160.187 | 246.688 | 193.326 | 132.716 | 136506 | 9820 | 3848 |
| Calc | 386.804 | 78.801 | 63.241 | 45.941 | 45116 | 9820 | 3096 |
| Writer | 377.244 | 76.859 | 59.133 | 43.612 | 44299 | 9272 | 3296 |
| Draw | 396.139 | 91.027 | 70.952 | 43.163 | 47091 | 9204 | 3848 |

The six launch windows read 767.449 MiB versus 802.232 in 440.
Installed-file reads fell from 482.396 to 463.048 MiB, including
331.647 MiB repeated within a launch versus 350.480. Repeated code
reads fell from 177.00 to 170.01 MiB. Repeated symbol record reads
fell from 19.62 to 15.29 MiB. Interaction, save and exit reads grew
from 149.604, 80.282 and 154.568 MiB to 150.121, 84.403 and 157.281.
No reduction in overall peak RSS or heap extent. Writer heap extent
grew by 176 KiB. The 429 run remains the passing performance reference.

The six timed launch windows including automation took 866.99 s versus
754.57 s in 440. Host swap-outs during those windows totaled 5023.56 MiB
versus zero in 440. QEMU reported zero process page-ins in both. This
does not isolate the cause of higher CPU or elapsed time. The first
matching recurring Down and Back frames occurred at 1.53 and 1.54 s
for Calc, 1.02 and 0.51 s for Writer and 1.01 and 0.51 s for Draw,
sampled about twice a second. No speed or usability qualification.
The ordinary, deferred provider and launch-context checks passed.
The private overlays, installation disk copy and ISO were retired
after capturing the results.

### Private spelling service for the SS2 profile (446)

Build against the configured Hunspell 1.7.6 source from the pinned
LibreOffice tree. The patch applies to a copy of the static library
used by libspelllo.so. It relies on the existing GetLinguMutex guards
in SpellChecker::isValid and SpellChecker::spell. Keep the system
Hunspell and other clients unchanged.

Use the 444 shared runtime inputs and the existing desktop251.py
link workspace. The argument to the build script must contain the
control and shared libspelllo.so files and the shared libstdc++.so.6.
Run in the SPARC cross-build container with an unused output directory.

    python3 -B "$media/hunspell251.py" "$standard" "$work"

All 11 original objects must reproduce before the private archive
is replaced. The original control and shared links must reproduce
byte for byte. Copy only candidate/control/libspelllo.so and
candidate/shared/libspelllo.so from that work directory to the
corresponding directories under the new inputs/runtime/spelling.
Retain inputs/runtime/standard. The ss2 profile requires both pairs.

On the host, use the configured source tree, the original fixture
directory and the tests directory from the same Hunspell release.

    python3 -IB "$media/check-hunspell251.py" "$hunspell/src/hunspell" "$fixture" "$hunspell/tests"
    python3 -IB "$media/stage-integrated251.py" ss2 "$inputs" "$package" "${sdk[@]}"
    python3 -IB "$media/check-launch251.py" "$package/tree"
    python3 -IB "$media/../../verify-source.py"

The host probe advances a test clock immediately before the lowercase
lookup of an initial capital. Both versions accepted Second at 250 ms.
At 251 ms the original rejected it. The candidate accepted Second and
rejected Secondx. The normal entry deadline still applies. Only the
primary spelling request for a short, simple lookup in one dictionary
can finish its root lookup after that deadline. A miss cannot enter
affix search on an expired budget. Roots requiring an affix and words
with case, compound or forbidden restrictions retain their checks.
The delayed Roots case still fails after the deadline. No test clock
or allocation probes ship.

The direct spelling result, flags and root matched the original for
1,472 input lines in 252 upstream good and wrong lists. This comparison
uses each line as a word without CLI tokenization. It measures parity
with the original library. Other checks cover 60 stream boundary cases
including embedded NULs and overlong lines, nested BREAK, numeric
flags, compounds, ignored characters, morphology and an absent word
list. The host probe looked up every generated entry at four sizes.
The same host comparison passed with AddressSanitizer and
UndefinedBehaviorSanitizer enabled and recovery disabled.

| Host operation | Original new calls | Candidate new calls | Original requested bytes | Candidate requested bytes |
| --- | ---: | ---: | ---: | ---: |
| Open fixture | 31 | 24 | 302918 | 47338 |
| 2,000 valid checks | 4000 | 2000 | 68000 | 20000 |
| First suggestion | 50 | 56 | 3001 | 3429 |
| Repeat suggestion | 50 | 50 | 3001 | 3001 |
| Open 25,000 words | 55 | 50 | 1683056 | 1488916 |

These are cumulative requests to the host scalar operator new. The
suggestion manager stayed absent through the ordinary checks, was
created once on first suggestion and reused. Both calls returned second
for secnd. Compound validation can request the manager itself. The
SPARC parse_file prologue reserves 16,536 bytes instead of 65,688.
The FileMgr allocation there fell from 65,928 to 1,360 bytes.
An unusually long line can still request the remaining input buffer.
The shared image occupies 871,132 bytes in either build. Its text grew
by 892 bytes and writable segment size was unchanged.

A second cross-build reproduced both new images. The SS2 stage checked
the export contract, needed libraries, strong and weak references and
read-only frame encoding. It rejected each original link substituted
for its replacement, a stale installed image and absent input.
All 3,227 staged files and modes were checked against 444. Only
libreoffice/program/libspelllo.so changed. Both launcher modes passed.
The SHA256 of the 446 package manifest was
263b2f8c7101bad410d5f56b612bae61a0f980995911491a19b5a8ca3f800036.

Keep the 445 screen checks, dictionary and automatic spelling enabled
for the next combined SS2 workload. The 444 guest has no per-word
timing trace proving a timeout. Actual rendering, first-use latency,
resident memory, CPU and paging effects remain unmeasured on the target.

### Configuration paths and linguistic settings on demand (447)

Apply the config-paths step of config-node-build251.sh to the 435
config-listeners output. Retain its generated registry inputs and the
446 spelling pair. Rebuild the four document service links, replace
only libconfigmgrlo.so in each group and its control copy in libraries.
Use config-demand251.py and desktop-objects251.py to regenerate the
two unotools consumers. Refresh the desktop order against 444 with
desktop-names251.py refresh. The spelling-only change in 446 did not
affect that executable or order.

Run the access comparison in separate directories containing each
provider's native objects. Set SST251_RUN_PATHS=1 for both and
SST251_CHECK_PATHS=1 only for the new one. Use the same registry
and group data for both.

    bash "$media/check-schema-branches251.sh" "$lists" "$native" "$reference" "$registry" "$groups" access current
    python3 -IB "$media/check-config-batch251.py" "$src"

The first test uses the real configuration provider. Both ordered key
lists matched across 1,724 lines. For two shared drawing defaults,
two hierarchical presence tests and two scalar reads made eight
allocation requests originally and zero after the change. Repeating
the four operations 100 times made 800 and zero requests respectively.
The original detached two defaults. Both remained shared in the new
provider until modification. Checks include absolute paths, malformed
paths, missing properties, multi-property errors, pending edits and
commit. Filter discovery still covered 243 filters and 185 types.
Overrides, a missing provider, repeated errors and unrelated reads
passed independently.

The second test compiles the original and generated consumer methods
with a counting stand-in for the property service. Thirty paths needed
eight parent lookups while all 30 live attributes were read. It checks
failed lookups, reordered notifications, late overrides, retry and
a single subscription. Tree-only callers can skip the option values
and listener. The first option access still requests all 30 properties.
The counts apply only to those host operations.

The original desktop objects and all four original configuration links
reproduced. Both new desktop links retained their dynamic symbol
interfaces. The trial had 17,846 dynamic entries in both builds.
Desktop text grew 596 bytes plus 152 bytes of exception data. The
ordered configuration library grew by 32 bytes on disk. Neither
change establishes a RAM or paging improvement.

The package passed both launcher modes and source verification.
All 3,227 file hashes and modes were checked. Of 61 changed images,
only libconfigmgrlo.so changed size. The executable retained 753
non-PLT relocations on the same 55 4 KiB pages by count, with 32
8 KiB pages. Its relocation records and those of libswlo.so matched
by section, type, name and non-relative addend. Package manifest SHA256
33735e92edc63e8e5c89c20f0e6925a31ad06b6f251d4704ab6c5c85e87b2fe9.

The 446 and 447 changes still need a combined guest run. Retain the
original Writer screenshot checks, test first and repeated access to
language options and overrides, and compare launch, edit, save, reopen
and exit with 429 and 440. Record host paging separately.

### Form teardown, toolkit property lookup and profile recovery (448)

The older 418 execution trace had entries for
FmFormView::DeleteDeviceFromPaintView, SdrPageWindow::GetControlContainer,
VCLUnoHelper::CreateControlContainer and ImplGetPropertyInfos in intervals
8, 10, 29 and 31. These intervals include closing Calc and Draw. The
64 MiB trace has no process IDs. It cannot identify call stacks or
count constructed controls. In the 444 run
175,088 bytes of guest reads overlapped desktop functions whose names
contained CreateControlContainer, ImplGetPropertyInfos, UnoControlContainer,
UnoControlModel or UnoPropertyArrayHelper. All occurred in exit windows.
That includes read-ahead and cannot be credited as a saving.

Run the host checks against the source export and unpacked build zlib.

    python3 -IB "$media/check-control-demand251.py" "$src"
    python3 -IB "$media/check-backup-memory251.py" "$src" "$build/workdir/UnpackedTarball/zlib"

The first fixture exercises the original and updated removal and
deactivation bodies with a counting page window. An unused window
previously created a control container on removal. It now remains
empty. Existing containers are still removed, including one created
after the first deactivation. The selection and activation paths retain
their original behavior. Only a nonempty container can be registered
in FmXFormView::addWindow.

The property comparison uses opaque stand-ins for C++ type arguments.
It compared all 180 original names, IDs, attributes, dependency flags
and type selectors and checked all 65,536 ID slots. Reading the names,
IDs and flags originally requested 180 types and now requests none.
GetPropertyType obtains the canonical cppu type at the point of use.

The second fixture uses the PACK entry methods, in-memory file handles,
allocation tracking and zlib 1.4. On a 50,000-byte repeated input the
old reader returned success with two outstanding allocations. It also
reported success when the last compressed byte was missing. The new
reader pairs inflateInit with inflateEnd, requires a complete stream
and checks both lengths. Truncation, trailing data, damaged trailer,
wrong output length, short writes and failed repositioning were rejected.
An equal-length compressed payload would be read as raw by both readers.
The writer now stores raw bytes in that case. The test found one such
case among lengths 1 through 127.

Forty inputs covered both stream directions across generations,
including repeated and pseudorandom content at window boundaries.
All candidate allocations were released. At 4,096 input bytes the
host encoder requested 55,120 bytes versus 153,424. The latter cost
is unchanged for inputs above 16,122 bytes. The two transfer buffers
use 4,096 bytes each instead of 16,384. Compression level, the profile
selection and two-copy policy remain unchanged. These checks do not
exercise full profile rotation or a live safe-mode recovery.

For incremental replay start with the 447 desktop. Regenerate the
backupfilehelper.cxx overlay from backup-memory251.py and the two
ordinary sources through desktop-objects251.py changed_sources.
Rebuild backupfilehelper, toolkit/source/helper/property and
svx/source/form/fmview. The three control objects matched 447 byte
for byte. The trial link has 19,008 fewer bytes of .text, 2,432 more
of .rodata, 720 more of .data.rel.ro and 48 fewer of BSS. The dynamic
symbol contracts are unchanged at 17,837 and 17,846 records for
control and trial respectively. Refresh the desktop order against 447.

The installed executable decreased from 49,015,536 to 48,999,872
bytes. Its 753 non-PLT records still span 32 8 KiB pages, but the
4 KiB count increased from 55 to 56. All 3,227 file checks and mode
comparisons passed. The 61 changed images retained their dynamic
interfaces. The program check found 230 office images and 16 SDK
dependencies. All six launcher cases, diagnostics and failure
propagation passed. The installation manifest SHA256 was
39da005f37a51d8a01425aba0ab5920247e5f79e3a245c8c53149b8561911fc7.

Carry forward the 445 rendering comparison and actual saved document
checks in the next integrated guest workload. Host allocations and
image sizes cannot establish savings under the 16 MiB guest limit.

### Combined SS2 test of spelling, configuration, controls and backup (449)

Install the 448 package with 64 MiB and the procedure for 440, then
shut down that guest. The ISO SHA256 was
e9ea1519072a7dc954dea0b10cc4a1dff2fe7d1854276c056421d98bce7b7073.
All 3,227 files passed verification on the ISO and installed UFS
volume. Use a separate child overlay for the measured run. Solaris
2.5.1 reported 16 MiB and CDE used the 1152 by 900 eight-plane GX
display. QEMU limited the disk to 4,194,304 bytes/s. Run the same
application sequence and checks as 445 with 440 as reference.

The original 17 content probes and seven preview strip checks passed.
The Writer second-page and Down regions both matched the original
expected RGB hash beginning c13c1f1517b6f5af. The unexpected underline
from 444 did not appear. A single run cannot show what caused that
intermittent difference. Eight of eight Calc frames, four of ten
Writer frames and six of seven Draw frames were identical to 440.
The seven other differences were confined to two-pixel-wide caret
regions. The saved-properties comparison passed for all three files,
including 21 doubled to 42 in Calc, both paragraphs in Writer and the
Draw edit with all 24 pages. Navigation, ordinary workload, deferred
provider and launch-context checks passed. The guest did not exercise
safe-mode restoration, all form types or interactive language settings.

| Run | Read MiB | Swap read MiB | Write MiB | CPU s | Major faults | Peak RSS KiB | Heap extent KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 429 | 1175.613 | 253.570 | 191.458 | 94.642 | 139337 | 9640 | 3872 |
| 440 | 1187.355 | 254.664 | 196.248 | 103.266 | 141046 | 9796 | 3848 |
| 444 rendering mismatch | 1160.187 | 246.688 | 193.326 | 132.716 | 136506 | 9820 | 3848 |
| 448 | 1185.122 | 252.566 | 192.398 | 196.061 | 139037 | 9484 | 3784 |
| Calc | 397.875 | 80.824 | 62.854 | 49.920 | 46524 | 9484 | 3088 |
| Writer | 387.984 | 80.867 | 59.717 | 76.252 | 45361 | 9356 | 3040 |
| Draw | 399.263 | 90.875 | 69.827 | 69.889 | 47152 | 9436 | 3784 |

Guest I/O includes read-ahead, swap and transitions. CPU time,
major faults and sampled memory belong to the single office process.
The six launch windows read 797.688 MiB, of which 481.831 MiB came
from the installation and 350.304 MiB was repeated within each launch.
Repeated .text reads were 178.09 MiB. Interaction read 143.421 MiB,
saving 89.318 and exit 154.113. The same control-construction symbol
selection as 448 overlapped 50,140 exit read bytes and 22,040 other
read bytes. Overlap does not prove which routines ran. The lower
teardown traffic did not offset the launch increase relative to 444.

The six launch windows including automation took 819.45 seconds.
Mac swap-outs totaled 721.688 MiB during those windows. QEMU reported
zero process page-ins. Writer reopen took 184.97 seconds with
41.273 seconds of guest application CPU versus 120.93 and 10.849
respectively in 440. QEMU CPU bounds for those windows were
117.82–125.54 and 116.59–124.61 seconds. The largest host poll
cost rose from 9.37 to 633.30 ms. Keep these counters separate.
The guest CPU increase is unresolved and no speed gain is established.

Using visual-nav251.py the first matching recurring Down and Back
frames occurred at 2.52 and 2.03 seconds in Calc, 1.02 and 0.52 in
Writer and 1.53 and 1.54 in Draw. These observations have roughly
half-second granularity. The 429 performance reference remains in use.
No 16 MiB usability or physical SPARC qualification. Retired the two
private disks, cloned installation disk and ISO after retaining the
phase reports, launch samples, traces and 25 application captures.

### Bounded command lookup and Motif scanlines (450)

#### Distinguishing host cost from guest work

Compare the archived host-context output of cpu-windows251.py for
429, 435, 440, 444 and 448. For each of the 24 later launches divide
Solaris application CPU milliseconds by the corresponding 429 value.
Do the same independently for median Mac host-watch251.py poll cost.
Pearson correlation of those ratios was 0.978, or 0.948 excluding the
448 Writer reopen. Polling includes running ps and vm_stat on the host.
Both measures may respond to host load. These data cannot establish
causation or calibrate guest CPU.

Read the two Writer reopen watch streams with phase-cost251.py counts,
ending at the serial marker from report(marked=True). Split at the
first complete sample at or above 10000 cumulative major faults and
the first sample at the final marked count. Samples may cross a
boundary by many faults. These are progress markers, not code regions.

| Writer reopen | First marker | CPU through marker | Remaining CPU to final fault count | CPU after that sample |
| --- | ---: | ---: | ---: | ---: |
| 440 | 10184 | 6.773 s | 3.961 s | 0.115 s |
| 448 | 10071 | 11.920 s | 29.037 s | 0.316 s |

Thus 25.076 of the extra 30.424 CPU seconds were in the later
fault-bearing interval. The QEMU CPU brackets overlap, while host
median poll cost increased from 6.895 to 31.579 ms. Keep the raw
regression open. Compare under similar host conditions at the next
integrated run. Do not divide the measured CPU by the poll ratios.

#### Shared interface work

Using executed251.py on the 418 diagnostic, match desktop block
positions and full fingerprints to the 416 text. Select entries
with at least one open-start or reopen-start bit. The command
catalog find function accounted for 1681284 block entries, all
confined to launch bits. The Surface251 pixel callback accounted
for 10961603 entries on blocks with a launch bit. The latter includes
other phases. These counts describe block entries. They do not measure
instructions, per-phase CPU time or individual function calls.

Generate command-table251.inc with command-table251.py from the staged
share/registry. Generate command-index251.inc using command-index251.py
catalog on that file. Retain enumeration order, first-definition wins,
default and override precedence and lazy decoding. Bucket and tag hits
still compare the entire key. The four read-only directories cost 792
extra bytes in total. The preliminary linear probing variant required
more space and was discarded.

With both generated includes in the working directory and media251 as
the recipe directory, run the following against the old and new catalog
pairs. The canvas fixture uses only the new reader.

    clang++ -std=c++20 -Os -I. -Wall -Wextra -Werror "$recipe/check-command-index251.cxx" -o catalog
    ./catalog
    clang++ -std=c++20 -O2 -Wall -Wextra -Werror -fsanitize=address,undefined "$recipe/check-canvas-read251.cxx" -o pixels
    ./pixels

The original and revised command tests agreed on 2231 rows, 2230
distinct keys across the four separate tables and all 5196 merged
flag triples. The revised checks include prefixes, one-bit mutations,
embedded zeroes, bucket coverage and a forced key collision. They also
passed address and undefined behavior sanitizers. Count one key
comparison for each original binary search midpoint or revised
matching tag, including unsuccessful exact comparisons. Search once
per input row, then repeat after appending an exclamation mark to
each key. Both searches returned the same row or absence in each case.

| Catalog | Hit comparisons before / after | Miss comparisons before / after |
| --- | ---: | ---: |
| Generic | 8957 / 1053 | 9944 / 119 |
| Writer | 4417 / 566 | 4950 / 29 |
| Calc | 2918 / 392 | 3289 / 17 |
| Draw | 2294 / 319 | 2598 / 11 |

This excludes hashing and directory probes. The bitmap reader retains
a scanline only during a paint and advances a quotient and remainder
for consecutive scaled columns. Keep the native callback contract
and use the original bitmap access for row direction and palette
conversion. The surface loses its persistent Size. The temporary
reader gains a row pointer and six integers. The bottom-up fixture
passed 1188540 comparisons, including clips, jumps, repeated columns,
mirroring, downscaling and upscaling. In a separate host fixture the
original and final begin, pixel and end callback bodies matched over
102240 pixels with zero, negative and positive offsets. Neither test
exercises Motif, a live X colormap or a physical display.

#### Cross-build

Use the 448 profile and SDK. Regenerate the framework command source
and includes as in 400. Use desktop-objects251.py native flags for
command-index and motif-builder, including -ffunction-sections on
motif-builder. Refresh canvas-owned251.hxx and canvas-read251.hxx
in the archived source overlay. Use the same private headers and
gbuild flags as 448 for vcl/source/helper/commandinfoprovider.
The baseline reproduced all three SPARC objects byte for byte.
The provider still reproduced with the revised include. The new
command object grew by 896 text and read-only bytes combined.
The Motif object grew by 436 text and read-only bytes and lost
24 writable bytes.

Repeat the 448 control and class-runtime251.sh links. Both dynamic
symbol inventories matched at 17837 and 17846 entries respectively,
including name, type, binding, visibility, definition and version.
The trial .text grew by 556 bytes, .rodata by 776 and unwind sections
shrank by 32 combined. Writable data and BSS totals stayed unchanged.
Refresh the name order against the previous plain image and run the
ss2 staging profile. The refresh moved 3431 offsets and passed its
static comparisons.

The image audit covered 230 office images and 16 SDK dependencies.
All 3227 paths, modes and hashes were checked. The executable and 60
shared libraries changed content without changing installed file
sizes. The dynamic interfaces and dependencies checked by
the staging and ABI audits passed. The desktop had the same 753
dynamic relocations across 56 writable 4 KiB target pages. Six host
launcher cases, diagnostic and failure handling checks and
verify-source.py passed. SHA256 of the installation manifest was
0c94d8f45bd7285acda3056229f1c7b26306f3914a14742ca88db8e50b00572f.

No guest or physical system run for this package. Include the menu,
toolbar, scaled and mirrored images with the next combined Writer,
Calc and Draw test. CPU, peak memory and paging gains remain unverified.

### Shared command enumeration, properties and formatting (451)

The app and view dispatch providers call SeekGroup and FirstSlot for
every group. RegisterInterface appended all inherited group IDs again
for each interface. NextSlot also compared a child index with the parent
group count. These indices can differ even for the same group.

Merge unique IDs in first-seen order with Intern first. Keep distinct
commands within a group, including commands from different interfaces.
Look up the matching parent group by ID when starting enumeration.
Each pool iterates its parent first, then its own slots. Preserve the
public API and the first name match. GetSlot uses a view and strips
one literal .uno: per inheritance level as in the original recursion.

SfxItemPropertyMap uses a sorted vector with unique UTF-16 names.
Stop searching on equality and skip only prefixes shared by both
bounds. No additional dictionary is retained. In SfxItemSet, keep
explicit, invalid and disabled items authoritative. HasItem only asks
whether the result is SET, so its helper can skip default-range probes.
Keep the access tracker inside the helper. Deep Set traverses range
intersections in order and checks whether an empty chain still requires
tracking before skipping it. Keep the shallow path and the original
pool insertion logic.

Run from media251 with the configured source tree. The host test
compiles both versions of the actual method bodies with fixture
dependencies, address sanitizer and undefined behavior sanitizer.

    python3 -IB check-dispatch-work251.py "$src"

The baseline returned ten group entries for six distinct groups.
The revision returned six with all eight commands once in the expected
order. Additional checks covered a third inheritance level, a null
interface, late addition of parent groups, repeated enumeration,
literal prefix and case rules, property prefixes, embedded zeroes and
non-ASCII keys. Formatting cases covered disjoint and overlapping
ranges, inherited items, disabled and invalid values, reused output
pointers, tracking and a range ending at 65535. The largest boundary
case deliberately spans the whole ID space. Its iteration counts do
not represent typical documents. Each of the nine separately mutated
method bodies was rejected by the source overlay.

A separate host comparison used all 2231 installed command keys in
catalog order, each also queried with an exclamation mark appended.
Both versions returned the same slot IDs. Calls to the substring
copy operation fell from 4458 to zero. An additional 35848 altered
UTF-16 lookups agreed with a set of unique names. For 4000 generated
formatting cases (mt19937 seed 451, three source levels), the ordered
copied IDs and three access logs matched byte for byte. This measures
fixture behavior, not memory or time on Solaris.

Rebuild with the 450 profile. The changed_sources inventory increased
from 25 to 29. All four original SPARC objects reproduced exactly.
Use gbuild -Os with function sections for msgpool, objface and itemprop
and retain the private header selection for itemprop. Use the existing
speed settings for itemset. Replace these objects together, then
repeat the control and class-runtime251.sh links and name refresh.

| SPARC object | Text and read-only bytes before | After | Writable data before | After |
| --- | ---: | ---: | ---: | ---: |
| msgpool | 4854 | 4188 | 448 | 400 |
| objface | 2732 | 2599 | 752 | 748 |
| itemprop | 14051 | 13935 | 2636 | 2636 |
| itemset | 16823 | 16351 | 1888 | 1888 |

The final trial link lost 1280 bytes of .text, eight of .rodata and
84 of unwind and exception tables. Writable data and BSS stayed the
same. The control and trial dynamic inventories retained 17837 and
17846 symbols respectively with unchanged name, type, binding,
visibility, definition and version. The refresh moved 3431 offsets
and passed the static comparisons.

Stage the integrated ss2 profile and run check-launch251.py and
verify-source.py. All 3227 paths, modes and file hashes passed.
The image audit covered 230 office images and 16 SDK dependencies.
The desktop and 60 libraries changed without changing installed
sizes or dependency and symbol inventories. The desktop retained
753 dynamic relocations across 56 writable 4 KiB pages. Six host
launcher cases, standalone diagnostics, failure handling and source
verification passed. The SHA256 of the installation manifest is
ec3c85e3d8814963a3b17f4d9eca3be8cf883f9eb22e3c4989ffc5c31b659896.

No guest or physical measurements for this package. Include group
enumeration, menu commands and inherited formatting in the next
combined test. No runtime CPU, paging or RAM reduction is established.

### Shared schema identities and path storage (452)

Use the 447 config-paths tree and its standard registry. Run the
config-names step with the absolute registry path as the fourth
argument to config-node-build251.sh. It verifies the original
registry-words251.hxx against the same installed inputs before
regenerating it. Keep the previous hash directory size. The 841
existing keys are followed by 69 component and 71 template names.
Only the text is shared. A match requires the complete spelling.
Do not cache the node, provider, setting, layer or user input.

Both XML parsers and the UTF-16 path resolver use the same literal
storage. A complete single name can keep the caller's string.
Ordinary paths still resolve every segment, validate the parent
and track the finalized layer. Only a selector needs a reconstructed
canonical path. Keep the trailing slash rule, escaped entities and
wildcard behavior. Unlisted names use their actual contents.

Build fresh native providers with check-filter-discovery251.sh in
fields mode as in 447. Use the same registry for both providers.
Run the following with each set of native objects in its own directory.

    bash "$media/check-schema-branches251.sh" "$lists" "$native" "$reference" "$registry" "$groups" names
    SST251_RUN_PATHS=1 SST251_CHECK_PATHS=1 bash "$media/check-schema-branches251.sh" "$lists" "$native" "$reference" "$registry" "$groups" access current

Repeat the 447 schema checks with SST251_WORDS_REGISTRY set to the
registry used for generation. Enable SST251_CHECK_KEYS,
SST251_CHECK_SEQUENCES and SST251_CHECK_DEFAULTS. Run

    python3 -IB "$media/bench-filter-fields251.py" --groups "$prior/test-discovery" "$native/test-discovery" "$registry"

All ten alternating native Linux ASan observations per provider agreed
on each allocation count and byte total below. These bytes are live
allocations in the fixture. The populations were 903 properties at
discovery and 3455 after expansion in both providers.

| Observation | 447 provider | 452 provider |
| --- | ---: | ---: |
| Initial allocation requests | 8056 | 7399 |
| Initial live bytes | 510802 | 486452 |
| Discovery allocation requests | 3793 | 3787 |
| Discovery and repeat live bytes | 655400 | 630316 |
| Expanded live bytes | 908816 | 883732 |

The paired synthetic test keeping 100 copies of a known path and
template reduced 600 requests to 200 and 48000 live bytes to 1600.
Do not add that result to the registry measurement. The first trial
introduced four allocation requests for four whole-name lookups
and 400 on repeat. Reusing a whole input name restored zero on both
counts. The access fixture now asserts this along with no detach.
All 1724 ordered access lines matched. The checks included 981 words,
971 equal-hash changes, 261 schema paths twice, malformed records,
layered overrides, external provider errors, sibling access, listener
callbacks, first and repeat reads of 243 filters and 185 types.

Use document-link251.py with the same absolute link directory for
control and trial. A different directory added 32 bytes to the file
provider's read-only data through embedded UTF-16 source locations
in filglob and filtask. Reuse only verified outputs. Compare all
four document link variants with the 451 package and refresh the
configuration pair digest in shared-unwind251.py. Use the default
dictionary in table-reads251.py for this package and --legacy-words
for packages using the previous dictionary.

Repeat string-trace251.sh and bench-string-pages251.cxx from 439,
holding both the registry path and compact string allocator fixed.
Compare the trial URL converter in both cases. For the first native
observation the allocator reserved these bytes in 2032-byte chunks.

| Schema fixture | Previous | Revised | Fewer chunks |
| --- | ---: | ---: | ---: |
| Common | 103632 | 77216 | 13 |
| Writer | 107696 | 81280 | 13 |
| Calc | 105664 | 77216 | 14 |
| Draw | 103632 | 77216 | 13 |
| Discovery | 103632 | 77216 | 13 |

After discovery and on repeat the backing was 113792 versus 85344
bytes. Expansion used 144272 versus 115824. This is replay of native
string lifetimes. It excludes large strings and allocator metadata.
It overlaps the allocation comparison above.

All 70 generated source and header hashes checked against the
cross-build. Separate input damage tests rejected all six changed
inputs. The four SPARC links retained the prior library interfaces.
The final text and read-only size rose from 542885 to 556985 bytes,
including 12700 bytes of extra literals. The index remained 8192
bytes. Writable data and BSS stayed at 10412 and 1568 bytes. All
other document libraries matched byte for byte at the original path.

Stage the integrated SS2 package and run check-launch251.py,
check-table-reads251.py and verify-source.py. All 3227 file hashes
and modes passed. Only libconfigmgrlo.so changed, from 554712 to
571064 installed bytes. Checked both dictionary layouts, 230 office
images, 16 SDK dependencies, six host launcher cases, standalone
diagnostics and error handling. Installation manifest SHA256
4471e3e82827c63a0cfcdd971a7fb64dccc85b0c3c7a82eaa9d5e1f72245f7e5.

No 16 MiB or hardware measurement for this package. Check the
read-only table traffic and swap on the next combined guest run.
The native observations do not establish a CPU or RSS improvement.

### SS2 integrated run of command, formatting and configuration changes (453)

Use the 452 manifest, the test procedure from 449 and the 448 run
as reference. ISO SHA256 was
9509255844e62ac3c745d7492aed4ba25061c437af21cc3e45b4e66fae2ba9be.
Verified 3227 files both on the ISO and in the halted 64 MiB install.
On a private child disk, QEMU SPARCstation 2 and Solaris 2.5.1
reported 16 MiB with 1152 by 900 eight-plane GX under CDE. The
virtual disk cap was 4194304 bytes/s. Run the three editors separately.

The saved spreadsheet kept 21, its formula and 42. Writer kept both
paragraphs. Draw kept the edited label and all 24 pages. Saved property
comparisons, navigation, 17 content probes and seven thumbnail strips
passed. All eight Calc and seven Draw frames matched 448 exactly. Five
of ten Writer frames matched exactly and the other differences fit in
2 by 16 pixel caret regions. Both Writer second-page checks matched
the original expected region. Full desktop captures still show part of
the bottom status bar beyond the visible area. The workload exercises
ordinary commands and formatting. It does not test every menu group,
inherited style, dialog or optional provider. The ordinary workload,
deferred service and launch-context checks passed.

| Run | Read MiB | Swap read MiB | Write MiB | CPU s | Major faults | Peak RSS KiB | Heap extent KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 429 | 1175.613 | 253.570 | 191.458 | 94.642 | 139337 | 9640 | 3872 |
| 448 | 1185.122 | 252.566 | 192.398 | 196.061 | 139037 | 9484 | 3784 |
| 452 | 1170.896 | 248.797 | 189.082 | 99.826 | 137523 | 9664 | 3744 |
| Calc | 384.113 | 77.414 | 61.604 | 30.150 | 45109 | 9664 | 3040 |
| Writer | 385.709 | 80.359 | 57.610 | 31.406 | 45217 | 9376 | 3000 |
| Draw | 401.073 | 91.023 | 69.868 | 38.270 | 47197 | 9336 | 3744 |

Disk counts cover the guest including swap, read-ahead and transitions.
CPU and major faults come from the office process. RSS and heap extent
are sampled maxima and can peak at different times. Six launch windows
including automation took 806.79 s with 786.838 MiB of reads. Editing
and navigation read 148.721 MiB, saving 83.698 and exit 150.584.
Relative to 448 the 14.226 MiB overall drop includes a 5.300 MiB
increase in interaction reads. Peak RSS rose 180 KiB.

Using visual-nav251.py, recurring Down and Back matches were first
seen at 2.02 and 1.53 seconds in Calc, 0.52 and 0.51 in Writer and
1.03 and 0.51 in Draw. Sampling is roughly half-secondly. Writer
reopen used 11.089 CPU seconds with 16066 major faults versus 41.273
and 16044 in 448. Median host polling cost for that window fell from
31.579 to 7.481 ms. QEMU had zero process page-ins during launch
windows. Host swap-outs during those windows totaled 286.125 MiB,
all during Calc reopen. The large 448 CPU observation did not recur
under these conditions. Do not attribute the difference to the patch.

#### Separating new reads from rereads after launch

Run from ss2-16 for each completed guest with its own UFS map.

    python3 -IB check-phase-reuse251.py "$vm" "$map"
    python3 -IB phase-reuse251.py "$vm" "$map"
    python3 -IB table-reads251.py "$tree" "$map" "$vm"

Add --legacy-words to the last command for 448. Launch reads
overlapping the literal table in libconfigmgrlo.so rose from 1373032
to 2141436 bytes. All launch reads of this provider increased by
1.777 MiB. This warrants checking the table layout and generated
code as well as the retained string space in the next memory pass.

Identify installation sectors by path and 512-byte file offset.
Start with an empty history at each open and reopen. Count newly
encountered offsets separately for files first seen during this step
and files seen earlier. For each reread identify the previous step
as launch, another action or the same step. The also_at_launch column
overlaps those counts. It includes every fetch of a sector previously
seen at launch in this process window. Exclude swap and the rest of the
system from these categories. Keep End after Writer reopen in scrolling.
Validate all per-file totals against compare-cost251.py, per-file
launch repeats against startup-reuse251.py and both launch partitions
against the total and distinct launch bytes. Synthetic overlap, process
reset, file offset and invalid range checks and both real traces passed.

| 452 operation | Guest read MiB | Installation MiB | New files MiB | New offsets in earlier files MiB | Also at launch MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Editing | 103.668 | 63.109 | 0.880 | 5.113 | 52.948 |
| Scrolling | 45.053 | 22.356 | 0.043 | 0.918 | 20.235 |
| Saving | 83.698 | 51.912 | 0.514 | 4.168 | 43.805 |
| Exit | 150.584 | 67.938 | 0.031 | 4.637 | 59.633 |

Editing, scrolling and saving together fetched 116.988 MiB from
installation sectors already read at launch, 85.16 percent of their
137.378 MiB of installation reads. Of this overlap 41.51 MiB came
from soffice.bin. Within the six launches themselves there were
342.262 MiB of repeated installation reads out of 473.391 MiB,
including 174.14 MiB of repeated text.

For the three initial opens only, sum the unique and total launch
columns by first later activity. Of 63.116 MiB of distinct installation
sectors summed across these opens, 29.861 MiB appeared again during
editing or navigation, 7.685 first returned on save, 2.922 first
returned at exit and 22.648 did not return in the trace. These groups
accounted for 143.811, 29.107, 9.881 and 42.825 MiB of initial launch
traffic respectively. Reopens have a much shorter follow-up workload.
Lack of a later read does not establish lack of use. A page can remain
resident and an observed fetch can include unused data from read-ahead.

Retained the trace and phase reports and 25 full application frames.
Retired the private overlays, cloned installation disk and ISO after
verification. No 16 MiB usability or physical SPARC qualification.

### Default desktop constants and pointer tables (454)

The 452 guest trace includes 27.525 MiB of repeated soffice.bin
.rodata reads and 13.426 MiB in .data.rel.ro during six launches.
These are sector intersections including read-ahead. The earlier data
order covers only a prefix of each section. Small inputs left to the
linker's default order share pages with larger tables.

Start with the 451 desktop links used by 452. Use the 329 reads329,
tags52 and matching 328 soffice.bin from inputs/desktop/lookup, and the
328 GNU link map containing both data regions. The archived map extract
from .rodata through the .eh_frame_hdr header and from .data.rel.ro
through the .dynamic header has SHA256
12613fbd4bcf4c24af2902dd1a856999f03bb57b72f57d6faa6e814f8a0aef4d.
Both the prior and new roots contain desktop/profile and linked with
its order.ld and control and trial subdirectories. From media251 run

    python3 -IB check-desktop-tables251.py "$prior"
    python3 -IB desktop-tables251.py arrange "$lookup" "$map328" "$prior" "$scratch/tables.ld"

Keep the 418 text order and existing data selectors. Match historical
inputs by unique object basename including archive member, section
name and length in both builds. This is a placement hint, with no
assumption that the same bytes or reads will recur in a later build.
Use full observed four-byte words only. Skip ambiguous matches,
merged strings and constants, and new selections over 4096 bytes.
The first prototype exposed overlapping function-local string pools
in the map and was discarded. Reject any remaining overlap.
Rank orders using 907 intervals and conservative eight-byte alignment.
Only ordinary GNU linker input selectors are added. The recipe needs
no additional runtime file, allocation or preloading.

Reproduce both 451 links with unchanged objects under a separate root.
Install tables.ld as desktop/profile/order.ld there, regenerate
control.sha256 from the independent control and run class-runtime251.sh
as in 418. The portable order SHA256 is
fdc22a849aad62eb30a269c385c2b9795a58823894a5671db2a3071b52a49f0f.
Check the final map addresses including actual padding and the
unmoved matched inputs before the 451 name refresh and ss2 staging.

    python3 -IB desktop-tables251.py verify "$lookup" "$map328" "$prior" "$new"
    python3 -IB stage-integrated251.py ss2 "$inputs" "$package" "${sdk[@]}"
    python3 -IB check-launch251.py "$package/tree"

Added 690 constant inputs (45714 bytes) and 687 pointer table inputs
(47012 bytes). The linked trial changed by +32 bytes in .rodata and
-4 bytes in .data.rel.ro. Both links retained executable entry, text
bounds, constructor and destructor sequences and dynamic symbol
contracts. Check functions by address, table exports by input and
offset, and nonzero undefined functions by SPARC procedure linkage
slot. The linker moved the trial procedure linkage table by four bytes.
The negative checks exercise coalesced pools, map bounds, duplicate
and reordered inputs, page regressions, functions, imports and data
addresses. Repeating the portable order generation matched byte for byte.

| Trial, matched inputs only | Calc before / after | Writer before / after | Draw before / after |
| --- | ---: | ---: | ---: |
| First launch 4 KiB pages, constants | 140 / 89 | 135 / 86 | 156 / 92 |
| First launch 4 KiB pages, pointer tables | 134 / 95 | 128 / 92 | 146 / 101 |
| Reopen 4 KiB pages, constants | 157 / 100 | 150 / 95 | 164 / 96 |
| Reopen 4 KiB pages, pointer tables | 148 / 104 | 136 / 96 | 148 / 104 |
| Sum over intervals, constants, 4 KiB | 4617 / 4039 | 3703 / 3244 | 9242 / 7356 |
| Sum over intervals, pointer tables, 4 KiB | 5491 / 4380 | 4533 / 3653 | 10432 / 8056 |

Both links passed the interval, distinct, phase, first launch and
reopen comparisons for each region at 4 and 8 KiB. These counts model
only matched inputs using the training trace. They exclude unobserved
words, unrelated data, swap, kernel read-ahead and eviction policy.

Compare the complete package with 452 after checking both manifests.

    python3 -IB check-desktop-tables251.py "$prior" "$package452" "$package"

Only soffice.bin and 60 private clients changed. Replacing 9718
slots for the same 329 exported data symbols, including C++ class
addresses, reproduced all changed clients byte for byte. Do not mix
these clients with a previous desktop. The installed executable has
753 dynamic relocations touching the same number of pages as 452
(56 at 4 KiB and 32 at 8 KiB). All 3227 files and modes checked,
including 230 office images, 16 SDK dependencies, six simulated
launches, standalone diagnostics and failure propagation. Manifest
SHA256 c80163554ce4c61eb8117b18bf71e50412196ce3a449067af0845d1d76e40eaa.
No new guest measurements or physical SPARC results. Compare the next
integrated workload against the 452 run documented in 453.

### Share short script runs and simplify font eviction (455)

Use the profile and desktop objects from 454. Rebuild TextLayoutCache,
CommonSalLayout and fontcache with the gbuild commands from 367.
desktop-objects251.py calls script-runs251.py after unpacking the
overlay sources. It regenerates all three from the pinned upstream
sources, cache-budget.py and layout-storage251.py, and requires the
same LRU accounting header. The other desktop inputs and the portable
data and code orders stay unchanged.

The script cache holds only start, end and Unicode script. A nonempty
ASCII string of up to 64 code units has a single Common run if it
contains no letters, or a single Latin run otherwise. Paired ASCII
punctuation cannot introduce a second strong script. Key these by
length and script without retaining the string. All other inputs keep
the text and the bounded hash and full comparison. Charge both copies
of the larger key and retain the 24576 byte limit. The actual input
still goes through the original script analysis on misses. This key
must never be used to cache glyphs or shape results.

Use a local subrun for a single horizontal script or an existing
single Graphite range. Keep the vector path for vertical subdivision
and multiple scripts. Request the language on the first shaped range
and use the same HarfBuzz handle for later ranges in this layout.
Keep font features, both directions, clipping and remapping. Normal
font eviction now stops deleting when below the limit without throwing.
The LRU can still traverse the remaining entries. It does no further
bound removals and does not dereference those font instances.

From the build container, give the baseline and candidate folders
their three generated sources and matching include/o3tl/lru_map.hxx.
Use the staged share/registry directory for the command label corpus.

    python3 -IB "$media/script-runs251.py" "$src" "$candidate"
    python3 -IB "$media/check-script-runs251.py" native "$src" "$baseline" "$candidate" "$registry"

Repeat the 154 HarfBuzz comparison with candidate CommonSalLayout.cxx
in the working directory, 13 staged fonts under truetype and system
DejaVu Sans available.

    python3 -IB "$media/check-layout-storage251.py"

The native fixture uses the pinned ScriptRun implementation, cache
and LRU methods, run division, language selection and eviction blocks.
String views, font ownership, language conversion, vertical orientation
inputs and the backing allocator are test stand-ins. Compare each
cached result with freshly analyzed text, including all 16384 ASCII
pairs, lengths around 64, combining marks, mixed scripts, surrogates
and differing long suffixes. Separately compare emitted subruns, both
directions, vertical layout and 4352 eviction cases. The reference
assumes the same set of pinned instances and checks bound cleanup.

| Native fixture | Previous | New |
| --- | ---: | ---: |
| Script analyses for 17250 texts with immediate repeats | 17234 | 594 |
| Divisions using vector storage out of 137888 | 137888 | 34478 |
| Language resolutions for empty, single and repeated ranges | 216 | 24 |
| Analyses for two passes of 4096 five-digit values | 8192 | 1 |
| Analyses for 2809 installed command labels and tips | 2651 | 79 |
| Command corpus entries retained | 212 | 79 |
| Command corpus charged bytes | 24504 | 9712 |

All reference decisions matched. The separate HarfBuzz comparison
matched glyphs, positions, remaps and draw decisions in 13580 cases
covering 96717 glyphs. It exercises the mapper and clipping algorithms.
The command corpus includes optional commands offline. These counts
are neither live application call frequencies nor measurements of
SPARC memory, CPU time or throughput.

All three unchanged objects reproduced the 454 inputs byte for byte.
Run both independent desktop links as in 454 with the three candidate
objects, refresh the plain lookup stage and then use the scripts
transition for the first name order only. Use refresh for later
builds retaining that contract. The ss2 preset includes --script-runs.
Omit it when reproducing 454 using individual options.

    python3 -IB "$media/check-script-runs251.py" raw "$old" "$new"
    python3 -IB "$media/desktop-names251.py" scripts "$old/newplain/tree/libreoffice/program" "$old/inputs/desktop/names.order" "$new/newplain/tree/libreoffice/program" "$out"
    cp "$out" "$new/inputs/desktop/names.order"
    python3 -IB "$media/stage-integrated251.py" ss2 "$new/inputs" "$new/install" "${sdk[@]}"
    python3 -IB "$media/check-launch251.py" "$new/install/tree"
    python3 -IB "$media/check-script-runs251.py" packages "$old" "$new"

The strict comparison detected two removals. Require exactly the weak
list clearing method for the old private OUString cache type and the
strong undefined std::exception::what import from limit_exception.
Check both raw links and both staged pairs. No client referenced or
defined the retired helper in either set of 228 libraries. Missing
and substituted transitions were rejected. Raw control records went
from 17837 to 17835 and trial records from 17846 to 17844. Trial
.text fell 292 bytes and .rodata fell 120. Installed soffice.bin
fell 48 bytes after alignment. Non-PLT relocations fell from 753 to
752, still on 56 pages at 4 KiB. The six host launch cases, diagnostics,
error propagation, 230 office images, 16 SDK dependencies and 3227
file hashes and modes passed. Manifest SHA256
b9d816d51a095e03f932eb7bf35fe3eacaa552dd08f979bd1734cdda3a27d7dc.

Check rendered output, paging and CPU in the next integrated 16 MiB
workload. No new guest or physical SPARC results.

### Inline configuration directories and optional set lists (456)

Start from the 452 config-names source tree and the 455 package.
The config-slots recipe replaces the pointer vector in the generated
MemberDirectory251 with two inline pointers or a heap array and its
capacity. Both forms occupy three words including the count. A third
sibling promotes the array, with a length hint when cloning a directory.
Removing the third returns the array. Only pointers move. Keep the
separate stable entry pool, iterator repair and lazy write barrier.
The default set template stays in the node. Allocate the additional
template list when the parser or another caller requests the list.
Lookup without a list needs no allocation. Copy the list on clone.

Run from the cross-build container with absolute paths. Use one
registry directory for both test-discovery processes. As in 452 the
native fixture includes paths, so compare within the same run.

    bash "$media/config-node-build251.sh" "$prior/lists" "$work/lists" config-slots
    bash "$media/member-directory-size251.sh" "$prior/lists" "$work/lists"
    mkdir "$work/native"
    bash "$media/check-filter-discovery251.sh" "$work/lists" "$work/native" "$registry" fields
    for tree in "$prior" "$work"; do
        python3 -IB "$media/check-member-directory251.py" "$tree/lists/configmgr/source"
    done
    python3 -IB "$media/bench-filter-fields251.py" --groups "$prior/native/test-discovery" "$work/native/test-discovery" "$registry"

Ten alternating Linux sanitizer observations per build gave identical
counts within each build. Live byte totals include the fixture.

| Native observation | 452 | 456 |
| --- | ---: | ---: |
| Initial allocation requests | 7399 | 7262 |
| Initial live bytes | 485756 | 476824 |
| Discovery requests | 3787 | 3787 |
| Discovery and repeat live bytes | 629620 | 620688 |
| Expanded live bytes | 883117 | 870129 |

Both populations held 903 properties at discovery and 3455 after
expansion. Median discovery CPU times were 5.94 and 6.03 ms with
overlapping ranges. The directory test checks 50000 randomized
operations, surviving references and cursors, clone failure, lazy
lookup retry and transfer. The inline fixture forces allocation failure
on promotion and both subsequent growths, exchanges both representations
and releases the index on shrink and destruction.

Repeat the 452 schema, access and names tests with both providers for
the access comparison. The extra set tests exercise empty and populated
clones, independent edits and short and fully qualified template names.
All 1724 access records agreed. Both 261-path passes, listener checks,
overrides, deferred filters, missing providers, repeat errors, 981
literal keys and 971 equal-hash substitutions passed.

Rebuild all 31 SPARC objects. SetNode fell from 60 to 52 bytes.
NodeMap remained 20 bytes, GroupNode 44, PropertyNode 28 and cursor
12. Repeat the 452 paired document links at the same destination,
saving the first directory before the second invocation. Compare all
four configuration controls with 452, all other document libraries
between runs, and verify the interfaces before updating the shared
and ordered pair digest. The ordered provider's text, data and BSS
reported by size fell by 1207, 8 and 16 bytes respectively. The
stripped ordered file fell by only 8 bytes after alignment. The
ordered training model still used 53 pages, with summed phase counts
789 and 790 across the same 910 selected functions.

Use the 455 ss2 stage, launcher and source checks. Compare the
complete manifests, file modes and dynamic interfaces. Only
libreoffice/program/libconfigmgrlo.so changed among the 3227 files.
Manifest SHA256
c7072d850d0b5cfda7eb15d24a76c4ad8b1318aadac8bb455d799fcbab16a7e0.

Keep 452 as the 16 MiB QEMU reference. Measure the combined changes
at the next guest run. No SPARC RAM, paging or CPU saving is inferred
from native allocation counts or linker estimates.

### Maintain UNO service order during registration (457)

Use the 440 service and helper inputs with service-chains251.inc
beside service-bank251.py. Keep the same spelling bank and parser.
The catalog now links each bucket in XML order, with its newest slot
pointing to the oldest. A lookup starts at the oldest and stops after
visiting the newest. Registration still checks for a duplicate live
implementation and can share a spelling with a previous entry.
The catalog no longer reverses all live chains at the first lookup
or when a late registration follows a lookup.

Keep full-width constructor keys and active instance indexes. Store
the first slot directly below 65535. At or above this sentinel find
the first slot by binary search in the append-only slot array. Its
owners are nondecreasing, including retired records. Check the original
link order, retirement, replacement and enumeration around this boundary.
The 32-bit SPARC build requires a 12-byte Row. The unchanged 896-row
reserve now requests 10752 bytes instead of 14336. The slot, name
and constructor reservations are unchanged.

Repeat the 440 registry-unwind251.sh build with the same compiler
commands and XML. All 26 originals reproduced. Only servicemanager.o
changed among the trial objects. Repeat the helper literal check
for 337 types and 592 direct members and run the following. Use the
440 service-bank251.py and its companion files for the timing control.

    export CPLUS_INCLUDE_PATH=/tmp/check/workdir_for_build/UnpackedTarball/boost
    python3 -IB "$media/check-service-catalog251.py" "$program" --bench "$oldMedia/service-bank251.py"
    unset CPLUS_INCLUDE_PATH
    bash "$media/check-service-xml251.sh" "$helper" "$program" "$previous/servicemanager.cxx" "$work/servicemanager.cxx" "$out"

The forced collision test passed, including slots starting exactly
at 65535 and 90 further registrations with varying child counts.
On the actual XML, both native builds produced identical 1363722-byte
dumps, including constructor symbols and provider order. All 1963
slots and 871 implementations were present with zero opened by
registration and 29 opened for singletons. The indexed and mutable
cases agreed across overrides, duplicates, invalid and missing files.

| Native median | 440 | 457 |
| --- | ---: | ---: |
| XML allocation requests | 430 | 430 |
| XML cumulative requested bytes | 167869 | 160693 |
| XML additional live bytes | 134610 | 127434 |
| XML registration CPU microseconds | 2323.5 | 2367 |
| Decoded registration CPU microseconds | 270 | 253 |
| Singleton access | 40 | 40 |
| First probe pass | 77 | 77 |
| Ten repeat passes | 125 | 126 |
| 1000 missing probes | 73 | 64 |

The XML observations use the native 64-bit sanitizer build with
20 observations after warmup. Decoded timings are microseconds from
ten alternating batches of 100 iterations on host stand-ins. Each
opened 114 implementations including singleton owners. Treat the CPU
results as mixed. Both comparisons ran alongside other host work.

Check the four helper links against 440. The original matched, while
the shared helper grew 436 bytes. The exported contracts, dependencies
and strong and weak imports agreed for each corresponding pair. Reject
damage to each individual link and substitution of the old shared
helper. Update only the helper digest in shared-unwind251.py.

Use check-usage-reports251.py and replay the archived 452 startup check
with --check-deferred --check-launch-context. The output reproduced
exactly. For the new helper the storage trace requires the ordered
marker and the revised row reservation at both initialization and
disposal. Incorrect counts and mismatched versions were rejected.

Repeat the 456 ss2 package, launch, source and manifest checks.
Only libreoffice/program/libuno_cppuhelpergcc3.so.3 changed.
Manifest SHA256
ce45ef68ee94dee10823e9cfa6e95d85dc2b3bbdb23b8bf6395ea1e0ebfd3cd7.

Verify the new trace, first use, repeat use, CPU and paging with the
next combined guest workload. No new guest or hardware measurements.
