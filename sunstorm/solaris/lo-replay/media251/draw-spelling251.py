# SPDX-License-Identifier: MPL-2.0
"""Schedule Draw background proofing for authored text, including custom prompts."""
from hashlib import sha256

stem = 'sd/source/core/drawdoc4'
source = '3ed0e13c4c52fca023f68b3c21338795f7adbbed565b57581bcad8140c802c7f'


def transform(text):
    if sha256(text.encode()).hexdigest()!=source:
        raise ValueError('review Draw spelling scheduling')
    a = text.index('    SdOutliner* pOutl',text.index('void SdDrawDocument::StartOnlineSpelling'))
    b = text.index('    mpOnlineSpellingList.reset(new ShapeList);',a)
    setup = text[a:b]
    text = text[:a]+text[b:]
    seek = '    mpOnlineSpellingList->seekShape(0);'
    # Use the existing completion branch to retire the search item and clear
    # the initial-spelling flag. No idle or internal outliner for an empty pass.
    text = text.replace(seek, seek+'''
    if (!mpOnlineSpellingList->hasMore())
    {
        OnlineSpellingHdl(nullptr);
        return;
    }

'''+setup.rstrip())
    pos = text.index('// Fill OnlineSpelling list')
    text = text[:pos]+'''// As in Outliner::lclIsValidTextObject, generated prompts are not
// document text. Keep explicitly supplied custom prompts eligible.
static bool spellText251(SdrObject* object)
{
    if (!object || !object->GetOutlinerParaObject()
        || (object->IsEmptyPresObj() && object->GetCustomPromptText().isEmpty()))
        return false;
    auto* text = DynCastSdrTextObj(object);
    return text && text->HasText();
}

'''+text[pos:]
    for old,new in [
        ('if (pObj->GetOutlinerParaObject())','if (spellText251(pObj))'),
        ('if (aGroupIter.Next()->GetOutlinerParaObject())','if (spellText251(aGroupIter.Next()))'),
        # A queued group or individual shape can change before its idle.
        ('if (!(pObj && pObj->GetOutlinerParaObject()) /* && pObj != pView->GetTextEditObject() */)',
         'if (!spellText251(pObj))'),
    ]:
        if text[pos:].count(old)!=1:
            raise ValueError(old)
        text = text[:pos]+text[pos:].replace(old,new)
    before = 'if (pObj->GetOutlinerParaObject() || (pObj->GetObjIdentifier() == SdrObjKind::Group))'
    # Removal must consult actual membership, even after the last word is
    # deleted or a previously empty object gains text during the scan.
    if text.count(before)!=2:
        raise ValueError('review Draw insertion and removal')
    return text.replace(before,'if (spellText251(pObj) || pObj->GetObjIdentifier() == SdrObjKind::Group)',1).replace(
        before,'if (mpOnlineSpellingList->hasShape(*pObj))')
