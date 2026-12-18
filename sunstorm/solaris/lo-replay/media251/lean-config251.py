"""Changes confined to the temporary configmgr build tree."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def patch(name,old,new):
    path=root/name
    s=path.read_text()
    assert s.count(old)==1,(name,old)
    path.write_text(s.replace(old,new))
# Per-parser storage goes away when a component finishes parsing.
patch('valueparser.hxx','    int layer_;','''    OUString strings251[128];
    void share251(css::uno::Any& item);
    int layer_;''')
anchor='bool ValueParser::endElement()'
patch('valueparser.cxx',anchor,'''void ValueParser::share251(css::uno::Any& item) {
    OUString value;
    if (!(item >>= value) || value.isEmpty() || value.getLength()>1024) return;
    OUString& prior=strings251[static_cast<unsigned>(value.hashCode()) & 127];
    if (value == prior) item <<= prior;
    else prior=std::move(value);
}

'''+anchor)
stmt='                *pValue = parseValue(separator_, pad_.get(), type_);'
patch('valueparser.cxx',stmt,stmt+'\n                if (type_==TYPE_STRING) share251(*pValue);')
stmt='            parseValue(OString(), pad_.get(), elementType(type_)));'
patch('valueparser.cxx',stmt,stmt+'\n        if (type_==TYPE_STRING_LIST) share251(items_.back());')
