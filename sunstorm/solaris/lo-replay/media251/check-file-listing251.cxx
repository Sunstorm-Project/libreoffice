// SPDX-License-Identifier: MPL-2.0
#include <atomic>
#include <cassert>
#include <cstdio>
#include <memory>
#include <mutex>
#include <unordered_map>
#include <utility>
#include <vector>
#define SAL_WARN(a,b) ((void)0)
#define SAL_CALL
using sal_Int32 = int;
using sal_Int64 = long long;
using OUString = int;
constexpr int operator""_ustr(const char16_t*,size_t) {return 0;}
namespace sal { template<class T> T static_int_cast(size_t n) { return static_cast<T>(n); } }
namespace uno {
struct Any {};
struct XInterface {};
template<class T> struct Sequence {
    int n;
    explicit Sequence(int count=0):n(count){}
    int getLength() const {return n;}
};
template<class T> struct Reference:std::shared_ptr<T> {
    void clear() {this->reset();}
    void set(T* p) {this->reset(p);}
    void operator=(T* p) {set(p);}
    bool is() const {return this->get()!=nullptr;}
};
}
namespace beans { struct Property {}; }
namespace sdbc {
struct XRow {int value;};
struct SQLException { template<class... T> SQLException(T...) {} };
}
namespace ucb {
namespace OpenMode {enum { ALL, DOCUMENTS, FOLDERS }; }
struct XContentIdentifier {int path; int getContentIdentifier() const {return path;}};
}
namespace css {namespace uno=::uno; namespace beans=::beans; namespace sdbc=::sdbc; namespace ucb=::ucb;}
int objects;
struct FileContentIdentifier : ucb::XContentIdentifier {
    explicit FileContentIdentifier(int url):XContentIdentifier{url}{++objects;}
};
enum {osl_FileStatus_Mask_Type=1,osl_FileStatus_Mask_FileURL=2,
      osl_FileStatus_Mask_LinkTargetURL=4,osl_FileStatus_Mask_FileSize=8};
