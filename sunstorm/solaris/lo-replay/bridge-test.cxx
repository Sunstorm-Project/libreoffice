extern "C" void sample(const char*);
#include <sal/config.h>
#include <cppuhelper/implbase.hxx>
#include <com/sun/star/lang/XMain.hpp>
#include <uno/mapping.hxx>
#include <uno/dispatcher.h>
#include <cstdio>
using namespace com::sun::star;
class Probe final: public cppu::WeakImplHelper<lang::XMain> {
public:
 sal_Int32 SAL_CALL run(const uno::Sequence<rtl::OUString>& args) override {
   return args.getLength()==1 && args[0]==u"SPARC"_ustr ? 6173 : -1;
 }
};
static void noop(uno_Interface*) {}
static void dispatch(uno_Interface* self, const typelib_TypeDescription* member,
                     void* result,void** argv,uno_Any** err) {
 *err=nullptr;
 auto md=reinterpret_cast<const typelib_InterfaceMethodTypeDescription*>(member);
 auto slot=md->aBase.nPosition;
 printf("reverse slot=%d\n",int(slot));
 if(slot==0) {
  uno_any_construct(static_cast<uno_Any*>(result),&self,reinterpret_cast<typelib_TypeDescription*>(md->pInterface),nullptr);
 } else if(slot==3) {
  auto& seq=*static_cast<uno::Sequence<rtl::OUString>*>(argv[0]);
  *static_cast<sal_Int32*>(result)=seq.getLength()==1 && seq[0]==u"SPARC"_ustr ? 7316 : -2;
 }
}
#include "trace.inc"
int main(){
 setbuf(stdout,nullptr);
 diagnostic();
 sample("startup");
 uno::Reference<lang::XMain> obj(new Probe);
 uno::Mapping m(u"gcc3"_ustr,u"uno"_ustr);
 if(!m.is()) return 2;
 puts("mapping ok");
 sample("mapped");
 auto const& t=cppu::UnoType<lang::XMain>::get();
 auto p=static_cast<uno_Interface*>(m.mapInterface(obj.get(),t));
 if(!p) return 3;
 puts("proxy ok");
 typelib_TypeDescription *desc=nullptr,*member=nullptr;
 typelib_typedescriptionreference_getDescription(&desc,t.getTypeLibType());
 if(!desc || !typelib_typedescription_complete(&desc))return 4;
 auto td=reinterpret_cast<typelib_InterfaceTypeDescription*>(desc);
 typelib_typedescriptionreference_getDescription(&member,td->ppMembers[0]);
 if(!member)return 5;
 uno::Sequence<rtl::OUString> args{u"SPARC"_ustr};
 void* argv[]={&args};
 sal_Int32 ret=0;
 uno_Any exc,*err=&exc;
 p->pDispatcher(p,member,&ret,argv,&err);
 if(err)return 6;
 printf("XMain.run=%d\n",int(ret));
 typelib_typedescription_release(member);
 typelib_typedescription_release(desc);
 p->release(p);
 if(ret!=6173)return 7;
 sample("forward");
 static uno_Interface entry={noop,noop,dispatch};
 uno::Mapping reverse(u"uno"_ustr,u"gcc3"_ustr);
 if(!reverse.is())return 8;
 auto cpp=static_cast<lang::XMain*>(reverse.mapInterface(&entry,t));
 if(!cpp)return 9;
 puts("reverse proxy ok");
 printf("cpp=%p vtbl=%p run=%p\n",cpp,*(void***)cpp,(*(void***)cpp)[3]);
 ret=cpp->run(args);
 printf("reverse result=%d\n",int(ret));
 cpp->release();
 sample("reverse");
 return ret==7316 ? 0 : 10;
}
