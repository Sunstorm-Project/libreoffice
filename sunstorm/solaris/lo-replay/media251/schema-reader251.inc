    // Only skip a bounded, intact group in the original mapped XML file.
    // The outer close is still consumed by XmlReader and XcdParser.
    SAL_DLLPRIVATE Span schema251(sal_Int32 size)
    {
        if (size <= 0 || size > 65535 || !fileHandle_ || elements_.empty()
            || state_ != State::Content || end_ - pos_ < size + 8
            || std::string_view(pos_ + size, 8) != "</group>")
            return {};
        auto start = elements_.top().name.begin - 1;
        if (pos_ - start < 7 || pos_ - start > 65535 || std::string_view(start, 7) != "<group ")
            return {};
        std::string_view body(pos_, size);
        int depth = 0;
        for (size_t i = 0; i < body.size(); ++i) {
            if (body[i] != '<') continue;
            auto tag = body.substr(i);
            if (tag.starts_with("<group "))
                ++depth;
            else if (tag.starts_with("</group>")) {
                if (!depth) return {};
                --depth;
            } else if (!(tag.starts_with("<prop ") || tag.starts_with("</prop>")
                         || tag.starts_with("<value>") || tag.starts_with("<value/>")
                         || tag.starts_with("</value>") || tag.starts_with("<it>")
                         || tag.starts_with("<it/>") || tag.starts_with("</it>")))
                return {};
        }
        if (depth) return {};
        pos_ += size;
        return Span(start, static_cast<sal_Int32>(pos_ + 8 - start));
    }
