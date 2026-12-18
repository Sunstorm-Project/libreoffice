#pragma once
#include <hb.h>
#include <cstdlib>
#include <cstring>
#include <mutex>
#include <new>

// Private experiment. Only entire ASCII runs with default features enter here.
namespace short251 {
constexpr unsigned limit = 8;
struct Result {
    hb_glyph_info_t info[limit];
    hb_glyph_position_t positions[limit];
    unsigned count;
};
struct Entry {
    unsigned serial, parentSerial;
    hb_language_t language;
    hb_script_t script;
    hb_buffer_flags_t flags;
    unsigned length;
    char text[limit];
    Result shaped;
};
struct Bucket { Entry slots[4]; unsigned misses, bypass; };
static hb_user_data_key_t key;
static std::mutex guard;
static unsigned live;
static void release(void* ptr) {
    std::lock_guard lock(guard);
    delete static_cast<Bucket*>(ptr);
    --live;
}
static bool shape(hb_font_t* font, hb_buffer_t* buf, const char* const* shapers,
                  const uint16_t* text, unsigned n, Result& result) {
    if (!n || n > limit || hb_buffer_get_direction(buf)!=HB_DIRECTION_LTR ||
        hb_buffer_get_cluster_level(buf)!=HB_BUFFER_CLUSTER_LEVEL_MONOTONE_GRAPHEMES ||
        !hb_buffer_allocation_successful(buf))
        return false;
    // Stop populating the cache during a stream of changing cell labels.
    auto bucket=static_cast<Bucket*>(hb_font_get_user_data(font,&key));
    if (bucket) {
        std::lock_guard lock(guard);
        if (bucket->bypass) {
            --bucket->bypass;
            return false;
        }
    }
    unsigned hash=0;
    Entry lookup{};
    for (unsigned i=0;i<n;++i) {
        if (text[i]<32 || text[i]>126) return false;
        lookup.text[i]=static_cast<char>(text[i]);
        hash=hash*31+text[i];
    }
    lookup.length=n;
    lookup.serial=hb_font_get_serial(font);
    auto parent=hb_font_get_parent(font);
    lookup.parentSerial=parent ? hb_font_get_serial(parent) : 0;
    lookup.language=hb_buffer_get_language(buf);
    lookup.script=hb_buffer_get_script(buf);
    lookup.flags=hb_buffer_get_flags(buf);
    {
        std::lock_guard lock(guard);
        if (!bucket) {
            if (live>=8) return false;
            bucket=new(std::nothrow) Bucket{};
            if (!bucket) return false;
            if (!hb_font_set_user_data(font,&key,bucket,release,false)) {
                delete bucket;
                return false;
            }
            ++live;
        }
        auto& e=bucket->slots[hash%4];
        if (e.length==n && e.serial==lookup.serial && e.language==lookup.language &&
            e.parentSerial==lookup.parentSerial && e.flags==lookup.flags && e.script==lookup.script &&
            std::memcmp(e.text,lookup.text,n)==0) {
            bucket->misses=0;
            result=e.shaped;
            return true;
        }
    }
    hb_buffer_add_utf16(buf,text,n,0,n);
    if (!hb_shape_full(font,buf,nullptr,0,shapers)) {
        hb_buffer_set_length(buf,0);
        result.count=0;
        return true;
    }
    unsigned size=hb_buffer_get_length(buf);
    if (!size || size>limit || !hb_buffer_allocation_successful(buf)) {
        // Consume the already-shaped buffer, including expanding substitutions.
        result.count=0;
        return true;
    }
    auto& data=lookup.shaped;
    data.count=size;
    std::memcpy(data.info,hb_buffer_get_glyph_infos(buf,nullptr),size*sizeof(data.info[0]));
    std::memcpy(data.positions,hb_buffer_get_glyph_positions(buf,nullptr),size*sizeof(data.positions[0]));
    result=data;
    std::lock_guard lock(guard);
    bucket->slots[hash%4]=lookup;
    if (++bucket->misses>=16) {
        bucket->misses=0;
        bucket->bypass=128;
    }
    return true;
}
}
