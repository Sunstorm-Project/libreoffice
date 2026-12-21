/* SPDX-License-Identifier: MPL-2.0 */
#include <stdlib.h>
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
static int reject;
static void *checked_alloc (size_t n)
{
    if (reject) {
        reject = 0;
        return NULL;
    }
    return malloc (n);
}
#define malloc checked_alloc
#include "pixman-glyph.c"
#undef malloc
#ifdef NDEBUG
#error Tests require assertions
#endif

static const void *saved[HASH_SIZE];
static void *key (unsigned i) { return (void *)(uintptr_t)(i + 1); }

int main (void)
{
    pixman_glyph_cache_t *cache = pixman_glyph_cache_create ();
    pixman_image_t *image = pixman_image_create_bits (PIXMAN_a8, 1, 1, NULL, -1);
    unsigned i, events = 0;
    assert (cache && image && cache->glyphs == cache->initial && cache->capacity == 256);
    pixman_glyph_cache_freeze (cache);
    pixman_glyph_cache_freeze (cache);
    for (i = 0; i < HASH_SIZE; ++i) {
        unsigned before = cache->capacity;
        if (i == before / 2 && before < HASH_SIZE) {
            reject = 1;
            assert (!pixman_glyph_cache_insert (cache, cache, key (i), 0, 0, image));
            assert (!reject && cache->capacity == before && cache->n_glyphs == (int)i);
            assert (pixman_glyph_cache_lookup (cache, cache, key (i - 1)) == saved[i - 1]);
            assert (!pixman_glyph_cache_lookup (cache, cache, key (i)));
            ++events;
        }
        saved[i] = pixman_glyph_cache_insert (cache, cache, key (i), 0, 0, image);
        assert (saved[i]);
    }
    assert (events == 7 && cache->capacity == HASH_SIZE);
    assert (!pixman_glyph_cache_insert (cache, cache, key (HASH_SIZE), 0, 0, image));
    assert (!pixman_glyph_cache_lookup (cache, cache, key (HASH_SIZE)));
    pixman_glyph_cache_thaw (cache);
    for (i = 0; i < HASH_SIZE; ++i)
        assert (pixman_glyph_cache_lookup (cache, cache, key (i)) == saved[i]);
    pixman_glyph_cache_thaw (cache);
    assert (cache->n_glyphs == N_GLYPHS_LOW_WATER);
    for (i = 0; i < HASH_SIZE; ++i) {
        const void *g = pixman_glyph_cache_lookup (cache, cache, key (i));
        if (i < HASH_SIZE - N_GLYPHS_LOW_WATER)
            assert (!g);
        else
            assert (g == saved[i]);
    }
    pixman_glyph_cache_freeze (cache);
    for (i = HASH_SIZE - N_GLYPHS_LOW_WATER; i < HASH_SIZE - 64; ++i)
        pixman_glyph_cache_remove (cache, cache, key (i));
    pixman_glyph_cache_thaw (cache);
    assert (cache->n_glyphs == 64 && cache->capacity == 256 && cache->glyphs == cache->initial);
    for (i = HASH_SIZE - 64; i < HASH_SIZE; ++i)
        assert (pixman_glyph_cache_lookup (cache, cache, key (i)) == saved[i]);
    pixman_glyph_cache_destroy (cache);

    /* Deliberately collide 128 distinct pairs. Removing the first 80
       leaves interior holes. The outer thaw must compact in place. */
    cache = pixman_glyph_cache_create ();
    assert (cache);
    pixman_glyph_cache_freeze (cache);
    for (i = 0; i < 128; ++i) {
        saved[i] = pixman_glyph_cache_insert (cache, key (i), key (128 - i), 0, 0, image);
        assert (saved[i]);
    }
    for (i = 0; i < 80; ++i)
        pixman_glyph_cache_remove (cache, key (i), key (128 - i));
    assert (cache->n_tombstones == 80);
    pixman_glyph_cache_thaw (cache);
    assert (!cache->n_tombstones && cache->n_glyphs == 48);
    for (i = 80; i < 128; ++i)
        assert (pixman_glyph_cache_lookup (cache, key (i), key (128 - i)) == saved[i]);
    pixman_glyph_cache_destroy (cache);
    pixman_image_unref (image);
    puts ("32768 handles, 7 allocation failures and retries, nested thaw, MRU, shrink and collisions passed");
    return 0;
}
