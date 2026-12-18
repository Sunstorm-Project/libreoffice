#pragma once
#include <cstdio>
#include <cstdlib>
#include <comphelper/lok.hxx>
namespace {
bool deferSignatures251() {
    static const bool enabled=std::getenv("SST251_FORMULA_DEMAND")!=nullptr;
    return enabled && !comphelper::LibreOfficeKit::isActive();
}
bool traceSignatures251() {
    static const bool enabled=std::getenv("SST251_FORMULA_TRACE")!=nullptr;
    return enabled;
}
}
