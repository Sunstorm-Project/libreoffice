// Link the same source as two separate DSOs and a driver. Each frame must
// resume unwinding after destroying its guard, including after a rethrow.
struct Guard {
    int& trace;
    int digit;
    ~Guard() { trace = trace * 10 + digit; }
};
extern "C" void inner251(int&);
extern "C" void outer251(int&);
#if defined(INNER251)
void inner251(int& trace)
{
    Guard guard{trace, 1};
    throw 42;
}
#elif defined(OUTER251)
void outer251(int& trace)
{
    Guard guard{trace, 3};
    try { inner251(trace); }
    catch (int) {
        Guard cleanup{trace, 2};
        throw;
    }
}
#else
int main()
{
    for (int i = 0; i < 2; ++i) {
        int trace = 0;
        try { outer251(trace); return 1; }
        catch (int value) {
            if (value != 42 || trace != 123) return 2;
        }
        catch (...) { return 3; }
    }
    return 0;
}
#endif
