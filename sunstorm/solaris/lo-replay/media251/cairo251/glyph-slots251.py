# SPDX-License-Identifier: MPL-2.0
"""Scale the private Pixman slot vector without moving cached glyphs."""
from hashlib import sha256
from pathlib import Path
import sys


def adapt(source):
    if sha256(source).hexdigest() != '0652f94784fbafefe0269daca64ddcb09661a0908957429b2ddc5307d5c5bdc3':
        raise ValueError('review Pixman 0.46.4 glyph cache')
    text = source.decode()

    def change(old, new, count=1):
        nonlocal text
        if text.count(old) != count:
            raise ValueError(old)
        text = text.replace(old, new)

    change('#define HASH_MASK (HASH_SIZE - 1)', '#define INITIAL_SLOTS 256')
    change('glyph_t *\t\tglyphs[HASH_SIZE];', '''unsigned int        capacity;
    glyph_t **          glyphs;
    glyph_t *           initial[INITIAL_SLOTS];''')
    change('HASH_MASK', '(cache->capacity - 1)', 7)
    marker = 'static glyph_t *\nlookup_glyph'
    change(marker, '''/* Rehash only slot pointers. Both MRU links and handles held by a
 * frozen composite refer to the original glyph objects. */
static pixman_bool_t
resize_slots (pixman_glyph_cache_t *cache, unsigned int size)
{
    glyph_t **slots;
    pixman_link_t *link;

    if (size == cache->capacity)
        slots = cache->glyphs;
    else if (size == INITIAL_SLOTS)
        slots = cache->initial;
    else
    {
        slots = malloc (size * sizeof (*slots));
        if (!slots)
            return FALSE;
    }
    memset (slots, 0, size * sizeof (*slots));
    for (link = cache->mru.head; link != (pixman_link_t *)&cache->mru; link = link->next)
    {
        glyph_t *g = CONTAINER_OF (glyph_t, mru_link, link);
        unsigned int at = hash (g->font_key, g->glyph_key) & (size - 1);
        while (slots[at])
            at = (at + 1) & (size - 1);
        slots[at] = g;
    }
    if (cache->glyphs != slots && cache->glyphs != cache->initial)
        free (cache->glyphs);
    cache->capacity = size;
    cache->glyphs = slots;
    cache->n_tombstones = 0;
    return TRUE;
}

''' + marker)
    change('    idx = hash (font_key, glyph_key);\n    while ((g =',
           '''    unsigned int remaining = cache->capacity;

    idx = hash (font_key, glyph_key);
    while (remaining-- && (g =''')
    change('    int i;\n\n    for (i = 0; i < HASH_SIZE; ++i)', '''    unsigned int i;

    for (i = 0; i < cache->capacity; ++i)''')
    change('    memset (cache->glyphs, 0, sizeof (cache->glyphs));',
           '''    cache->capacity = INITIAL_SLOTS;
    cache->glyphs = cache->initial;
    memset (cache->initial, 0, sizeof (cache->initial));''')
    change('    clear_table (cache);\n\n    free (cache);', '''    clear_table (cache);
    if (cache->glyphs != cache->initial)
        free (cache->glyphs);
    free (cache);''')
    marker = '\n}\n\nPIXMAN_EXPORT const void *\npixman_glyph_cache_lookup'
    change(marker, '''
    /* Leave room for the next run and avoid allocating on thaw. */
    if (cache->freeze_count == 0 && cache->capacity > INITIAL_SLOTS &&
        cache->n_glyphs <= INITIAL_SLOTS / 4)
        resize_slots (cache, INITIAL_SLOTS);
    else if (cache->freeze_count == 0 &&
             (unsigned int)cache->n_tombstones > cache->capacity / 4)
        resize_slots (cache, cache->capacity);''' + marker)
    marker = '    if (!(glyph = malloc (sizeof *glyph)))'
    change(marker, '''    if (cache->capacity < HASH_SIZE &&
        (unsigned int)cache->n_glyphs >= cache->capacity / 2 &&
        !resize_slots (cache, cache->capacity * 2))
        return NULL;

''' + marker)
    return text


if __name__ == '__main__':
    Path(sys.argv[2]).write_text(adapt(Path(sys.argv[1]).read_bytes()))
