#include "cairo-xlib-private.h"
#include "cairo-clip-private.h"
#include <stdlib.h>

/* Converted X images use four bytes per pixel. Aim for 96 KiB per
 * mapped surface while keeping full strips on eight-row boundaries.
 * An unusually wide drawable must still make forward progress. */
static int
band_rows251 (int width)
{
    int rows;
    if (width <= 384)
        return 64;
    rows = (96 * 1024 / 4 / width) & ~7;
    return rows < 8 ? 8 : rows;
}

/* A drawable used as a source normally maps in full, even for a small
 * damage rectangle. Restrict both sides of integer-aligned transfers.
 * Never split a self-copy or a filter that samples across strip edges. */
static cairo_bool_t
source_bands251 (cairo_composite_rectangles_t *extents,
                 cairo_rectangle_int_t area, cairo_surface_t **source)
{
    const cairo_pattern_t *p = &extents->source_pattern.base;
    const cairo_matrix_t *m = &p->matrix;
    cairo_surface_t *s;
    cairo_xlib_surface_t *x;
    if (p->type != CAIRO_PATTERN_TYPE_SURFACE ||
        cairo_xlib_surface_get_depth (extents->surface) != 8 ||
        m->xx != 1 || m->yy != 1 || m->xy != 0 || m->yx != 0 ||
        !(m->x0 >= -32768 && m->x0 <= 32767 &&
          m->y0 >= -32768 && m->y0 <= 32767) ||
        m->x0 != (int)m->x0 || m->y0 != (int)m->y0 ||
        p->filter == CAIRO_FILTER_BEST || p->filter == CAIRO_FILTER_GAUSSIAN)
        return FALSE;
    s = ((const cairo_surface_pattern_t *)p)->surface;
    if (s->backend != extents->surface->backend || s->status)
        return FALSE;
    x = (cairo_xlib_surface_t *)s;
    if (x->depth != 8 || x->shm || x->drawable == ((cairo_xlib_surface_t *)extents->surface)->drawable ||
        area.x + m->x0 < 0 || area.y + m->y0 < 0 ||
        area.x + m->x0 + area.width > x->width ||
        area.y + m->y0 + area.height > x->height ||
        x->width < 256 || x->height < 128)
        return FALSE;
    *source = s;
    return TRUE;
}

static cairo_int_status_t
paint_bands251 (cairo_composite_rectangles_t *extents,
                cairo_rectangle_int_t band, cairo_surface_t *source)
{
    const cairo_pattern_t *p = &extents->source_pattern.base;
    int bottom = band.y + band.height;
    const int rows = band_rows251 (band.width);
    while (band.y < bottom) {
        cairo_surface_pattern_t local;
        cairo_rectangle_int_t src;
        cairo_image_surface_t *input, *output;
        cairo_int_status_t status, released;
        band.height = MIN (rows, bottom - band.y);
        src = band;
        src.x += (int)p->matrix.x0;
        src.y += (int)p->matrix.y0;
        input = _cairo_surface_map_to_image (source, &src);
        if (input->base.status)
            return _cairo_surface_unmap_image (source, input);
        /* _get_image_surface marks the converted image dirty. It is a
         * private, read-only copy (SHM excluded above). A nonzero serial
         * tells _cairo_surface_unmap_image to upload it to the source,
         * causing extra X traffic and repeated palette quantization. */
        input->base.serial = 0;
        /* source_bands251 already proved an in-bounds integer translation
         * between distinct 8-bit drawables. For a full opaque replacement,
         * use the same palette conversion as Xlib unmap, without fetching
         * old destination pixels. SHM requires its own damage accounting. */
        cairo_xlib_surface_t *dst = (cairo_xlib_surface_t *)extents->surface;
        if (!dst->shm && dst->visual && dst->visual->class == PseudoColor &&
            input->format == CAIRO_FORMAT_RGB24 &&
            input->width == band.width && input->height == band.height &&
            (extents->op == CAIRO_OPERATOR_SOURCE || extents->op == CAIRO_OPERATOR_OVER) &&
            _cairo_clip_contains_rectangle (extents->clip, &band)) {
            status = _cairo_xlib_surface_draw_image (dst, input, 0, 0,
                                                      band.width, band.height,
                                                      band.x, band.y);
        } else {
            local = *(const cairo_surface_pattern_t *)p;
            local.surface = &input->base;
            cairo_matrix_init_translate (&local.base.matrix, -band.x, -band.y);
            output = _cairo_surface_map_to_image (extents->surface, &band);
            status = _cairo_surface_offset_paint (&output->base, band.x, band.y,
                                                 extents->op, &local.base, extents->clip);
            released = _cairo_surface_unmap_image (extents->surface, output);
            if (!status) status = released;
        }
        released = _cairo_surface_unmap_image (source, input);
        if (!status) status = released;
        if (status) return status;
        band.y += band.height;
    }
    return CAIRO_INT_STATUS_SUCCESS;
}
