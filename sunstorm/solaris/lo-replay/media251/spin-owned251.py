# Included by owned251.py inside each numeric entry adapter.
body.append("""
Part251* spin251() override {return &part;}
""")
if k=='SpinButton':
    body.append("""
    sal_Int64 scaled(double v) const {return std::llround(v*Power10(get_digits()));}
    double unscaled(sal_Int64 v) const {return double(v)/Power10(get_digits());}
    void render251() {
        auto token=life251();
        auto txt=format_floating_point_value(part.spinState251().number);
        if(token.expired()) return;
        auto display=txt?*txt:Application::GetSettings().GetLocaleDataWrapper().getNum(scaled(part.spinState251().number),part.spinState251().digits,false,true);
        if(display==part.text) return;
        if(!part.ops.handle) {part.text=display;return;}
        writeText251(display);
        do_set_position(-1);
    }
    void set_floating_point_value(double v) override {
        part.spinState251().number=std::clamp(v,part.spinState251().low,part.spinState251().high);render251();
    }
    double get_floating_point_value() const override {return part.spinState251().number;}
    void set_floating_point_range(double a,double b) override {
        part.spinState251().low=a;part.spinState251().high=std::max(a,b);set_floating_point_value(part.spinState251().number);
    }
    void get_floating_point_range(double& a,double& b) const override {
        a=part.spinState251().low;b=part.spinState251().high;
    }
    void set_floating_point_increments(double a,double b) override {
        part.spinState251().delta=a;part.spinState251().jump=b;
    }
    void get_floating_point_increments(double& a,double& b) const override {
        a=part.spinState251().delta;b=part.spinState251().jump;
    }
    void set_digits(unsigned int n) override {
        if(n>9){fail251(model->file,part.id,__func__);return;}
        part.spinState251().digits=n;render251();
    }
    unsigned int get_digits() const override {return part.spinState251().digits;}
    void changed251(Part251& p) override {
        if(&p!=&part) return;
        if(p.typing){signal_changed();return;}
        auto token=life251();
        double value=p.spinState251().number;
        TriState parsed=parse_text(p.text,&value);
        if(token.expired()) return;
        if(parsed==TRISTATE_INDET) {
            auto& locale=Application::GetSettings().GetLocaleDataWrapper();
            auto decimal=locale.getNumDecimalSep(), group=locale.getNumThousandSep();
            sal_Int32 end=0;
            rtl_math_ConversionStatus status;
            value=rtl::math::stringToDouble(p.text,decimal.isEmpty()?'.':decimal[0],group.isEmpty()?0:group[0],&status,&end);
            if(status!=rtl_math_ConversionStatus_Ok || !end || end!=p.text.getLength() || !std::isfinite(value)) value=p.spinState251().number;
        } else if(parsed==TRISTATE_FALSE) value=p.spinState251().number;
        auto before=p.spinState251().number;
        set_floating_point_value(p.step251(value,p.spinState251().delta,p.spinState251().low,p.spinState251().high));
        if(token.expired()) return;
        if(before!=p.spinState251().number) signal_value_changed();
        if(!token.expired() && !p.direction) signal_focus_out();
    }

    """)
else:
    body.append("""
    bool syncing=false;
    EntryFormatter* fmt=nullptr;
    std::unique_ptr<EntryFormatter> local;
    Formatter& GetFormatter() override {
        if(!fmt) {
            auto change=m_aChangeHdl;
            auto focus=m_aFocusOutHdl;
            m_aChangeHdl={};m_aFocusOutHdl={};
            double lower=part.spinState251().low,upper=part.spinState251().high,value=part.spinState251().number,increment=part.spinState251().delta;
            local=std::make_unique<EntryFormatter>(static_cast<FormattedSpinButton&>(*this));
            fmt->SetMinValue(lower);fmt->SetMaxValue(upper);
            fmt->SetSpinSize(increment);fmt->SetDecimalDigits(part.spinState251().digits);
            fmt->SetValue(value);
            fmt->connect_changed(change);fmt->connect_focus_out(focus);
        }
        return *fmt;
    }
    void SetFormatter(EntryFormatter* f) override {
        fmt=f;
        }
    void connect_changed(const Link<Entry&,void>& link) override {
        if(fmt) fmt->connect_changed(link);
        else Entry::connect_changed(link);
    }
    void connect_focus_out(const Link<Widget&,void>& link) override {
        if(fmt) fmt->connect_focus_out(link);
        else Widget::connect_focus_out(link);
    }
    void sync_range_from_formatter() override {
        if(fmt){part.spinState251().low=fmt->GetMinValue();part.spinState251().high=fmt->GetMaxValue();}
    }
    void sync_increments_from_formatter() override {if(fmt) part.spinState251().delta=fmt->GetSpinSize();}
    void sync_value_from_formatter() override {
        if(!fmt || syncing) return;
        syncing=true;
        disable_notify_events();
        part.spinState251().number=fmt->GetValue();
        enable_notify_events();
        syncing=false;
    }
    void changed251(Part251& p) override {
        if(&p!=&part) return;
        if(p.typing){signal_changed();return;}
        if(!p.direction){signal_focus_out();return;}
        auto token=life251();
        auto& f=GetFormatter();
        f.Commit();
        if(token.expired()) return;
        double before=f.GetValue();
        f.SetValue(p.step251(before,f.GetSpinSize(),f.GetMinValue(),f.GetMaxValue()));
        if(!token.expired() && f.GetValue()!=before) signal_value_changed();
    }

    """)
