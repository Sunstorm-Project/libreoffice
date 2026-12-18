struct Masked251 {
    OUString pending;
    bool staged=false;
};
std::unique_ptr<Masked251> mask;
void mask251(bool hidden) {
    if(!edit) {
        edit=std::make_unique<edit251>();
        ops.edit=edit.get();edit->limit=length;edit->columns=kind==SPIN251?16:36;edit->editable=1;
    }
    if(!hidden) {edit->stage=nullptr;edit->owner=nullptr;mask.reset();return;}
    mask=std::make_unique<Masked251>();
    edit->owner=this;
    edit->stage=[](void* owner,int first,int last,const char* data,int count)->int {
        auto& p=*static_cast<Part251*>(owner);
        auto& m=*p.mask;
        m.staged=false;
        try {
            if(first<0 || first>last || last>p.text.getLength() || count<0) return -1;
            auto enc=osl_getThreadTextEncoding();
            OString bytes(data?data:"",count);
            OUString value=OStringToOUString(bytes,enc);
            if(OUStringToOString(value,enc)!=bytes || value.indexOf(sal_Unicode(0))>=0 ||
               value.indexOf(sal_Unicode(10))>=0 || value.indexOf(sal_Unicode(13))>=0 ||
               value.getLength()>count) return -1;
            if(p.length>0 && sal_Int64(p.text.getLength())-last+first+value.getLength()>p.length)
                return -1;
            m.pending=p.text.replaceAt(first,last-first,value);
            m.staged=true;
            return value.getLength();
        } catch(...) {return -1;}
    };
}
bool acceptMask251(const char* display) {
    if(!mask || !mask->staged || !display) return false;
    for(int i=0;i<mask->pending.getLength();++i)
        if(*display++!='*') return false;
    if(*display) return false;
    text=std::move(mask->pending);mask->staged=false;
    return true;
}
