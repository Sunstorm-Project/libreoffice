/* The sole Xlib visual allocator zeroes this extension. The embedded
   visual remains first so Cairo can free it and use its existing list. */
typedef struct {
    cairo_xlib_visual_info_t base;
    uint16_t head[128]; /* one-based, including palette index 255 */
    uint8_t next[256];  /* end of chain points at itself */
} flat_visual251;

static inline unsigned
flat_bucket251 (unsigned r, unsigned g, unsigned b)
{
    return ((r * 5u) ^ (g * 3u) ^ b ^ (r >> 5) ^ (g >> 3) ^ (b >> 1)) & 127;
}

static inline void
flat_build251 (cairo_xlib_visual_info_t *info)
{
    flat_visual251 *v = (flat_visual251 *) info;
    int i;
    for (i = 255; i >= 0; --i) {
        unsigned k = flat_bucket251 (info->colors[i].r, info->colors[i].g, info->colors[i].b);
        v->next[i] = v->head[k] ? v->head[k] - 1 : i;
        v->head[k] = i + 1;
    }
}

static inline int
flat_exact251 (const cairo_xlib_visual_info_t *info, unsigned r, unsigned g, unsigned b)
{
    const flat_visual251 *v = (const flat_visual251 *) info;
    unsigned token = v->head[flat_bucket251 (r, g, b)];
    unsigned i;
    if (!token)
        return -1;
    i = token - 1;
    for (;;) {
        if (info->colors[i].r == r && info->colors[i].g == g && info->colors[i].b == b)
            return i;
        if (v->next[i] == i)
            return -1;
        i = v->next[i];
    }
}
