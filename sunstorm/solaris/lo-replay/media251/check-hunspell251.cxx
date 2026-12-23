// Host-only probe. No hooks or clock substitution in the packaged library.
#include "hunspell.hxx"
#include "filemgr.hxx"
#include <fstream>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <new>
#include <string>

int managers251, delay251, elapsed251;
static size_t calls, requested;
void* operator new(size_t n) {
  void* p = std::malloc(n ? n : 1);
  if (!p) throw std::bad_alloc();
  ++calls;
  requested += n;
  return p;
}
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p, size_t) noexcept { std::free(p); }

std::chrono::steady_clock::time_point clock251() {
  if (delay251 < 0) return std::chrono::steady_clock::now();
  return std::chrono::steady_clock::time_point(std::chrono::milliseconds(1000 + elapsed251));
}

static void print(const char* what, const std::vector<std::string>& items) {
  std::printf("%s %zu", what, items.size());
  for (const auto& s : items) std::printf(" <%s>", s.c_str());
  std::puts("");
}

int main(int argc, char** argv) {
  if (argc == 2) {
    delay251 = -1;
    std::ifstream cases(argv[1]);
    std::string path;
    while (std::getline(cases, path)) {
      std::string base = path.substr(0, path.rfind('.'));
      Hunspell dict((base + ".aff").c_str(), (base + ".dic").c_str());
      std::ifstream stream(path);
      std::string line;
      if (!stream) return 10;
      while (std::getline(stream, line)) {
        int info = 0;
        std::string root;
        bool ok = dict.spell(line, &info, &root);
        std::printf("%d %d %zu ", ok, info, root.size());
        std::fwrite(root.data(), 1, root.size(), stdout);
        std::putchar('\n');
      }
    }
    return cases.eof() ? 0 : 11;
  }
  if (argc != 5) return 2;
  Hunspell words(argv[1], argv[2]);
  std::printf("cost open %d %zu %zu\n", managers251, calls, requested);
  for (auto delay : {0, 250, 251}) {
    for (const char* s : {"Sunstorm", "second", "Second", "Secondx", "Page", "page", "Solar"}) {
      int info = 0;
      elapsed251 = 0;
      delay251 = delay;
      bool ok = words.spell(std::string(s), &info);
      std::printf("query %d %s %d %d\n", delay, s, ok, info);
    }
  }
  elapsed251 = delay251 = 0;
  calls = requested = 0;
  for (int i = 0; i < 1000; ++i) {
    if (!words.spell(std::string("Second")) || !words.spell(std::string("page"))) return 3;
  }
  std::printf("cost checks %d %zu %zu\n", managers251, calls, requested);
  for (auto s : {"second-page", "second-unknown", "second-page-solar", "-page", "page-",
                 "   page.", "SECOND", "SunStorm", "solar-solar-solar-solar-solar-solar-solar-solar-solar-solar-solar"})
    std::printf("split %s %d\n", s, words.spell(std::string(s)));
  for (auto what : {"first", "repeat"}) {
    calls = requested = 0;
    auto result = words.suggest(std::string("secnd"));
    std::printf("cost %s %d %zu %zu\n", what, managers251, calls, requested);
    print(what, result);
  }

  Hunspell rules(argv[3], argv[4]);
  for (auto delay : {0, 250, 251}) {
    for (const char* s : {"Root", "Roots", "Fixed", "Bad", "Only", "Needs", "Homonym", "Block",
                          "Über", "Longdictionaryentryforallocation", "Warning"}) {
      elapsed251 = 0;
      delay251 = delay;
      int info = 0;
      std::string root;
      bool ok = rules.spell(std::string(s), &info, &root);
      std::printf("rules %d %s %d %d %s\n", delay, s, ok, info, root.c_str());
    }
  }
  elapsed251 = delay251 = 0;
  print("analysis", rules.analyze("roots"));
  print("stem", rules.stem(std::string("roots")));
  print("generate", rules.generate(std::string("root"), std::string("roots")));
  std::printf("managers %d\n", managers251);
  for (int length : {0, 1, 1022, 1023, 1024, 1025, 65584, 65585, 65586, 70000}) {
    for (int newline : {0, 1}) {
      for (int nul : {-1, 2, 1024}) {
        std::string text(length, 't');
        if (nul >= 0 && nul < length) text[nul] = '\0';
        {
          std::ofstream f("line");
          f << text;
          if (newline) f << "\nend\n";
        }
        FileMgr input("line");
        std::string value("unchanged");
        bool ok = input.getline(value);
        bool expected = length <= BUFSIZE + 49 && (newline || length);
        if (ok != expected || value != (ok ? text.c_str() : "unchanged")) return 4;
        if (input.getlinenum() != int(ok)) return 5;
        if (input.getline(value) != (ok && newline)) return 6;
        if (ok && newline && value != "end") return 7;
      }
    }
  }
  std::puts("stream 60");
  for (int n : {16, 256, 2048, 25000}) {
    {
      std::ofstream d("scale.dic");
      d << n << '\n';
      for (int i = 0; i < n; ++i) d << "sample" << i << '\n';
    }
    calls = requested = 0;
    Hunspell scale(argv[1], "scale.dic");
    std::printf("cost size%d %d %zu %zu\n", n, managers251, calls, requested);
    for (int i = 0; i < n; ++i)
      if (!scale.spell("sample" + std::to_string(i))) return 8;
    if (scale.spell("sample" + std::to_string(n))) return 9;
  }
  {
    Hunspell flags("flags.aff", "flags.dic");
    for (const char* word : {"alpha", "alphas", "alphax", "prealpha", "betas", "bety", "betax",
                             "alphaalpha", "a'lpha", "alphabeta", "betabeta"})
      std::printf("flags %s %d\n", word, flags.spell(std::string(word)));
  }
  {
    Hunspell missing(argv[1], "absent.dic");
    std::printf("missing %d %zu\n", missing.spell(std::string("page")),
                missing.suggest("secnd").size());
  }
  return 0;
}
