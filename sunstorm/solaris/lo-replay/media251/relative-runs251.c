/* SPARC V7, linked between crti and crtbeginS. Only local .data.rel.ro
 * words participate. GOT, constructors and exported objects stay with ld.so.
 * The zero-count link is the uncompressed control. */
typedef unsigned int word;
_Static_assert(sizeof(word) == 4, "ELF32 words");

#ifdef SST_HOST_TEST
void
#else
static inline void
#endif
apply_runs251(unsigned char *image, word bias, const word *runs, word count, word offset)
{
    word *cursor = (word *)(image + offset);
    while (count--) {
        word run = *runs++;
        word length = run & 65535u;
        cursor += run >> 16;
        while (length--) {
#ifdef SST251_REPEAT_WORDS
            // The high bit marks a backward byte distance to a private
            // word already resolved by ld.so in this same section.
            word value = *cursor;
            if (value & 0x80000000u)
                *cursor = *(cursor - ((value & 0x7fffffffu) >> 2));
            else
#endif
                *cursor += bias;
            ++cursor;
        }
    }
}

#ifndef SST_HOST_TEST
_Static_assert(sizeof(void *) == 4, "SPARC 32-bit address space");
static const volatile word descriptor[5] __attribute__((section(".sstrel"), aligned(4))) =
#ifdef SST251_REPEAT_WORDS
    {0x53535432u, 0, 0, 0, 0};
#else
    {0x53535431u, 0, 0, 0, 0};
#endif

__attribute__((visibility("hidden"))) void sst_relative_init251(void)
{
    word count = descriptor[3];
    if (count) {
        word base = (word)descriptor - descriptor[1];
        apply_runs251((unsigned char *)base, base, (const word *)(base + descriptor[2]),
                      count, descriptor[4]);
    }
}

/* The Solaris CRT's guarded _init calls __sst_init_body once. crti
 * opens its register window. Return to the ordinary compiler init sequence. */
__asm__(".section \".init\",#alloc,#execinstr\n"
        "call sst_relative_init251\n"
        " nop\n"
        ".previous\n");
#endif
