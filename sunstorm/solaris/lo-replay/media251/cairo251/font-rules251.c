/* SPDX-License-Identifier: MPL-2.0 */
#include "font-rules251.h"

const SstFontRules251 *sst_font_rules_v1(void)
{
#define SST_ADDRESS251(name) &XML_##name,
    static const SstFontRules251 api = { SST_RULES251(SST_ADDRESS251) };
#undef SST_ADDRESS251
    return &api;
}
