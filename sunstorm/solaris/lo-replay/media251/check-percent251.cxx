// Compare the fast path with the build's own ICU and LO locale adjustments.
#include "percent251.hxx"
#include <unicode/numfmt.h>
#include <cassert>
#include <iostream>
#include <limits>
#include <memory>
#include <string>

int main() {
    int checked = 0;
    for (std::string tag : {"en-US","en-GB","en-CA","en-AU","it-IT","ja-JP",
                            "zh-CN","zh-TW","ko-KR","pt-BR","nl-NL","fr-FR",
                            "fr-CA","es-ES","sl-SI","sv-SE","fi-FI","de-DE","de-AT"}) {
        std::u16string key(tag.begin(), tag.end());
        auto locale = (tag=="es-ES" || tag=="sl-SI") ? "fr-FR" : tag;
        UErrorCode err = U_ZERO_ERROR;
        std::unique_ptr<icu::NumberFormat> fmt(icu::NumberFormat::createPercentInstance(
            icu::Locale(locale.substr(0,2).c_str(),locale.substr(3).c_str()), err));
        assert(U_SUCCESS(err) && fmt);
        for (int n=1; n<1000; ++n) {
            icu::UnicodeString expected;
            fmt->format(double(n)/100,expected);
            if (tag.substr(0,2)=="de")
                expected.findAndReplace(icu::UnicodeString(u"\u00a0"),icu::UnicodeString(u"\u202f"));
            int sep = sstlang251::percentSeparator(n,key);
            assert(sep>=0);
            auto text=icu::UnicodeString::fromUTF8(std::to_string(n));
            if (sep) text.append(UChar32(sep));
            text.append(u'%');
            if (text!=expected) {
                std::cerr << "Mismatch " << tag << " " << n << '\n';
                return 1;
            }
            ++checked;
        }
        for (double v : {-1.,-0.,0.,0.75,1.1,999.9,1000.,std::numeric_limits<double>::infinity(),
                         std::numeric_limits<double>::quiet_NaN()})
            assert(sstlang251::percentSeparator(v,key)==-1);
    }
    for (auto tag : {u"ar-EG",u"en-US-u-nu-arab",u"en",u"de-CH",u""})
        assert(sstlang251::percentSeparator(100,tag)==-1);
    std::cout << checked << " whole percentages match ICU " << U_ICU_VERSION << '\n';
}
