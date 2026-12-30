# SPDX-License-Identifier: MPL-2.0
"""Recognize byte-identical packaged document palettes without a DOM."""
from hashlib import sha256
import json
import re
from xml.etree import ElementTree as ET

unit = 'svx/source/styles/ColorSets.cxx'
keys = ['dark1','light1','dark2','light2',*[f'accent{i}' for i in range(1,7)],
        'hyperlink','followed-hyperlink']


def catalog(folder):
    # Factor the common markup out of the exact comparison. Never select a
    # palette by pathname, length, name alone, or a collision-prone hash.
    common = None
    rows = []
    for path in sorted(folder.glob('*.theme')):
        raw = path.read_bytes().decode('ascii')
        root = ET.fromstring(raw)
        name = root.attrib['name']
        if (root.tag!='theme' or not re.fullmatch('[A-Za-z]{1,31}',name)
                or len(root)!=1 or root[0].tag!='theme-colors' or root[0].get('name')!=name
                or [c.get('name') for c in root[0]]!=keys or any(c.tag!='color' for c in root[0])):
            raise ValueError(path)
        colors = [c.attrib['color'] for c in root[0]]
        if not all(re.fullmatch('#[0-9a-fA-F]{6}',c) for c in colors):
            raise ValueError(path)
        parts = re.split(r'(?<=name=")'+name+r'(?=")|(?<=color="#)[a-fA-F0-9]{6}(?=")',raw)
        values = [name,name,*[s[1:] for s in colors]]
        if len(parts)!=15 or ''.join(p+v for p,v in zip(parts,values+['']))!=raw:
            raise ValueError(path)
        if common is not None and common!=parts:
            raise ValueError('review theme markup')
        common = parts
        rows.append((len(raw),name,''.join(values[2:])))
    if len(rows)!=7 or len(set(rows))!=7 or max(r[0] for r in rows)>1024:
        raise ValueError('review shipped document palettes')
    return common,rows


def reader(folder):
    parts,rows = catalog(folder)
    return '''    bool packagedColors251(std::string_view bytes)
    {
        static constexpr struct { unsigned size; char name[32]; char rgb[73]; } palettes[] = {
''' + ''.join('            {%d, "%s", "%s"},\n'%row for row in rows) + '''        };
        static constexpr std::string_view markup[] = {
''' + ''.join('            '+json.dumps(s)+',\n' for s in parts) + '''        };
        static constexpr std::string_view keys[] = {
            ''' + ', '.join(map(json.dumps,keys)) + '''
        };
        for (const auto& palette : palettes)
        {
            if (palette.size != bytes.size())
                continue;
            auto input = bytes;
            auto take = [&input](std::string_view field) {
                if (!input.starts_with(field))
                    return false;
                input.remove_prefix(field.size());
                return true;
            };
            if (!take(markup[0]) || !take(palette.name) || !take(markup[1]) || !take(palette.name))
                continue;
            for (unsigned i = 0; i < 12; ++i)
                if (!take(markup[2+i]) || !take({palette.rgb+6*i,6}))
                    return false;
            if (!take(markup[14]) || !input.empty())
                return false;

            model::ColorSet colors(OUString::fromUtf8(palette.name));
            for (unsigned i = 0; i < 12; ++i)
            {
                Color colorValue;
                if (!color::createFromString(OString("#") + OString(palette.rgb+6*i,6), colorValue))
                    return false;
                colors.add(getThemeColor(keys[i]), colorValue);
            }
            mrColorSets.push_back(colors);
            return true;
        }
        return false;
    }

'''


def apply(src, out, control):
    data = (src/unit).read_bytes()
    if sha256(data).hexdigest()!='0494a6cb443f7228819f3b9f509e3a21559eb4981ea61c5b9ca5cfcbd2c3227d':
        raise ValueError('review document palette scanner')
    text = data.decode()
    if not control:
        anchor = '    bool addResource(const OUString& rPath) override'
        text = text.replace(anchor, reader(src/'svx/uiconfig/themes')+anchor)
        text = text.replace('        tools::XmlWalker aWalker;', '''        // Preserve resource precedence and the current file contents. Custom
        // XML, including edits of the same length, uses the normal reader.
        char buffer[1024];
        const auto length = aFileStream.remainingSize();
        if (length && length <= sizeof buffer)
        {
            if (aFileStream.ReadBytes(buffer, length) != length || aFileStream.bad())
                return false;
            if (packagedColors251({buffer, static_cast<std::size_t>(length)}))
                return true;
            if (aFileStream.Seek(0) != 0 || aFileStream.bad())
                return false;
        }

        tools::XmlWalker aWalker;''')
    target = out/unit
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('x') as f:
        f.write(text)
