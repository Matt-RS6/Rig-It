// Rig It: when the game goes down, crash.txt says where. The numbers are offsets into the module, rigit.map of the build has the names to them
#include "CrashLog.h"
#ifdef _WIN32
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <exception>

static wchar_t s_path[1024] = L"";
static volatile LONG s_done = 0;

// no memory is asked for in here: it may be just that what broke
static void Write(HANDLE f, char const* line) { DWORD n = 0; WriteFile(f, line, (DWORD)std::strlen(line), &n, nullptr); }
static void Place(HANDLE f, DWORD64 at)
{
    HMODULE m = nullptr; char name[MAX_PATH] = "?", line[MAX_PATH + 64];
    if (GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)at, &m)) GetModuleFileNameA(m, name, MAX_PATH - 1);
    char const* tail = std::strrchr(name, '\\'); std::snprintf(line, sizeof line, "  %s +0x%llx\r\n", tail ? tail + 1 : name, (unsigned long long)(at - (DWORD64)m)); Write(f, line);
}
static void Tell(char const* what, unsigned long code, CONTEXT c, void const* touched)
{
    if (InterlockedExchange(&s_done, 1) != 0 || !s_path[0]) return;
    HANDLE f = CreateFileW(s_path, GENERIC_WRITE, FILE_SHARE_READ, nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr); if (f == INVALID_HANDLE_VALUE) return;
    SYSTEMTIME t; GetLocalTime(&t); char line[256]; std::snprintf(line, sizeof line, "%s 0x%08lx, thread %lu, %04d-%02d-%02d %02d:%02d:%02d, touched %p\r\n", what, code, GetCurrentThreadId(), t.wYear, t.wMonth, t.wDay, t.wHour, t.wMinute, t.wSecond, touched); Write(f, line);
    for (int i = 0; i < 48 && c.Rip; i++)
    {
        Place(f, c.Rip); DWORD64 base = 0; PRUNTIME_FUNCTION fn = RtlLookupFunctionEntry(c.Rip, &base, nullptr);
        if (fn) { void* data = nullptr; DWORD64 frame = 0; RtlVirtualUnwind(UNW_FLAG_NHANDLER, base, c.Rip, fn, &c, &data, &frame, nullptr); }
        else { DWORD64 back = 0; SIZE_T got = 0; if (!ReadProcessMemory(GetCurrentProcess(), (void*)c.Rsp, &back, sizeof back, &got) || got != sizeof back) break; c.Rip = back; c.Rsp += 8; }
    }
    CloseHandle(f);
}
static LONG WINAPI OnCrash(EXCEPTION_POINTERS* e)
{
    EXCEPTION_RECORD const* r = e->ExceptionRecord; Tell("crash", r->ExceptionCode, *e->ContextRecord, r->ExceptionCode == EXCEPTION_ACCESS_VIOLATION && r->NumberParameters > 1 ? (void const*)r->ExceptionInformation[1] : nullptr);
    return EXCEPTION_CONTINUE_SEARCH;
}
static void Here(char const* what) { CONTEXT c; RtlCaptureContext(&c); Tell(what, 0, c, nullptr); }
static void OnAbort(int) { Here("abort"); }
static void OnPure() { Here("pure call"); std::abort(); }

void RoR::SetUpCrashLog(std::string const& path)
{
    if (!MultiByteToWideChar(CP_UTF8, 0, path.c_str(), -1, s_path, 1024)) s_path[0] = 0;
    SetUnhandledExceptionFilter(OnCrash); std::signal(SIGABRT, OnAbort); _set_purecall_handler(OnPure);
}
void RoR::NoteCrash(std::string const& what)
{
    if (InterlockedExchange(&s_done, 1) != 0 || !s_path[0]) return; HANDLE f = CreateFileW(s_path, GENERIC_WRITE, FILE_SHARE_READ, nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr); if (f == INVALID_HANDLE_VALUE) return;
    SYSTEMTIME t; GetLocalTime(&t); char line[64]; std::snprintf(line, sizeof line, "error, %04d-%02d-%02d %02d:%02d:%02d\r\n", t.wYear, t.wMonth, t.wDay, t.wHour, t.wMinute, t.wSecond); Write(f, line); Write(f, what.c_str()); Write(f, "\r\n"); CloseHandle(f);
}
#else
void RoR::SetUpCrashLog(std::string const&) {}
void RoR::NoteCrash(std::string const&) {}
#endif
