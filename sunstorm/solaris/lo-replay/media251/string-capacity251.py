"""Size private SAL bootstrap, URI and Unicode buffers before they become immutable."""
from pathlib import Path
import sys


def patch(unit, source):
    # Bootstrap and URI already include <algorithm>. Preserve the
    # upstream upper bounds for initial allocation and normal growth.
    if unit == 'bootstrap':
        edits = [("OUStringBuffer buf(2048);",
                  """OUStringBuffer buf(static_cast<sal_Int32>(
        std::clamp<std::size_t>(text.size(), 48, 2048)));""")]
    elif unit == 'uri':
        edits = [
            ("sal_Int32 nCapacity = 256;",
             "sal_Int32 nCapacity = std::clamp<sal_Int32>(pText->length, 16, 256);"),
            ("OUStringBuffer aBuffer(256);",
             """// A reference with a scheme never needs the base. Cap both
    // terms before addition so even very long inputs cannot overflow.
    sal_Int32 initial = std::min<sal_Int32>(pRelUriRef->length, 256);
    if (!aRelComponents.aScheme.isPresent())
        initial += std::min<sal_Int32>(pBaseUriRef->length, 256 - initial);
    OUStringBuffer aBuffer(initial);""")]
    elif unit == 'ustring':
        edits = [("""            else if ( (c & 0xF8) == 0xF0 )
                pStr += 4;""",
                  """            else if ( (c & 0xF8) == 0xF0 )
            {
                // A supplementary scalar becomes a UTF-16 surrogate pair.
                // Conversion below still handles malformed sequences.
                if (pEndStr - pStr < 4)
                    pStr = pEndStr;
                else
                {
                    ++n;
                    pStr += 4;
                }
            }""")]
    else:
        raise ValueError(unit)
    if unit != 'ustring' and '#include <algorithm>' not in source:
        raise ValueError('missing algorithm header')
    for old, new in edits:
        if source.count(old) != 1:
            raise ValueError(f'expected one {old} in {unit}')
        source = source.replace(old, new)
    return source


if __name__ == '__main__':
    root = Path(sys.argv[1])
    for unit in ('bootstrap', 'uri', 'ustring'):
        name = unit+'.cxx'
        with Path(name).open('x') as out:
            out.write(patch(unit, (root/name).read_text()))
