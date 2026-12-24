// SPDX-License-Identifier: MPL-2.0
// XmlReader may invalidate an attribute on its next call. Keep short ASCII
// names in the current parser frame and delegate all UTF-8 validation and
// exceptional inputs to Span. No string view leaves registration.
struct RegistrationName251 {
    char16_t local[96];
    sal_Int32 length = 0;
    OUString owned;
    // Fuse the registry hash with the ASCII widening pass. Long names
    // and non-ASCII attributes use the decoded UTF-16 spelling.
    unsigned hash251 = 0;

    void read(xmlreader::Span const& bytes, bool indexed) {
        if (indexed && bytes.length > 0 && bytes.length <= 96) {
            unsigned h = static_cast<unsigned>(bytes.length);
            for (sal_Int32 i = 0; i < bytes.length; ++i) {
                auto c = static_cast<unsigned char>(bytes.begin[i]);
                if (c >= 128) {
                    owned = bytes.convertFromUtf8();
                    return;
                }
                local[i] = c;
                h = 31*h + c;
            }
            length = bytes.length;
            hash251 = h;
        } else {
            owned = bytes.convertFromUtf8();
        }
    }
    bool empty() const { return !length && owned.isEmpty(); }
    std::u16string_view view() const {
        if (length) return {local, static_cast<std::size_t>(length)};
        return owned;
    }
};
