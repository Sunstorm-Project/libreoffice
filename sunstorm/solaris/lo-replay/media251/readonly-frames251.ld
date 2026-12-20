/* These SPARC links use relative frame encodings. -z text must remain
   enabled so a new dynamic relocation into the table fails the link. */
SECTIONS {
  .eh_frame (READONLY) : { KEEP (*(.eh_frame)) *(.eh_frame.*) }
}
INSERT AFTER .eh_frame_hdr;