namespace osl {
struct FileBase {enum RC {E_None,E_NOENT,E_INVAL,E_IO};};
struct FileStatus {
    enum Type {Unknown,Directory,Volume,Regular,Link};
    int mask;
    int url=0;
    Type kind=Unknown;
    explicit FileStatus(int requested):mask(requested){}
    bool isValid(int bit) const {return mask&bit;}
    Type getFileType() const {return isValid(osl_FileStatus_Mask_Type)?kind:Unknown;}
    int getFileURL() const {return url;}
    int getLinkTargetURL() const {assert(kind==Link);return url;}
    int getFileSize() const {return url*2;}
};
int resolves;
struct DirectoryItem {
    int n=0;
    bool target=false;
    bool is() const {return n%10!=6;}
    static FileBase::RC get(int path,DirectoryItem& item) {
        ++resolves;
        item={path,true};
        return path%10==6 ? FileBase::E_NOENT : FileBase::E_None;
    }
    FileBase::RC getFileStatus(FileStatus& s) {
        using F=FileStatus;
        if (target) {
            assert(s.mask==osl_FileStatus_Mask_Type);
            if (n%10==7) return FileBase::E_IO;
            if (n%10==8) s.mask=0;
            s.kind=n%10==5 ? F::Directory : F::Regular;
        } else {
            assert(s.mask==15);
            if (n%10==9) return FileBase::E_IO;
            s.url=n;
            s.kind=n%10>=4 ? F::Link : n%10==3 ? F::Volume : n%10==2 ? F::Directory : F::Regular;
        }
        return FileBase::E_None;
    }
};
struct Directory {
    int pos=0,limit=10000;
    bool error=false;
    FileBase::RC getNextItem(DirectoryItem& d) {
        if (error) return FileBase::E_IO;
        if (pos==limit) return FileBase::E_NOENT;
        d={pos++};
        return FileBase::E_None;
    }
    void close() {}
};
}
struct TaskManager;
static int made;
struct XRow_impl:sdbc::XRow {
    XRow_impl(TaskManager*,const uno::Sequence<uno::Any>& values):XRow{values.n} {++made;}
};
struct TaskManager {
    struct Status {
        int value;
        Status(int v):value(v){}
        operator int() const {return value;}
        void compact251(int) {}
    };
    using ContentMap=std::unordered_map<int,Status>;
    int m_aDefaultProperties=0;
    ContentMap m_aContent;
    std::mutex m_aMutex;
    std::atomic<bool> propertiesReady251{false};
    int setups=0;
    void prepareProperties251() {
        std::unique_lock guard(m_aMutex);
        ++setups;
        propertiesReady251=true;
    }
    int creatable251_=0,loads=0,bad=-1;
    ContentMap::iterator insertDefaultProperties(std::unique_lock<std::mutex>&,int path) {
        if (path==bad) throw 42;
        ++loads;
        return m_aContent.try_emplace(path,-1).first;
    }
    void getMaskFromProperties(int& mask,const uno::Sequence<beans::Property>&) {mask=8;}
    void commit(std::unique_lock<std::mutex>&,ContentMap::iterator it,const osl::FileStatus& aFileStatus
#if TRIAL
                ,osl::FileStatus::Type kind251,sal_Int64 dirSize
#endif
                ) {
        // COMMIT
            assert(dirSize==2*it->first && it->first==aFileStatus.url);
            it->second=isFile?osl::FileStatus::Regular:isVolume?osl::FileStatus::Volume:
                isDirectory?osl::FileStatus::Directory:osl::FileStatus::Link;
        }
    }
    void fillRow251(int kind,const uno::Sequence<beans::Property>& props,uno::Sequence<uno::Any>& seq,int) {
        assert(props.n==seq.n);
        if (seq.n) seq.n=kind;
    }
    // GETV
};
// KIND
// DIRECTORY
struct XResultSet_impl {
    TaskManager* m_pMyShell;
    osl::Directory m_aFolder;
    bool m_nIsOpen=true;
    int m_nOpenMode=0,m_nRow=-1,callbacks=0;
    std::mutex m_aMutex;
    uno::Sequence<beans::Property> m_sProperty{4};
    // FIELDS
    explicit XResultSet_impl(TaskManager* p):m_pMyShell(p) {
#if TRIAL
        m_statusMask251=8;
#endif
    }
    void rowCountChanged(std::unique_lock<std::mutex>&) {
        assert(m_aItems.size()==size_t(++callbacks));
#if TRIAL
        assert(m_aItems.back().values.is() && !m_aItems.back().id.is());
#else
        assert(m_aItems.back().is() && !m_aIdents.back().is());
#endif
    }
    void isFinalChanged(std::unique_lock<std::mutex>&) {}
    OUString queryContentIdentifierString();
    bool OneMore(std::unique_lock<std::mutex>&);
    uno::Reference<ucb::XContentIdentifier> queryContentIdentifier();
};
// STRING
// NEXT
// ID
int main() {
    for(int columns:{4,0})
    for(int mode:{ucb::OpenMode::ALL,ucb::OpenMode::DOCUMENTS,ucb::OpenMode::FOLDERS}) {
        made=osl::resolves=0;
        TaskManager task;
        task.m_aContent={{0,-1},{2,-1}};
        XResultSet_impl set(&task);
        set.m_nOpenMode=mode;
        set.m_sProperty.n=columns;
        std::unique_lock lock(set.m_aMutex);
        while(set.OneMore(lock)) {}
        assert(!set.m_nIsOpen && !set.OneMore(lock));
        lock.unlock();
        objects=0;
        assert(!set.queryContentIdentifierString());
        for(int pass=0;pass<2;pass++) {
            int index=0;
            for(int i=0;i<10000;i++) {
                const int k=i%10;
                if(k==9 || (mode!=ucb::OpenMode::ALL &&
                    (mode==ucb::OpenMode::DOCUMENTS)!=(k<2 || k==4))) continue;
                set.m_nRow=index++;
                assert(set.queryContentIdentifierString()==i);
            }
            set.m_nRow=index;
            assert(!set.queryContentIdentifierString() && !set.queryContentIdentifier().is());
            assert(objects==(TRIAL?0:index));
        }
        int stringObjects=objects;
        int count=0;
        for (int i=0;i<10000;i++) {
            int k=i%10;
            bool regular=k<2 || k==4;
            bool wanted=k!=9 && (mode==ucb::OpenMode::ALL ||
                (mode==ucb::OpenMode::DOCUMENTS)==regular);
            assert(task.m_aContent.contains(i)==(TRIAL ? ((wanted && columns) || i==0 || i==2) : k!=9));
            if(!wanted) continue;
            set.m_nRow=count++;
            auto id=set.queryContentIdentifier();
            assert(id->path==i && id==set.queryContentIdentifier());
            assert(set.queryContentIdentifierString()==i);
#if TRIAL
            auto value=set.m_aItems[set.m_nRow].values;
            if (!columns) assert(!value->value && value==set.m_aItems.front().values);
            else assert(value->value==task.m_aContent.at(i));
#else
            assert(set.m_aItems[set.m_nRow]->value==(columns?task.m_aContent.at(i).value:0));
#endif
            if (columns) assert((task.m_aContent.at(i)==osl::FileStatus::Regular)==regular);
        }
        assert(made==(TRIAL?(columns?count:1):9000) && set.callbacks==count && osl::resolves==(TRIAL?(!columns && mode==ucb::OpenMode::ALL ? 0:5000):10000));
        assert(task.m_aContent.at(0)==osl::FileStatus::Regular && task.m_aContent.at(2)==osl::FileStatus::Directory);
        assert(task.loads==(TRIAL?(columns?count+(mode!=ucb::OpenMode::ALL):2):9000));
        assert(objects==count);
        std::printf("trial %d columns %d mode %d visible %d built %d retained paths %zu target lookups %d string objects %d\n",TRIAL,columns,mode,count,made,task.m_aContent.size(),osl::resolves,stringObjects);
    }
    TaskManager task;
    XResultSet_impl set(&task);
    {
        TaskManager tracked;
        tracked.m_aContent={{4,-1},{5,-1}};
        XResultSet_impl urls(&tracked);
        urls.m_sProperty.n=0;
        urls.m_aFolder.limit=9;
        osl::resolves=0;
        std::unique_lock guard(urls.m_aMutex);
        while(urls.OneMore(guard)) {}
        assert(tracked.m_aContent.at(4)==osl::FileStatus::Regular);
        assert(tracked.m_aContent.at(5)==osl::FileStatus::Directory);
        assert(osl::resolves==(TRIAL?2:10));
        assert(tracked.setups==TRIAL);
    }
    {
        TaskManager fresh;
        XResultSet_impl urls(&fresh);
        urls.m_sProperty.n=0;
        urls.m_aFolder.limit=9;
        std::unique_lock guard(urls.m_aMutex);
        while(urls.OneMore(guard)) {}
        assert(!fresh.setups);
        if (TRIAL) assert(fresh.m_aContent.empty());
    }
    task.bad=2;
    std::unique_lock lock(set.m_aMutex);
    assert(set.OneMore(lock) && set.OneMore(lock));
    try {set.OneMore(lock); assert(false);} catch(int err) {assert(err==42);}
    assert(set.OneMore(lock) && set.callbacks==3);
    set.m_aFolder.error=true;
    try {set.OneMore(lock); assert(false);} catch(const sdbc::SQLException&) {}
}
