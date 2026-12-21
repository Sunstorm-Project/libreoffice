/* An 8-bit ZPixmap has one palette index per byte. Use the same
 * visual snapshot as _pseudocolor_to_rgb888, without an XGetPixel
 * function pointer call or any additional lookup table. */
static int
flat_read251 (const XImage *image, const cairo_xlib_visual_info_t *info,
              uint32_t *dst, unsigned int dst_stride)
{
    if (!info || image->format != ZPixmap || image->depth != 8 ||
        image->bits_per_pixel != 8 || image->xoffset != 0 ||
        image->width <= 0 || image->height <= 0 ||
        image->bytes_per_line < image->width ||
        dst_stride < (unsigned int) image->width)
        return 0;
    for (int y = 0; y < image->height; ++y) {
        const unsigned char *row = (const unsigned char *) image->data +
            (ptrdiff_t) y * image->bytes_per_line;
        uint32_t *out = dst + (ptrdiff_t) y * dst_stride;
        for (int x = 0; x < image->width; ++x) {
            unsigned int i = row[x];
            out[x] = (info->colors[i].r << 16) |
                     (info->colors[i].g << 8) | info->colors[i].b;
        }
    }
    return 1;
}
