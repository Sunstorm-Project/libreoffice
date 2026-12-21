/* Private 2.5.1 SPARC consumer. Run against both SAL stages. */
#include <sal/main.h>
#include <rtl/bootstrap.h>
#include <rtl/uri.h>
#include <rtl/ustring.h>
#include <stdio.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "capacity251 failure %d\n", __LINE__); return 1; } } while (0)

static rtl_uString *ascii(const char *s)
{
    rtl_uString *value = NULL;
    rtl_uString_newFromAscii(&value, s);
    return value;
}

static int equal(const rtl_uString *s, const char *text)
{
    if (!s || s->length != (sal_Int32)strlen(text) || s->buffer[s->length]) return 0;
    for (sal_Int32 i = 0; i < s->length; ++i)
        if (s->buffer[i] != (unsigned char)text[i]) return 0;
    return 1;
}

static int resolve(const char *base, const char *ref, const char *expected)
{
    rtl_uString *b = ascii(base), *r = ascii(ref), *out = ascii("unchanged"), *err = NULL;
    sal_Bool ok = rtl_uriConvertRelToAbs(b, r, &out, &err);
    if (expected) CHECK(ok && !err && equal(out, expected));
    else CHECK(!ok && err && err->length && equal(out, "unchanged"));
    rtl_uString_release(b);
    rtl_uString_release(r);
    rtl_uString_release(out);
    if (err) rtl_uString_release(err);
    return 0;
}

int main(int argc, char **argv)
{
    sal_detail_initialize(argc, argv);
    static const int lengths[] = {0,1,15,16,17,47,48,49,59,60,127,128,255,256,257,2047,2048,2049,4097};
    char data[4100];
    for (unsigned k = 0; k < sizeof lengths/sizeof lengths[0]; ++k) {
        int n = lengths[k];
        memset(data, ' ', n);
        data[n] = 0;
        rtl_uString *s = ascii(data), *u = NULL, *v = NULL;
        rtl_uriEncode(s, rtl_getUriCharClass(rtl_UriCharClassPchar),
                      rtl_UriEncodeIgnoreEscapes, RTL_TEXTENCODING_UTF8, &u);
        CHECK(u->length == 3*n && !u->buffer[3*n]);
        for (int i = 0; i < n; ++i)
            CHECK(u->buffer[3*i] == '%' && u->buffer[3*i+1] == '2' && u->buffer[3*i+2] == '0');
        rtl_uriDecode(u, rtl_UriDecodeStrict, RTL_TEXTENCODING_UTF8, &v);
        CHECK(equal(v, data));
        rtl_bootstrap_expandMacros(&s);
        CHECK(equal(s, data));
        rtl_uString_release(s);
        rtl_uString_release(u);
        rtl_uString_release(v);
    }
    CHECK(!resolve("file:///opt/lo/a.rdb", "../lib/foo.so", "file:///opt/lib/foo.so"));
    CHECK(!resolve("file:///opt/lo/a.rdb", "#xx", "file:///opt/lo/a.rdb#xx"));
    CHECK(!resolve("invalid", "file:///a/../b", "file:///b"));
    CHECK(!resolve("invalid", "foo", NULL));
    CHECK(!resolve("", "", NULL));
    memset(data, 'x', sizeof data-1);
    data[sizeof data-1] = 0;
    rtl_uString *key = ascii("SST251_LONG_TEST"), *value = ascii(data);
    rtl_bootstrap_set(key, value);
    rtl_uString *expr = ascii("$" "{SST251_LONG_TEST}");
    rtl_bootstrap_expandMacros(&expr);
    CHECK(equal(expr, data));
    rtl_uString_release(expr);
    rtl_uString_release(key);
    rtl_uString_release(value);
    sal_detail_deinitialize();
    puts("capacity251 19 lengths, 5 references and long expansion passed");
    return 0;
}
