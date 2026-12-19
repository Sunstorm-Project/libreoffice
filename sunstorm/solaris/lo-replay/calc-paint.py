"""Defer Calc's output EditEngine until a paint pass actually uses it."""
from pathlib import Path
import sys


def adapt(output, text):
    constructor = '    SetCellRotations();\n    InitOutputEditEngine();'
    if output.count(constructor) != 1 or output.count('InitOutputEditEngine();') != 1:
        raise ValueError('unexpected output constructor')
    output = output.replace(constructor, '    SetCellRotations();')
    init = '    InitOutputEditEngine();'
    clear = '                        lcl_ClearEdit( *mxOutputEditEngine );'
    if text.count(init) != 2 or text.count(clear) != 2:
        raise ValueError('unexpected edit engine use')
    for method in ('DrawEdit', 'DrawRotated'):
        start = text.index('void ScOutputData::'+method+'(bool bPixelToLogic)')
        end = text.index('\n}', start)
        body = text[start:end]
        before, sep, after = body.partition(clear)
        if not sep or before.count(init) != 1 or 'mxOutputEditEngine' in before:
            raise ValueError('unexpected first use in '+method)
        # Init refreshes language settings even when the engine already exists.
        # Preserve that per-pass behavior and the per-cell text reset.
        before = before.replace(init, '    bool bEngineReady = false;')
        text = text[:start]+before+'''                        if (!bEngineReady)
                        {
                            InitOutputEditEngine();
                            bEngineReady = true;
                        }
'''+clear+after+text[end:]
    return output, text


if __name__ == '__main__':
    view = Path(sys.argv[1])/'sc/source/ui/view'
    first, second = view/'output.cxx', view/'output2.cxx'
    output, text = adapt(first.read_text(), second.read_text())
    first.write_text(output)
    second.write_text(text)
