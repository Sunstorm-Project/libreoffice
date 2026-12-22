# SPDX-License-Identifier: MPL-2.0
"""Private UCP file overlay. Keep mutable values and states per content."""
from pathlib import Path
import re
import sys


def replace(s, old, new, n=1):
    if s.count(old) != n:
        raise ValueError(('review file property source', old, s.count(old)))
    return s.replace(old,new)


def overlay(src, dest):
    sources = {f.name:f.read_text() for f in src.iterdir() if f.suffix in ('.hxx','.cxx')}
    header, inline, body = (sources[k] for k in ('filtask.hxx','filinl.hxx','filtask.cxx'))
    header = replace(header,'#include <mutex>', '#include <osl/interlck.h>\n#include <rtl/ref.hxx>\n#include <mutex>')
    first = header.index('            OUString                    PropertyName;')
    last = header.index('            MyProperty( bool',first)
    fields = header[first:last]
    if re.findall(r'(\w+);',fields) != ['PropertyName','Handle','isNative','Typ','Value','State','Attributes']:
        raise ValueError('review file property fields')
    header = replace(header,fields,'''            struct Definition {
                OUString PropertyName;
                sal_Int32 Handle;
                bool isNative;
                css::uno::Type Typ;
                sal_Int16 Attributes;
                mutable oslInterlockedCount refs = 0;
                void acquire() const noexcept { osl_atomic_increment(&refs); }
                void release() const noexcept {
                    if (osl_atomic_decrement(&refs) == 0)
                        delete this;
                }
            };
            rtl::Reference<const Definition> definition;
            css::uno::Any Value;
            css::beans::PropertyState State;
        public:
''')
    header = replace(header,'return PropertyName;', 'return definition->PropertyName;')
    header = replace(header,'        struct MyPropertyLess\n        {','''        struct MyPropertyLess
        {
            bool operator()(const MyProperty& a, const OUString& b) const
            { return a.getPropertyName() < b; }
            bool operator()(const OUString& a, const MyProperty& b) const
            { return a < b.getPropertyName(); }
''')
    for field in ('Handle','isNative','Typ','Attributes'):
        inline = replace(inline,'return '+field+';', 'return definition->'+field+';')
    key = 'TaskManager::MyProperty::MyProperty('
    first = body.index(key+' const OUString&')
    last = body.index(key+' bool',first)
    body = replace(body,body[first:last],'')
    body = replace(body,'''    : PropertyName( thePropertyName ),
      Handle( theHandle ),
      isNative( theisNative ),
      Typ( theTyp ),
      Value( theValue ),
      State( theState ),
      Attributes( theAttributes )''','''    : definition(new Definition{
          thePropertyName, theHandle, theisNative, theTyp, theAttributes}),
      Value( theValue ),
      State( theState )''')
    # Insertion is unique by name. Persistent values, including an
    # explicit ContentType, must win over all defaults on every visit.
    first = body.index('    MyProperty ContentTProperty', body.index('void TaskManager::insertDefaultProperties('))
    last = body.index('\n}',first)
    old = body[first:last]
    if 'properties.insert( defaultprop );' not in old or 'ContentNotDefau' not in old:
        raise ValueError('review default property merge')
    body = replace(body,old,'''    PropertySet& properties = it->second.properties;
    if (properties.empty())
    {
        properties = PropertySet(m_aDefaultProperties);
        return;
    }
    auto missing = std::count_if(m_aDefaultProperties.begin(), m_aDefaultProperties.end(),
        [&properties](const MyProperty& p) { return properties.find(p) == properties.end(); });
    if (missing)
    {
        properties.reserve(properties.size() + missing);
        for (const auto& prop : m_aDefaultProperties)
            properties.insert(prop);
    }''')
    for var,expr,n in (('oldProperty','PropertyName',1), ('ContentTProperty','ContentType',1),
                       ('toset','values[i].Name',1), ('readProp','rProp.Name',2)):
        stmt = 'MyProperty '+var+'( '+expr+' );'
        if body.count(stmt)!=n:
            raise ValueError(('review property key',var))
        body = re.sub(r'(?m)^ +'+re.escape(stmt)+r'\n','',body)
        body = replace(body,'.find( '+var+' )','.find( '+expr+' )',2 if var=='oldProperty' else n)
    body,n = re.subn(r'\.find\( MyProperty\( (\w+) \) \)', r'.find( \1 )',body)
    if n != 18:
        raise ValueError(('review file property lookups',n))
    body,n = re.subn(r'm_aContent.emplace\( aUnqPath, *UnqPathData\(\) \)', 'm_aContent.try_emplace( aUnqPath )', body)
    if n != 4:
        raise ValueError(('review file path insertion',n))
    sources.update({'filtask.hxx':header,'filinl.hxx':inline,'filtask.cxx':body})
    dest.mkdir(parents=True)
    for name,text in sources.items():
        (dest/name).write_text(text)


if __name__ == '__main__':
    overlay(*map(Path,sys.argv[1:]))
