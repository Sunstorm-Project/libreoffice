/* SPDX-License-Identifier: MPL-2.0 */
#ifndef INCLUDED_SST_FONT_RULES251_H
#define INCLUDED_SST_FONT_RULES251_H
#include <expat.h>
#define SST_RULES251(X) \
    X(ParserCreate) X(SetUserData) X(SetDoctypeDeclHandler) X(SetElementHandler) \
    X(SetCharacterDataHandler) X(GetBuffer) X(ParseBuffer) X(ErrorString) \
    X(GetErrorCode) X(GetCurrentLineNumber64) X(ParserFree)
typedef struct {
#define SST_ENTRY251(name) __typeof__ (&XML_##name) name;
    SST_RULES251(SST_ENTRY251)
#undef SST_ENTRY251
} SstFontRules251;
typedef const SstFontRules251 *(*SstRulesEntry251)(void);
const SstFontRules251 *sst_font_rules_v1(void);
#endif
