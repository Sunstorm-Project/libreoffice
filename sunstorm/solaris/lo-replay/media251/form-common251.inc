    auto fallback251=[](const char* file,int line) {
        if (std::getenv("SST251_DIALOG_TRACE"))
            fprintf(stderr,"dialog251 fallback %s:%d\n",file,line);
        return -1;
    };
        auto* msg = dynamic_cast<MessageDialog*>(this);
        auto encode=[](const OUString& text, OString& bytes) {
            auto enc=osl_getThreadTextEncoding();
            bytes=OUStringToOString(text,enc);
            return bytes.indexOf(char(0))<0 && OStringToOUString(bytes,enc)==text;
        };
