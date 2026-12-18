#include <stddef.h>
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#define OFFSET(member,offset) _Static_assert(offsetof(XImage,member)==offset,#member)
_Static_assert(sizeof(XImage)==88,"ILP32 XImage");
OFFSET(width,0);OFFSET(height,4);OFFSET(xoffset,8);OFFSET(format,12);
OFFSET(data,16);OFFSET(byte_order,20);OFFSET(bitmap_unit,24);OFFSET(bitmap_bit_order,28);
OFFSET(bitmap_pad,32);OFFSET(depth,36);OFFSET(bytes_per_line,40);OFFSET(bits_per_pixel,44);
OFFSET(red_mask,48);OFFSET(green_mask,52);OFFSET(blue_mask,56);OFFSET(obdata,60);
OFFSET(f.create_image,64);OFFSET(f.destroy_image,68);OFFSET(f.get_pixel,72);
OFFSET(f.put_pixel,76);OFFSET(f.sub_image,80);OFFSET(f.add_pixel,84);
extern Status XInitImage(XImage *);
extern char *_XAllocTemp(Display *,unsigned long);
extern void _XFreeTemp(Display *,char *,unsigned long);
