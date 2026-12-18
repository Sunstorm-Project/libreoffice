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
