// Scratch storage belongs to one Cairo draw, including nested draws.
// The layout may describe a much larger string than the selected range.
#pragma once
#include <algorithm>
#include <cstddef>
#include <memory>

namespace {
class GlyphRun251 final
{
    static constexpr std::size_t Inline = 16;
    cairo_glyph_t local_[Inline];
    std::unique_ptr<cairo_glyph_t[]> allocated_;
    std::unique_ptr<unsigned char[]> rotation_;
    unsigned char localRotation_[Inline];
    std::size_t capacity_ = Inline;
    std::size_t count_ = 0;
    bool rotated_ = false;

    void grow(std::size_t total)
    {
        // One allocation for ordinary lines. Bound speculative capacity
        // for a small selection drawn from a long paragraph.
        const auto next = std::clamp(total, capacity_ + 1, capacity_ == Inline ? 64 : capacity_ * 2);
        auto glyphs = std::unique_ptr<cairo_glyph_t[]>(new cairo_glyph_t[next]);
        std::copy_n(data(), count_, glyphs.get());
        if (rotated_)
        {
            auto flags = std::unique_ptr<unsigned char[]>(new unsigned char[next]);
            std::copy_n(flags251(), count_, flags.get());
            rotation_ = std::move(flags);
        }
        allocated_ = std::move(glyphs);
        capacity_ = next;
    }

    unsigned char* flags251() { return rotation_ ? rotation_.get() : localRotation_; }

public:
    GlyphRun251() = default;
    GlyphRun251(const GlyphRun251&) = delete;
    GlyphRun251& operator=(const GlyphRun251&) = delete;
    cairo_glyph_t* data() { return allocated_ ? allocated_.get() : local_; }
    cairo_glyph_t& operator[](std::size_t i) { return data()[i]; }
    std::size_t size() const { return count_; }

    void append(const cairo_glyph_t& glyph, bool vertical, std::size_t total)
    {
        if (count_ == capacity_)
            grow(total);
        if (vertical && !rotated_)
        {
            if (capacity_ > Inline)
                rotation_.reset(new unsigned char[capacity_]);
            std::fill_n(flags251(), count_, 0);
            rotated_ = true;
        }
        if (rotated_)
            flags251()[count_] = vertical;
        data()[count_++] = glyph;
    }

    bool vertical(std::size_t i) { return rotated_ && flags251()[i]; }
    std::size_t endOfRun(std::size_t first)
    {
        if (!rotated_)
            return count_;
        auto* flags = flags251();
        if (flags[first])
            return first + 1;
        return std::find(flags + first + 1, flags + count_, 1) - flags;
    }
};
}
