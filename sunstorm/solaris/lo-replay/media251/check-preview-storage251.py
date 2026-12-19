"""Host exercise of the actual private preview file and record operations."""
from pathlib import Path
import subprocess
import tempfile

src = Path(__file__).with_name('preview-disk251.inc').read_text()
record = src[src.index('struct PreviewStore251'):src.index('class PreviewStream251')]
test = r'''
#include <algorithm>
#include <bitset>
#include <cassert>
#include <cerrno>
#include <cstdlib>
#include <fcntl.h>
#include <memory>
#include <mutex>
#include <unistd.h>
#include <vector>
struct BitmapReplacement {};
static int previewTemp251(char* path) { return mkstemp(path); }
''' + record + r'''
int main() {
    auto store = std::make_shared<PreviewStore251>();
    assert(store->fd >= 0);
    assert(fcntl(store->fd, F_GETFD) & FD_CLOEXEC);
    constexpr size_t block = PreviewStore251::block;
    std::vector<char> image(3*block+73);
    for (size_t i=0; i<image.size(); ++i) image[i]=char(i*17);
    {
        PreviewRecord251 a,b;
        a.store=b.store=store;
        assert(a.writeAt(0,image.data(),block-3));
        assert(b.writeAt(0,image.data(),image.size()));
        assert(a.writeAt(block-3,image.data()+block-3,image.size()-block+3));
        assert(a.blocks[1]!=a.blocks[0]+1);
        const char patch[] = {'D','I','B','!'};
        assert(a.writeAt(block-2,patch,4));
        std::vector<char> got(image.size());
        assert(b.readAt(0,got.data(),got.size()) && got==image);
        std::copy(patch,patch+4,image.begin()+block-2);
        assert(a.readAt(0,got.data(),got.size()) && got==image);
        assert(!a.readAt(a.bytes-1,got.data(),2));
        assert(!a.writeAt(a.limit-1,patch,4));
        assert(store->used.count()==8);
    }
    assert(store->used.none());
    store->next=0;
    {
        PreviewRecord251 c;
        c.store=store;
        assert(c.writeAt(513,"a",1));
        char data[514];
        assert(c.readAt(0,data,sizeof data));
        assert(std::all_of(data,data+513,[](char ch){return ch==0;}));
        assert(data[513]=='a');
        store->used.set();
        assert(!c.writeAt(block,"b",1));
        store->used.reset();
        store->used.set(0);
        assert(ftruncate(store->fd,0)==0);
        assert(!c.readAt(0,data,1));
    }
    assert(store->used.none());
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / 'store'
    subprocess.run(['c++', '-std=c++17', '-pthread', '-x', 'c++', '-', '-o', exe],
                   input=test, text=True, check=True)
    subprocess.run([exe], check=True)
