#ifndef MENU251_H
#define MENU251_H
#ifdef __cplusplus
extern "C" {
#endif
/* Fixed arrays, kept alive until the parent is destroyed. One attachment. */
struct Menu251Item {
    const char *label;
    unsigned short id;
    int enabled;
    void (*dispatch)(void *, unsigned short);
    void *owner, *widget;
};
struct Menu251Group {
    const char *label;
    struct Menu251Item *items;
    unsigned count;
    void (*refresh)(struct Menu251Group *);
};
void *menu251_attach(void *parent, struct Menu251Group *groups, unsigned count);
#ifdef __cplusplus
}
#endif
#endif
