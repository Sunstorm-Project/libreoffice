    // Modules live until this helper is destroyed. Borrow their addresses,
    // the immutable locale table names and the checked getter literals.
    struct Symbol251 {
        osl::Module* module;
        const char* locale;
        const char* function;
        oslGenericFunction address;
    };
    Symbol251 symbols251[32]{};

    oslGenericFunction resolve251(const LocaleDataLookupTableItem& item, const char* function,
                                  std::unique_lock<std::mutex>& lock)
    {
        auto* module = item.module;
        const char* locale = item.localeName;
        std::string_view key(function);
        // Distinct slots for the 19 checked private getter names.
        auto& slot = symbols251[(key.size() * 21 + key[6] + key.back()) & 31];
        if (slot.module == module && slot.locale == locale && slot.function == function)
            return slot.address;

        lock.unlock();
        OString name = OString::Concat(function) + "_" + locale;
        auto address = module->getFunctionSymbol(name.getStr());
        if (address)
        {
            lock.lock();
            slot = {module, locale, function, address};
        }
        return address;
    }

public:
    oslGenericFunction cached251(const LocaleDataLookupTableItem& item, const char* function)
    {
        std::unique_lock guard(maMutex);
        return resolve251(item, function, guard);
    }
