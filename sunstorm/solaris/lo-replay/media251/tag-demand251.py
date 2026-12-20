"""Resolve the bundled liblangtag API only on full parser use."""
from pathlib import Path

calls = """lt_db_finalize lt_db_initialize lt_db_set_datadir lt_error_unref
lt_lang_get_tag lt_list_next lt_list_value lt_region_get_tag lt_script_get_tag
lt_string_length lt_tag_canonicalize lt_tag_convert_to_locale lt_tag_copy
lt_tag_get_language lt_tag_get_privateuse lt_tag_get_region lt_tag_get_script
lt_tag_get_variants lt_tag_new lt_tag_parse lt_tag_unref lt_variant_get_tag""".split()


def transform(text):
    marker = '#include <liblangtag/langtag.h>'
    assignment = '    lt_tag_unref(oldTag);'
    setup = 'void LiblangtagDataRef::setup()\n{'
    for key in (marker,assignment,setup):
        if text.count(key)!=1:
            raise ValueError(key)
    # Complete symbol resolution before setupDataPath changes the cached path.
    text = text.replace(setup,setup+'\n    (void)tagApi251();')
    text = text.replace(assignment,'    if (oldTag) lt_tag_unref(oldTag);')
    code = '''
#include <osl/module.hxx>
#include <stdexcept>
namespace {
void tagAnchor251() {}
struct TagApi251 {
'''
    for name in calls:
        code += f'    decltype(&{name}) p_{name};\n'
    code += '''};
const TagApi251& tagApi251()
{
    static const TagApi251 table = [] {
        osl::Module module;
        if (!module.loadRelative(tagAnchor251, "liblangtag-lo.so.1", SAL_LOADMODULE_NOW))
            throw std::runtime_error("Cannot load liblangtag-lo.so.1");
        TagApi251 api;
'''
    for name in calls:
        code += f'''        api.p_{name} = reinterpret_cast<decltype(&{name})>(
            module.getFunctionSymbol("{name}"));
        if (!api.p_{name}) throw std::runtime_error("Missing {name}");
'''
    code += '''        module.release(); // Existing tags and database teardown retain this code.
        return api;
    }();
    return table;
}
}
'''
    for name in calls:
        code += f'#define {name} tagApi251().p_{name}\n'
    return text.replace(marker,marker+'\n'+code)


if __name__ == '__main__':
    path = Path('tag251.cxx')
    path.write_text(transform(path.read_text()))
