# SPDX-License-Identifier: MPL-2.0
# Include in each concrete Weld adapter. A spin commits its formatter on
# losing focus. Canvas input already travels through the XIM-aware surface.
inputs=[
    ('focus_in','Widget&,void','m_aFocusInHdl','ENTERFOCUS251','signal_focus_in();return false;'),
    ('mnemonic_activate','Widget&,bool','m_aMnemonicActivateHdl','MNEMONIC251','return signal_mnemonic_activate();'),
    ('command','const CommandEvent&,bool','commandConnected251','COMMAND251',
     'return signal_command(CommandEvent(Point(e.x,e.y),CommandEventId::ContextMenu,e.button!=0));')]
if not numeric:
    inputs.append(('focus_out','Widget&,void','m_aFocusOutHdl','EXITFOCUS251','signal_focus_out();return false;'))
if numeric or k in ('Entry','TextView'):
    inputs.append(('cursor_position','TextWidget&,void','m_aCursorPositionHdl','CARET251','signal_cursor_position();return false;'))
if k!='DrawingArea':
    inputs.append(('size_allocate','const Size&,void','m_aSizeAllocateHdl','ALLOCATE251','signal_size_allocate(Size(e.x,e.y));return false;'))
    for name,link,flag in [('press','Press','PRESS'),('release','Release','RELEASE')]:
        inputs.append(('key_'+name,'const KeyEvent&,bool','m_aKey'+link+'Hdl',flag+'KEY251',
                       'return signal_key_'+name+'(inputKey251(e));'))
    for name,link,flag in [('press','Press','PRESS'),('release','Release','RELEASE'),('move','Motion','MOVE')]:
        signal='motion' if name=='move' else name
        inputs.append(('mouse_'+name,'const MouseEvent&,bool','m_aMouse'+link+'Hdl',flag+'MOUSE251',
                       'return signal_mouse_'+signal+'(inputMouse251(e));'))
# These two classes expose non-virtual adjustment registration. Only
# notify a Weld owner if a controller actually requested the wrapper.
bits=['SCROLLSIGNAL251'] if k in ('ScrolledWindow','TextView') else []
cases=[]
body.append('bool commandConnected251=false;')
for name,sig,link,flag,handler in inputs:
    owner='TextWidget' if name=='cursor_position' else 'Widget'
    extra='commandConnected251=link.IsSet();' if name=='command' else ''
    body.append(f"""void connect_{name}(const Link<{sig}>& link) override {{
        {owner}::connect_{name}(link);
        {extra}
        if(part.ops.handle) model->listen251(part);
    }}""")
    present=link if name=='command' else link+'.IsSet()'
    bits.append(f'({present}?{flag}:0)')
    cases.append(f'case {flag}: {handler}')
body.append('int subscriptions251() const override {return '+' | '.join(bits)+';}')
body.append('bool dispatchInput251(const input251& e) override {if(notify_events_disabled()) return false; switch(e.kind){\n'+
            '\n'.join(cases)+'\ndefault:return false;}}')
