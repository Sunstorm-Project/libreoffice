# SPDX-License-Identifier: MPL-2.0
"""Operation-local ODF text import and export resources."""

sources = ('xmloff/source/text/txtimp.cxx', 'xmloff/source/text/txtparae.cxx')


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review ODF text source: '+old[:70])
    return text.replace(old, new)


def section(text, start, end):
    begin = text.index(start)
    return text[begin:text.index(end, begin+len(start))]


# A missing supplier is a normal capability result. Publish a result only
# after the call succeeds, so exceptions propagate and later calls can retry.
lookup = """
    uno::Reference<frame::XModel> const model251;
    using Names251 = uno::Reference<container::XNameAccess>;
    using Styles251 = uno::Reference<container::XNameContainer>;
    std::optional<Names251> families251;

    Styles251 const& style251(std::optional<Styles251>& slot, OUString const& name)
    {
        if (!slot)
        {
            if (!families251)
            {
                Reference<XStyleFamiliesSupplier> supplier(model251, UNO_QUERY);
                Names251 families;
                if (supplier.is())
                    families.set(supplier->getStyleFamilies(), UNO_SET_THROW);
                families251.emplace(std::move(families));
            }
            Styles251 value;
            if (families251->is() && (*families251)->hasByName(name))
                value.set((*families251)->getByName(name), UNO_QUERY);
            slot.emplace(std::move(value));
        }
        return *slot;
    }
"""


def importer(text):
    old = section(text, '    Reference< XStyleFamiliesSupplier > xFamiliesSupp( rModel, UNO_QUERY );',
                  '\n}\n\nXMLTextImportHelper::~XMLTextImportHelper()')
    if (old.count('xFamilies->hasByName(')!=6 or old.count('->getByName(')!=6
            or old.count('new XMLTextPropertySetMapper(')!=5
            or old.count('UNO_QUERY')!=10 or text.count('m_xFrameImpPrMap')!=2):
        raise ValueError('review eager import setup')
    text = once(text, old, '')
    text = once(text, '    uno::Reference<container::XNameContainer> m_xParaStyles;',
                lookup+'    uno::Reference<container::XNameContainer> m_xParaStyles;')
    text = once(text, '        ,   m_xServiceFactory( rModel, UNO_QUERY )',
                '        ,   model251(rModel)\n        ,   m_xServiceFactory( rModel, UNO_QUERY )')
    for key, family, getter in [('Para','Paragraph','Para'), ('Text','Character','Text'),
                                ('Num','Numbering','Numbering'), ('Frame','Frame','Frame'),
                                ('Page','Page','Page'), ('Cell','Cell','Cell')]:
        member = 'm_x'+key+'Styles'
        name = 'u"'+family+'Styles"_ustr'
        if name not in old or member+'.set(' not in old:
            raise ValueError(member)
        text = once(text,'uno::Reference<container::XNameContainer> '+member+';',
                    'std::optional<Styles251> '+member+';')
        call = 'Get'+getter+'Styles()'
        text = text.replace('m_xImpl->'+member,call)
        text = once(text,'    return '+call+';',
                    f'    return m_xImpl->style251(m_xImpl->{member}, {name});')
    for key, interface, method in [('TextFrames','Frames','TextFrames'),
                                   ('Graphics','GraphicObjects','GraphicObjects'),
                                   ('Objects','EmbeddedObjects','EmbeddedObjects')]:
        member = 'm_x'+key
        supplier = 'XText'+interface+'Supplier'
        if supplier not in old or '->get'+method+'()' not in old:
            raise ValueError(key)
        text = text.replace('m_xImpl->'+member,'m_xImpl->get'+key+'251()')
        text = once(text,'    uno::Reference<container::XNameAccess> '+member+';',f"""
    std::optional<Names251> {member};
    Names251 const& get{key}251()
    {{
        if (!{member})
        {{
            Reference<{supplier}> supplier(model251, UNO_QUERY);
            Names251 value;
            if (supplier.is())
                value.set(supplier->get{method}());
            {member}.emplace(std::move(value));
        }}
        return *{member};
    }}""")
    # Keep collision precedence and use the same owner for the property read.
    anchor = '    void InitOutlineStylesCandidates()'
    text = once(text,anchor,'''    Names251 findFrame251(const OUString& name)
    {
        if (auto const& frames = getTextFrames251(); frames.is() && frames->hasByName(name))
            return frames;
        if (auto const& graphics = getGraphics251(); graphics.is() && graphics->hasByName(name))
            return graphics;
        if (auto const& objects = getObjects251(); objects.is() && objects->hasByName(name))
            return objects;
        return {};
    }

'''+anchor)
    probe = section(text,'    return (m_xImpl->getTextFrames251().is()', '\n}')
    duplicate = section(text,'    if (HasFrameByName(sName))',
                        '        Reference< XPropertySetInfo > xPropSetInfo = xOtherFrame')
    if (probe.count('->hasByName(rName)')!=3 or duplicate.count('->hasByName(sName)')!=3
            or duplicate.count('->getByName(sName)')!=3):
        raise ValueError('review frame name resolution')
    text = once(text,probe,'    return m_xImpl->findFrame251(rName).is();')
    text = once(text,duplicate,'''    if (auto owner = m_xImpl->findFrame251(sName); owner.is())
    {
        uno::Reference<beans::XPropertySet> xOtherFrame(owner->getByName(sName), uno::UNO_QUERY);

''')
    text = once(text,'    std::unique_ptr< SvXMLImportPropertyMapper > m_xFrameImpPrMap;\n','')
    for family in ('Para','Text','Section','Ruby'):
        key = 'm_xImpl->m_x'+family+'ImpPrMap'
        mapper = 'SvXMLImportPropertyMapper' if family=='Ruby' else 'XMLTextImportPropertyMapper'
        if key+' =\n        std::make_unique<'+mapper+'>' not in old:
            raise ValueError(key)
        line = '    return '+key+'.get();'
        text = once(text,line,f"""    if (!{key})
    {{
        rtl::Reference<XMLPropertySetMapper> props(
            new XMLTextPropertySetMapper(TextPropMap::{family.upper()}, false));
        {key} = std::make_unique<{mapper}>(props, m_xImpl->m_rSvXMLImport);
    }}
"""+line)
    return text


