/* Native Cairo RGB24 and ARGB32 use one native-endian word per pixel.
 * The 8-bit ZPixmap has one byte per palette index, independent of
 * server byte order. Preserve the existing premultiplied RGB lookup. */
static void
flat_rect251 (cairo_xlib_visual_info_t *info, const unsigned char *src,
              int stride, int sx, int sy, int width, int height,
              unsigned char *dst, unsigned int pitch)
{
    uint32_t last = 0xffffffffu;
    unsigned char pixel = 0;
    int y, x;
    for (y = 0; y < height; ++y) {
        const unsigned char *row = src + (ptrdiff_t) (sy + y) * stride + 4 * sx;
        for (x = 0; x < width; ++x) {
            const unsigned char *p = row + 4 * x;
#ifdef WORDS_BIGENDIAN
            uint32_t rgb = (p[1] << 16) | (p[2] << 8) | p[3];
#else
            uint32_t rgb = (p[2] << 16) | (p[1] << 8) | p[0];
#endif
            if (rgb != last) {
                int r = rgb >> 16, g = (rgb >> 8) & 255, b = rgb & 255;
                int exact = flat_exact251 (info, r, g, b);
                pixel = exact >= 0 ? exact :
                    _pseudocolor_from_rgb888_dither (info, r, g, b, 0);
                last = rgb;
            }
            dst[x] = pixel;
        }
        memset (dst + width, 0, pitch - width);
        dst += pitch;
    }
}
