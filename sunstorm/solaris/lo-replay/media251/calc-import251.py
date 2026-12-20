"""Defer Calc ODFF error lookup and avoid serializing replaced OpenCL defaults."""
from pathlib import Path
import re
import sys


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('unexpected Calc source: '+old[:60])
    return text.replace(old, new)


def generate(root, out):
    xml = root/'sc/source/filter/xml'
    header = (xml/'xmlimprt.hxx').read_text()
    source = (xml/'xmlimprt.cxx').read_text()
    options = (root/'sc/source/core/tool/formulaopt.cxx').read_text()
    if source.count('mpComp') != 3 or header.count('mpComp') != 1:
        raise ValueError('unexpected compiler ownership')
    # Every recognized ODFF error and the untranslated #ERRxxx! extension
    # must still start with a hash. Refuse a new error vocabulary.
    table = (root/'formula/inc/core_resource.hrc').read_text().split(
        'RID_STRLIST_FUNCTION_NAMES_ENGLISH_ODFF[] =', 1)[1].split('};', 1)[0]
    compiler = (root/'formula/source/core/api/FormulaCompiler.cxx').read_text()
    body = compiler.split('FormulaError FormulaCompiler::GetErrorConstant(', 1)[1].split('\n}', 1)[0]
    errors = set(re.findall(r'case (ocErr\w+):', body))
    names = re.findall(r'\{\s*"([^"]+)"\s*,\s*(ocErr\w+)\s*\}', table)
    if (len(errors) != 8 or not errors.issubset({key for _, key in names})
            or any(not name.startswith('#') for name, key in names if key in errors)
            or 'rName.startsWithIgnoreAsciiCase("#ERR")' not in body):
        raise ValueError('unexpected ODFF error vocabulary')
    init = 'mpComp.reset(new ScCompiler(*mpDoc, ScAddress(), formula::FormulaGrammar::GRAM_ODFF));'
    source = replace(source, '    '+init+'\n', '')
    source = replace(source, '    mpDoc = ScXMLConverter::GetScDocument( xModel );',
                     '    mpComp.reset();\n    mpDoc = ScXMLConverter::GetScDocument( xModel );')
    source = replace(source, '    mpDoc = nullptr;', '    mpComp.reset();\n    mpDoc = nullptr;')
    source = replace(source, '''    if (!mpComp)
        return FormulaError::NONE;

    return mpComp->GetErrorConstant(rStr);''', '''    if (!mpDoc || !rStr.startsWith("#"))
        return FormulaError::NONE;
    // A live target requires the non-const setTargetDocument call.
    // Cache only on that mutable importer, preserving the public const API.
    if (!mpComp)
        const_cast<ScXMLImport*>(this)->'''+init+'''
    return mpComp->GetErrorConstant(rStr);''')
    default = 'ScOpCodeSetToSymbolicString(GetCalcConfig().mpOpenCLSubsetOpCodes)'
    options = replace(options, '                OUString sVal = '+default+''';
                pValues[nProp] >>= sVal;''', '''                OUString sVal;
                if (!(pValues[nProp] >>= sVal))
                    sVal = '''+default+';')
    out.mkdir()
    for name, text in [('xmlimprt.cxx', source),
                       ('formulaopt.cxx', options)]:
        (out/name).write_text(text)


if __name__ == '__main__':
    generate(*map(Path, sys.argv[1:]))
