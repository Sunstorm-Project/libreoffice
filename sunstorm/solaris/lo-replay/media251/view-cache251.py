"""Make the private Draw view cache lazy without moving derived SPARC fields."""
from pathlib import Path
import sys

header = Path('include/svx/sdr/contact/viewcontact.hxx')
unit = Path('svx/source/sdr/contact/viewcontact.cxx')
member = 'mxViewIndependentPrimitive2DSequence'
declaration = '''    using RenderList251 = drawinglayer::primitive2d::Primitive2DContainer;
    using Cache251 = std::unique_ptr<RenderList251>;
    static_assert(sizeof(Cache251) < sizeof(RenderList251));
    static_assert(alignof(Cache251) <= alignof(RenderList251));
    // Keep the size and alignment of the installed private SPARC class.
    alignas(RenderList251) mutable Cache251 mxViewIndependentPrimitive2DSequence;
    [[maybe_unused]] unsigned char maReserved251[sizeof(RenderList251) - sizeof(Cache251)];'''
old = '''    if (mxViewIndependentPrimitive2DSequence != xNew)
    {
        // has changed, copy content
        const_cast<ViewContact*>(this)->mxViewIndependentPrimitive2DSequence = std::move(xNew);
    }

    // return current Primitive2DContainer
    rVisitor.visit(mxViewIndependentPrimitive2DSequence);'''
new = '''    auto& cache = mxViewIndependentPrimitive2DSequence;
    if (xNew.empty())
    {
        cache.reset();
        rVisitor.visit(static_cast<const RenderList251&>(xNew));
        return;
    }
    if (!cache)
        cache = std::make_unique<RenderList251>(std::move(xNew));
    else if (*cache != xNew)
        *cache = std::move(xNew);

    // Reuse equal primitives and their bitmap caches. Keep const visitation.
    rVisitor.visit(static_cast<const RenderList251&>(*cache));'''


def apply(root):
    path = root/header
    text = path.read_text()
    field = '    drawinglayer::primitive2d::Primitive2DContainer '+member+';'
    include = '#include <sal/types.h>'
    if text.count(field)!=1 or text.count(member)!=2 or text.count(include)!=1:
        raise ValueError('review ViewContact class')
    path.write_text(text.replace(include,include+'\n#include <memory>').replace(field,declaration))
    path = root/unit
    text = path.read_text()
    reset = member+' = drawinglayer::primitive2d::Primitive2DContainer();'
    if text.count(old)!=1 or text.count(reset)!=1 or text.count(member)!=4:
        raise ValueError('review ViewContact cache path')
    path.write_text(text.replace(reset,member+'.reset();').replace(old,new))


if __name__=='__main__':
    apply(Path(sys.argv[1]))
