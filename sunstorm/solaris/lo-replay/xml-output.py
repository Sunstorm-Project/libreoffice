"""Bound the XML staging buffer and transfer nested OOXML marks by ownership."""
from pathlib import Path
import sys

base = 'sax/source/tools/'
cache = base+'CachedOutputStream.hxx'
header = base+'fastserializer.hxx'
serializer = base+'fastserializer.cxx'

output = '''    void writeBytes( const sal_Int8* pStr, sal_Int32 nLen )
    {
        while (nLen > 0)
        {
            if (mnCacheWrittenSize == mnMaximumSize)
                flush();
            if (!maCache)
                maCache.reset(new sal_Int8[mnMaximumSize]);
            const sal_Int32 count = std::min(nLen, mnMaximumSize - mnCacheWrittenSize);
            memcpy(maCache.get() + mnCacheWrittenSize, pStr, count);
            mnCacheWrittenSize += count;
            pStr += count;
            nLen -= count;
        }
    }

    void flush()
    {
        if (!mnCacheWrittenSize)
            return;
        // Hand off an immutable, exact-sized block. A consumer may retain it
        // after writeBytes returns. Keep the pending bytes if delivery fails.
        if (mbWriteToOutStream)
            mxOutputStream->writeBytes(css::uno::Sequence<sal_Int8>(maCache.get(), mnCacheWrittenSize));
        else
            mpForMerge->append(Int8Sequence(maCache.get(), mnCacheWrittenSize));
        mnCacheWrittenSize = 0;
    }
'''

methods = '''        virtual Parts takeData();
        void append(const Int8Sequence& part) override { current().push_back(part); }
        void append(Parts& parts) { auto& dest = current(); dest.splice(dest.end(), parts); }
        virtual void prepend(Parts& parts) { maData.splice(maData.begin(), parts); }
        void postpone(Parts& parts) { maPostponed.splice(maPostponed.end(), parts); }
#if OSL_DEBUG_LEVEL > 0
        virtual void print();
#endif
    protected:
        virtual Parts& current() { return maData; }
'''

sorted_methods = '''        void setCurrentElement( ::sal_Int32 nToken ) override;
        Parts takeData() override;
        void prepend(Parts& parts) override { append(parts); }
#if OSL_DEBUG_LEVEL > 0
        void print() override;
#endif
    protected:
        Parts& current() override { return maData[mnCurrentElement]; }
'''

implementation = '''    FastSaxSerializer::Parts FastSaxSerializer::ForMerge::takeData()
    {
        maData.splice(maData.end(), maPostponed);
        return std::move(maData);
    }

    void FastSaxSerializer::ForSort::setCurrentElement(sal_Int32 element)
    {
        if (std::find(maOrder.begin(), maOrder.end(), element) != maOrder.end())
            mnCurrentElement = element;
    }

    FastSaxSerializer::Parts FastSaxSerializer::ForSort::takeData()
    {
        Parts result;
        for (const auto index : maOrder)
        {
            auto it = maData.find(index);
            if (it != maData.end())
            {
                // Orders can repeat keys. Copy only ref-counted block handles.
                const auto& blocks = it->second;
                result.insert(result.end(), blocks.begin(), blocks.end());
            }
        }
        maData.clear();
        auto tail = ForMerge::takeData();
        result.splice(result.end(), tail);
        return result;
    }

#if OSL_DEBUG_LEVEL > 0
    void FastSaxSerializer::ForMerge::print()
    {
        for (const auto* list : { &maData, &maPostponed })
            for (const auto& block : *list)
                std::cerr.write(reinterpret_cast<const char*>(block.getConstArray()), block.getLength());
    }

    void FastSaxSerializer::ForSort::print()
    {
        for (auto index : maOrder)
        {
            auto it = maData.find(index);
            if (it != maData.end())
                for (const auto& block : it->second)
                    std::cerr.write(reinterpret_cast<const char*>(block.getConstArray()), block.getLength());
        }
        ForMerge::print();
    }
#endif

'''

drain = '''            auto blocks = maMarkStack.top()->takeData();
            maMarkStack.pop();
            mbMarkStackEmpty = true;
            maCachedOutputStream.resetOutputToStream();
            while (!blocks.empty())
            {
                const auto& block = blocks.front();
                maCachedOutputStream.writeBytes(block.getConstArray(), block.getLength());
                blocks.pop_front();
            }
'''


def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError(old)
    return s.replace(old, new)


def span(s, first, last, replacement):
    start = s.index(first)
    return once(s, s[start:s.index(last, start+len(first))], replacement)


def buffer(s):
    s = once(s, '#include <cstring>', '#include <algorithm>\n#include <cstring>')
    s = once(s, '0x100000; // 1Mbyte', '8192;')
    s = once(s, 'const Int8Sequence maCache;', 'std::unique_ptr<sal_Int8[]> maCache;')
    s = once(s, '    uno_Sequence *pSeq;\n', '')
    s = span(s, '    CachedOutputStream() :', '    const css::uno::Reference',
             '    CachedOutputStream() : mnCacheWrittenSize(0), mbWriteToOutStream(true) {}\n\n')
    return span(s, '    /// cache string and if limit', '};\n\n}', output)


def declarations(s):
    s = once(s, '#include "CachedOutputStream.hxx"', '#include "CachedOutputStream.hxx"\n#include <list>')
    s = span(s, '    class ForMerge :', '    public:', '''    using Parts = std::list<Int8Sequence>;
    class ForMerge : public ForMergeBase
    {
        Parts maData;
        Parts maPostponed;

''')
    s = span(s, '        virtual Int8Sequence& getData();', '    };', methods)
    s = once(s, 'std::map< ::sal_Int32, Int8Sequence > maData;', 'std::map< ::sal_Int32, Parts > maData;')
    return span(s, '        void setCurrentElement( ::sal_Int32 nToken ) override;', '    };', sorted_methods)


def writer(s):
    s = once(s, '// flush, so that we get everything in getData()', '// Finish pending bytes before transferring the mark.')
    s = span(s, '            Int8Sequence aSeq( maMarkStack.top()->getData()', '            return;', drain)
    s = once(s, 'const Int8Sequence aMerge( maMarkStack.top()->getData() );',
             'auto aMerge = maMarkStack.top()->takeData();')
    return span(s, '    Int8Sequence& FastSaxSerializer::ForMerge::getData()', '} // namespace sax_fastparser', implementation)


if __name__ == '__main__':
    root = Path(sys.argv[1])
    files = {p: fn((root/p).read_text()) for p, fn in
             ((cache, buffer), (header, declarations), (serializer, writer))}
    for p, data in files.items():
        (root/p).write_text(data)
