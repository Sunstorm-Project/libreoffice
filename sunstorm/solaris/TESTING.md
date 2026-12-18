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
