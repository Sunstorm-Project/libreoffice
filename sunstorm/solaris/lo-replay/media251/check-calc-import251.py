"""Exercise the transformed Calc methods using controlled dependencies."""
from pathlib import Path
import subprocess
import sys
import tempfile

folder = Path(sys.argv[1])
xml = (folder/'xmlimprt.cxx').read_text()
opt = (folder/'formulaopt.cxx').read_text()
start = xml.index('FormulaError ScXMLImport::GetFormulaErrorConstant(')
method = xml[start:xml.index('\n}', start)+2]
options = opt.split('case SCFORMULAOPT_OPENCL_SUBSET_OPS:', 1)[1].split('break;', 1)[0]
assert xml.count('mpComp.reset();\n    mpDoc = ') == 2
assert xml.count('new ScCompiler(') == 1
program = r"""
#include <cassert>
#include <memory>
#include <string>
#include <stdexcept>
struct OUString: std::string {
    using std::string::string;
    bool startsWith(const char* s) const { return starts_with(s); }
};
enum class FormulaError { NONE, test };
namespace formula { enum class FormulaGrammar { GRAM_ODFF }; }
struct ScAddress {};
int attempts, live, serializations;
struct ScCompiler {
    int target;
    ScCompiler(int d, ScAddress, formula::FormulaGrammar): target(d) {
        if (++attempts == 1) throw std::runtime_error("first");
        ++live;
    }
    ~ScCompiler() { --live; }
    FormulaError GetErrorConstant(const OUString& s) const {
        assert(s.starts_with("#"));
        return s == "#unknown" ? FormulaError::NONE : FormulaError::test;
    }
};
struct ScXMLImport {
    int* mpDoc = nullptr;
    std::unique_ptr<ScCompiler> mpComp;
    FormulaError GetFormulaErrorConstant(const OUString&) const;
    void target(int* d) { mpComp.reset(); mpDoc = d; }
};
""" + method + r"""
struct Config { OUString mpOpenCLSubsetOpCodes; } config;
Config& GetCalcConfig() { return config; }
OUString ScOpCodeSetToSymbolicString(OUString s) { ++serializations; return s; }
OUString ScStringToOpCodeSet(OUString s) { return s; }
struct Value {
    const char* str;
    bool operator>>=(OUString& value) const {
        if (!str) return false;
        value = str;
        return true;
    }
};
void read(const char* str) {
    Value pValues[] = {{str}};
    int nProp = 0;
""" + options + r"""
}
int main() {
    int a = 1, b = 2;
    ScXMLImport imp;
    auto get = [&](const char* s){ return imp.GetFormulaErrorConstant(s); };
    assert(get("#N/A") == FormulaError::NONE);
    imp.target(&a);
    assert(get("") == FormulaError::NONE && get("text") == FormulaError::NONE && !attempts);
    try { get("#N/A"); assert(false); } catch (const std::runtime_error&) {}
    assert(!live && !imp.mpComp);
    for (auto s : {"#N/A","#DIV/0!","#NULL!","#VALUE!","#REF!","#NAME?","#NUM!","#SPILL!","#err502!"})
        assert(get(s) == FormulaError::test);
    assert(get("#unknown") == FormulaError::NONE && attempts == 2 && live == 1);
    imp.target(&b);
    assert(!live && get("#REF!") == FormulaError::test && imp.mpComp->target == 2);
    imp.target(nullptr);
    assert(!live && get("#REF!") == FormulaError::NONE);
    read("SUM;MIN");
    assert(config.mpOpenCLSubsetOpCodes == "SUM;MIN" && !serializations);
    read(nullptr);
    assert(config.mpOpenCLSubsetOpCodes == "SUM;MIN" && serializations == 1);
    read("");
    assert(config.mpOpenCLSubsetOpCodes.empty() && serializations == 1);
}
"""
with tempfile.TemporaryDirectory() as tmp:
    test = Path(tmp)/'test'
    subprocess.run(['c++', '-std=c++20', '-Wall', '-Wextra', '-Werror',
                    '-fsanitize=address,undefined', '-x', 'c++', '-', '-o', test],
                   input=program, text=True, check=True)
    subprocess.run([test], check=True)
print('Calc compiler lifecycle and option extraction checks passed')
