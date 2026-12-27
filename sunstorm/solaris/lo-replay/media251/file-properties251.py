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
            bool sharesDefinition251(const MyProperty& other) const noexcept
            { return definition.get() == other.definition.get(); }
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
    // Both sets are sorted by name. A copied default still shares its
    // definition after its value changes. Persistent definitions may
    // instead have the same name and must keep their own metadata.
    auto current = properties.begin();
    std::size_t missing = 0;
    for (const auto& prop : m_aDefaultProperties)
    {
        while (current != properties.end() && !current->sharesDefinition251(prop)
               && current->getPropertyName() < prop.getPropertyName())
            ++current;
        if (current != properties.end() && (current->sharesDefinition251(prop)
            || current->getPropertyName() == prop.getPropertyName()))
            ++current;
        else
            ++missing;
    }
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
    # Both getv overloads create a fresh sequence of void Anys. Copy
    # successful values directly, leaving absent fields untouched.
    first = body.index('        PropertySet& propset = it->second.properties;', body.index('TaskManager::getv('))
    last = body.index('            });',first)+len('            });')
    row = body[first:last]
    if 'return it1->getValue();' not in row or 'return uno::Any();' not in row:
        raise ValueError('review file row conversion')
    body = replace(body,row,'        fillRow251(it->second.properties, properties, seq);',2)
    marker = 'uno::Reference< sdbc::XRow >\nTaskManager::getv('
    body = replace(body,marker,'''static void fillRow251(const TaskManager::PropertySet& values,
                       const uno::Sequence<beans::Property>& requested,
                       uno::Sequence<uno::Any>& result)
{
    auto* out = result.getArray();
    for (const auto& field : requested)
    {
        auto found = values.find(field.Name);
        if (found != values.end())
            *out = found->getValue();
        ++out;
    }
}

'''+marker)
    # TaskManager::commit runs under the manager mutex. Share the two
    # immutable descriptors using UNO sequence copy-on-write. Destruction
    # follows the manager, with no process-wide UNO static.
    marker = '        PropertySet                                   m_aDefaultProperties;'
    header = replace(header,marker,marker+'''
        css::uno::Sequence<css::ucb::ContentInfo> creatable251_;
''')
    body = replace(body,'''        it1->setValue( uno::Any(
            isDirectory || !aFileStatus.isValid( osl_FileStatus_Mask_Type )
                ? queryCreatableContentsInfo()
                : uno::Sequence< ucb::ContentInfo >() ) );''','''    {
        if (isDirectory || !aFileStatus.isValid( osl_FileStatus_Mask_Type ))
        {
            if (!creatable251_.hasElements())
                creatable251_ = queryCreatableContentsInfo();
            it1->setValue(uno::Any(creatable251_));
        }
        else
            it1->setValue(uno::Any(uno::Sequence<ucb::ContentInfo>()));
    }''')
    sources.update({'filtask.hxx':header,'filinl.hxx':inline,'filtask.cxx':body})
    dest.mkdir(parents=True)
    for name,text in sources.items():
        (dest/name).write_text(text)


if __name__ == '__main__':
    overlay(*map(Path,sys.argv[1:]))
