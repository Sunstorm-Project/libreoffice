#include <algorithm>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <vector>
#include <string>
#include <cstdio>
extern "C" int sst251_invocation(const char *);
int main(int argc,char **argv){
 if(!argc||sst251_invocation(argv[0]))return 1;
 puts("C++ entered");
 std::vector<std::string> a={"writer","draw","calc"};
 std::sort(a.begin(),a.end());
 std::ostringstream out;
 out.imbue(std::locale::classic());
 out<<a[0]<<' '<<27.125;
 if(out.str()!="calc 27.125")return 2;
 puts("C++ streams OK");
 std::ofstream f("roundtrip"); f<<out.str(); f.close();
 if(!f)return 3;
 std::ifstream in("roundtrip");std::string line;
 if(!std::getline(in,line)||line!=out.str())return 4;
 puts("C++ file OK");
 try{(void)a.at(9);return 5;}catch(const std::out_of_range&){puts("C++ exception OK");}
}
