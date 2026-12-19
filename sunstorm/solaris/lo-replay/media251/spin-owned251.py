# Included by owned251.py inside each numeric entry adapter.
body.append("""
bool supported251() const override {return !m_aInsertTextHdl.IsSet() && !m_aActivateHdl.IsSet();}
Part251* spin251() override {return &part;}
""")
if k=='SpinButton':
    body.append("""
    sal_Int64 scaled(double v) const {return std::llround(v*Power10(get_digits()));}
    double unscaled(sal_Int64 v) const {return double(v)/Power10(get_digits());}
    void render251() {
        auto txt=format_floating_point_value(part.number);
        part.text=txt?*txt:Application::GetSettings().GetLocaleDataWrapper().getNum(scaled(part.number),part.digits,false,true);
        part.dirtyText=true;
    }
    void set_floating_point_value(double v) override {
        part.number=std::clamp(v,part.low,part.high);render251();
    }
    double get_floating_point_value() const override {return part.number;}
    void set_floating_point_range(double a,double b) override {
        part.low=a;part.high=std::max(a,b);set_floating_point_value(part.number);
    }
    void get_floating_point_range(double& a,double& b) const override {
        a=part.low;b=part.high;
    }
    void set_floating_point_increments(double a,double b) override {
        part.delta=a;part.jump=b;
    }
    void get_floating_point_increments(double& a,double& b) const override {
        a=part.delta;b=part.jump;
    }
    void set_digits(unsigned int n) override {
        if(n>9){fail251(model->file,part.id,__func__);return;}
        part.digits=n;render251();
    }
    unsigned int get_digits() const override {return part.digits;}
    void changed251(Part251& p) override {
        if(&p!=&part) return;
        if(p.typing){signal_changed();return;}
        double value=p.number;
        TriState parsed=parse_text(p.text,&value);
        if(parsed==TRISTATE_INDET) {
            auto& locale=Application::GetSettings().GetLocaleDataWrapper();
            auto decimal=locale.getNumDecimalSep(), group=locale.getNumThousandSep();
            sal_Int32 end=0;
            rtl_math_ConversionStatus status;
            value=rtl::math::stringToDouble(p.text,decimal.isEmpty()?'.':decimal[0],group.isEmpty()?0:group[0],&status,&end);
            if(status!=rtl_math_ConversionStatus_Ok || !end || end!=p.text.getLength() || !std::isfinite(value)) value=p.number;
        } else if(parsed==TRISTATE_FALSE) value=p.number;
        auto before=p.number;
        set_floating_point_value(p.step251(value,p.delta,p.low,p.high));
        if(before!=p.number) signal_value_changed();
        if(!p.direction) signal_focus_out();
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
            double lower=part.low,upper=part.high,value=part.number,increment=part.delta;
            local=std::make_unique<EntryFormatter>(static_cast<FormattedSpinButton&>(*this));
            fmt->SetMinValue(lower);fmt->SetMaxValue(upper);
            fmt->SetSpinSize(increment);fmt->SetDecimalDigits(part.digits);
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
        if(fmt){part.low=fmt->GetMinValue();part.high=fmt->GetMaxValue();}
    }
    void sync_increments_from_formatter() override {if(fmt) part.delta=fmt->GetSpinSize();}
    void sync_value_from_formatter() override {
        if(!fmt || syncing) return;
        syncing=true;
        disable_notify_events();
        part.number=fmt->GetValue();
        enable_notify_events();
        syncing=false;
    }
    void set_font_color(const Color& c) override {if(c!=COL_AUTO) fail251(model->file,part.id,__func__);}
    void changed251(Part251& p) override {
        if(&p!=&part) return;
        if(p.typing){signal_changed();return;}
        if(!p.direction){signal_focus_out();return;}
        auto& f=GetFormatter();
        f.Commit();f.SetValue(p.step251(f.GetValue(),f.GetSpinSize(),f.GetMinValue(),f.GetMaxValue()));signal_value_changed();
    }

    """)
