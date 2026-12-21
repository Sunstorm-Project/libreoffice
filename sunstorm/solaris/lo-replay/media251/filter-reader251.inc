    // Borrow a verified node from a still-mapped registry file. The normal
    // destructor leaves borrowed storage alone when fileHandle_ is null.
    SAL_DLLPRIVATE XmlReader(XmlReader const& source, Span record)
        : fileUrl_(source.fileUrl_), fileHandle_(nullptr), fileSize_(0),
          fileAddress_(nullptr), pos_(record.begin), end_(pos_ + record.length),
          state_(State::Content), firstAttribute_(true)
    {
        namespaceIris_.emplace_back("http://www.w3.org/XML/1998/namespace");
        namespaces_.emplace_back(Span("xml"), NAMESPACE_XML);
        namespaces_.emplace_back(Span("oor"), 1);
    }

    SAL_DLLPRIVATE Span record251(sal_Int32 size)
    {
        if (size <= 0 || size > 65535 || !fileHandle_ || elements_.empty()
            || state_ != State::Content || end_ - pos_ < size + 7)
            return {};
        std::string_view body(pos_, size);
        if (std::string_view(pos_ + size, 7) != "</node>")
            return {};
        for (size_t i = 0; i < body.size(); ++i) {
            if (body[i] != '<') continue;
            auto tag = body.substr(i);
            if (tag.starts_with("<node") || tag.starts_with("</node")
                || tag.starts_with("<!") || tag.starts_with("<?"))
                return {};
        }
        auto start = elements_.top().name.begin - 1;
        if (pos_ - start > 65535 || std::string_view(start, 6) != "<node ")
            return {};
        pos_ += size; // Let the normal parser process the closing tag.
        return Span(start, static_cast<sal_Int32>(pos_ + 7 - start));
    }
