# SPDX-License-Identifier: MPL-2.0
"""The text-color control changes foreground only. Cancel preserves the whole row."""
from pathlib import Path
from zipfile import ZipFile
import io
import runpy

test=runpy.run_path(str(Path(__file__).with_name('exercise-toolbar-choice251.py')))
attrs={'CharFontName':'style:font-name="Liberation Mono"','FontHeight':'fo:font-size="17.5pt"',
       'StyleApply':'','CharBackColor':'fo:background-color="#ff8000"',
       'BackgroundColor':'fo:background-color="#ff8000"','Color':'fo:color="#006699"'}


def fixture(app,damage=None):
    writer=app=='writer'
    kind='text' if writer else 'spreadsheet'
    family='text' if writer else 'table-cell'
    styles=[]
    rows=[]
    for i,pair in enumerate(test['plan'](app)):
        cmd,action=pair or (None,None)
        values=attrs[cmd] if action=='Apply' else ''
        style='Title' if cmd=='StyleApply' and action=='Apply' else 'Standard' if writer else 'Default'
        if cmd=='Color':
            if damage=='cancel' and action=='Cancel':
                values=attrs['Color']
            if action=='Cancel' and damage=='cancel-opacity':
                values='loext:opacity="100%"'
            if action=='Apply':
                if damage=='opaque':
                    values+=' loext:opacity="100%"'
                if damage=='transparent':
                    values+=' loext:opacity="40%"'
                if damage=='unrelated':
                    values+=' fo:font-weight="bold"'
                if damage=='missing':
                    values=''
                elif damage=='wrong':
                    values='fo:color="#ff8000"'
                elif damage=='background':
                    values='fo:background-color="#006699"'
                elif damage=='both':
                    values+=' '+attrs['BackgroundColor']
        if values:
            label='s'+str(i)
            styles.append(f'<style:style style:name="{label}" style:family="{family}"><style:text-properties {values}/></style:style>')
            style=label
        if writer:
            text=str(301+i)
            if values:
                text=f'<text:span text:style-name="{style}">{text}</text:span>'
                style='Standard'
            rows.append(f'<text:p text:style-name="{style}">{text}</text:p>')
        else:
            rows.append(f'<table:table-row><table:table-cell table:style-name="{style}" office:value-type="float" office:value="{301+i}"/></table:table-row>')
    content=''.join(rows)
    if not writer:
        content='<table:table>'+content+'</table:table>'
    declarations=' '.join(f'xmlns:{k}="{v}"' for k,v in test['ns'].items())
    output=io.BytesIO()
    with ZipFile(output,'w') as archive:
        archive.writestr('mimetype','application/vnd.oasis.opendocument.'+kind)
        archive.writestr('content.xml',f'<office:document-content {declarations}>'
            f'<office:automatic-styles>{"".join(styles)}</office:automatic-styles>'
            f'<office:body><office:{kind}>{content}</office:{kind}></office:body></office:document-content>')
    return output.getvalue()


for app in ('writer','calc'):
    assert test['plan'](app).count(('Color','Apply'))==2
    assert test['plan'](app).count(('Color','Cancel'))==2
    test['check'](app,fixture(app))
    faults=['cancel','missing','wrong','background','both','transparent','cancel-opacity','unrelated']
    if app=='writer':
        test['check'](app,fixture(app,'opaque'))
    else:
        faults.append('opaque')
    for fault in faults:
        try:
            test['check'](app,fixture(app,fault))
        except ValueError as error:
            assert error.args[0][0]=='incorrect selector effect',error
        else:
            raise AssertionError((app,fault))
print('Verified foreground, background and cancellation verdicts for Writer and Calc')