def exporter(text):
    text = once(text,'#include <list>','#include <list>\n#include <optional>')
    old = section(text, '    class BoundFrameSets\n', '\n}\n\n#ifdef DBG_UTIL')
    ctor = section(text, 'BoundFrameSets::BoundFrameSets(', 'void FieldParamExporter::Export()')
    text = once(text,ctor,'')
    # Enumeration does not require categorizing every object's anchor. Keep
    # the live enumeration provider for both operations. Publish an index
    # only after Fill succeeds, without exposing a partially populated map.
    body = """    class BoundFrameSets
    {
        using Access251 = Reference<XEnumerationAccess>;
        Reference<XInterface> const model251;

        struct Group251
        {
            std::optional<Access251> access;
            std::unique_ptr<BoundFrames> frames;

            const BoundFrames* index(const Access251& source, BoundFrames::filter_t filter)
            {
                if (!frames)
                    frames = std::make_unique<BoundFrames>(source, filter);
                return frames.get();
            }
        };
    public:
        explicit BoundFrameSets(const Reference<XInterface>& model) : model251(model) {}
"""
    for key, interface, method, predicate in (
            ('Texts','XTextFramesSupplier','getTextFrames','TextContentsUnfiltered'),
            ('Graphics','XTextGraphicObjectsSupplier','getGraphicObjects','TextContentsUnfiltered'),
            ('Embeddeds','XTextEmbeddedObjectsSupplier','getEmbeddedObjects','TextContentsUnfiltered'),
            ('Shapes','XDrawPageSupplier','getDrawPage','ShapeFilter')):
        if ('Reference<'+interface+'>' not in ctor or '->'+method+'()' not in ctor
                or 'm_p'+key+'.reset(new BoundFrames(' not in ctor
                or '&lcl_'+predicate not in ctor or old.count('Get'+key+'()')!=1):
            raise ValueError('review bound frame source '+key)
        body += f"""
    private:
        Group251 group{key};
        const Access251& access{key}()
        {{
            auto& slot = group{key}.access;
            if (!slot)
            {{
                Reference<{interface}> supplier(model251, UNO_QUERY);
                Access251 source;
                if (supplier.is())
                    source.set(supplier->{method}(), UNO_QUERY);
                slot.emplace(std::move(source));
            }}
            return *slot;
        }}
    public:
        const BoundFrames* Get{key}();
        Reference<XEnumeration> enumerate{key}()
        {{
            auto const& source = access{key}();
            return source.is() ? source->createEnumeration() : Reference<XEnumeration>();
        }}
"""
        request = 'm_pBoundFrameSets->Get'+key+'()->createEnumeration()'
        # Shapes are also enumerated during the muted form control pass.
        if text.count(request) != (2 if key=='Shapes' else 1):
            raise ValueError('review enumeration callers '+key)
        text = text.replace(request,'m_pBoundFrameSets->enumerate'+key+'()')
        # The filters are defined after the class.
        anchor = 'void FieldParamExporter::Export()'
        text = once(text,anchor,f"""const BoundFrames* BoundFrameSets::Get{key}()
{{
    return group{key}.index(access{key}(), &lcl_{predicate});
}}

"""+anchor)
    text = once(text, old, body+'    };')
    obsolete = section(text, '            Reference<XEnumeration> createEnumeration() const',
                       '\n        private:')
    text = once(text,obsolete,'')
    # The bounds index no longer needs to retain the enumeration access.
    text = once(text,'''                : m_xEnumAccess(rEnumAccess)
            {
                Fill(rFilter);
            };
            BoundFrames()
                {};''','''            {
                Fill(rEnumAccess, rFilter);
            };''')
    text = once(text,'''            const Reference<XEnumerationAccess> m_xEnumAccess;
            void Fill(const filter_t& rFilter);''',
                '            void Fill(const Reference<XEnumerationAccess>& source, const filter_t& rFilter);')
    text = once(text,'void BoundFrames::Fill(const filter_t& rFilter)',
                'void BoundFrames::Fill(const Reference<XEnumerationAccess>& source, const filter_t& rFilter)')
    text = once(text,'if(!m_xEnumAccess.is())','if(!source.is())')
    text = once(text,'m_xEnumAccess->createEnumeration()', 'source->createEnumeration()')
    if text.count('m_pIndexMarkExport')!=3:
        raise ValueError('review index mark export')
    text = once(text,'    m_pIndexMarkExport.reset( new XMLIndexMarkExport( rExp ) );\n','')
    anchor = '                m_pIndexMarkExport->ExportIndexMark(xPropSet, bAutoStyles);'
    return once(text,anchor,'''                if (!m_pIndexMarkExport)
                    m_pIndexMarkExport = std::make_unique<XMLIndexMarkExport>(GetExport());
'''+anchor)


def apply(src, out, control):
    for path, transform in zip(sources,(importer,exporter),strict=True):
        text = (src/path).read_text()
        dest = out/path
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('x') as file:
            file.write(text if control else transform(text))
