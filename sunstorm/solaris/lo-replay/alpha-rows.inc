// SPDX-License-Identifier: MPL-2.0
// Split the input channel into two four-bit digits. Each alpha row fits
// in 96 bytes. All multiplication and division in the tables is constant.
namespace {
struct AlphaRows251 {
    struct Row { sal_uInt16 product[16], high[16], low[16]; };
    Row rows[256]{};

    static constexpr sal_uInt16 part(unsigned n, unsigned a, unsigned bias)
    {
        return static_cast<sal_uInt16>(((n / a) << 8) + n % a + bias);
    }

    constexpr AlphaRows251()
    {
        for (unsigned a = 1; a < 256; ++a)
            for (unsigned i = 0; i < 16; ++i)
            {
                rows[a].product[i] = static_cast<sal_uInt16>(i * a);
                // The low bytes carry into the quotient precisely when
                // the two remainders sum to at least a. Round only once.
                rows[a].high[i] = part(i * 16 * 255 + a / 2, a, 256 - a);
                rows[a].low[i] = part(i * 255, a, 0);
            }
    }
};
constexpr AlphaRows251 alphaRows251;
static_assert(sizeof(alphaRows251) == 24576);
}

sal_uInt8 unpremultiply(sal_uInt8 c, sal_uInt8 a)
{
    if (a == 255) return c;
    auto const& row = alphaRows251.rows[a];
    // Row zero is empty. Retain the byte conversion even for c > a.
    return static_cast<sal_uInt8>((row.high[c >> 4] + row.low[c & 15]) >> 8);
}

sal_uInt8 premultiply(sal_uInt8 c, sal_uInt8 a)
{
    if (a == 255) return c;
    auto const& row = alphaRows251.rows[a];
    unsigned value = (row.product[c >> 4] << 4) + row.product[c & 15] + 128;
    return static_cast<sal_uInt8>((value + (value >> 8)) >> 8);
}
