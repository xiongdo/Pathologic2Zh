#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
#include <string>

namespace
{
    using GetProcAddressFn = FARPROC (WINAPI *)(HMODULE, LPCSTR);
    using MonoJitInitVersionFn = void* (__cdecl *)(const char*, const char*);
    using MonoDomainAssemblyOpenFn = void* (__cdecl *)(void*, const char*);
    using MonoAssemblyGetImageFn = void* (__cdecl *)(void*);
    using MonoMethodDescNewFn = void* (__cdecl *)(const char*, int);
    using MonoMethodDescSearchInImageFn = void* (__cdecl *)(void*, void*);
    using MonoMethodDescFreeFn = void (__cdecl *)(void*);
    using MonoRuntimeInvokeFn = void* (__cdecl *)(void*, void*, void**, void**);
    using MonoThreadCurrentFn = void* (__cdecl *)();
    using MonoThreadSetMainFn = void (__cdecl *)(void*);
    using MonoObjectToStringFn = void* (__cdecl *)(void*, void**);
    using MonoStringToUtf8Fn = char* (__cdecl *)(void*);
    using MonoFreeFn = void (__cdecl *)(void*);
    using MonoSetAssembliesPathFn = void (__cdecl *)(const char*);

    GetProcAddressFn g_realGetProcAddress = nullptr;
    HMODULE g_monoModule = nullptr;
    void* g_realMonoJitInitVersion = nullptr;
    bool g_bootstrapped = false;

    wchar_t g_gameRoot[MAX_PATH] = {};
    wchar_t g_logPath[MAX_PATH] = {};
    bool g_logReady = false;

    void initPaths()
    {
        wchar_t exePath[MAX_PATH] = {};
        DWORD length = GetModuleFileNameW(nullptr, exePath, MAX_PATH);
        if (length == 0 || length >= MAX_PATH)
            return;

        wchar_t* slash = wcsrchr(exePath, L'\\');
        if (slash == nullptr)
            return;
        *slash = L'\0';

        wcscpy_s(g_gameRoot, exePath);
        wcscpy_s(g_logPath, g_gameRoot);
        wcscat_s(g_logPath, L"\\pathologic2zh_loader_native.log");
        SetCurrentDirectoryW(g_gameRoot);
        g_logReady = true;
    }

    void logMessage(const char* format, ...)
    {
        if (!g_logReady)
            return;

        char message[1024] = {};
        va_list args;
        va_start(args, format);
        vsnprintf_s(message, sizeof(message), _TRUNCATE, format, args);
        va_end(args);

        SYSTEMTIME time;
        GetLocalTime(&time);

        char line[1536] = {};
        _snprintf_s(line, sizeof(line), _TRUNCATE,
                    "[%04u-%02u-%02u %02u:%02u:%02u] %s\r\n",
                    time.wYear, time.wMonth, time.wDay,
                    time.wHour, time.wMinute, time.wSecond, message);
        line[sizeof(line) - 1] = '\0';

        HANDLE file = CreateFileW(g_logPath, FILE_APPEND_DATA,
                                  FILE_SHARE_READ | FILE_SHARE_WRITE, nullptr,
                                  OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
        if (file == INVALID_HANDLE_VALUE)
            return;

        DWORD written = 0;
        WriteFile(file, line, static_cast<DWORD>(strlen(line)), &written, nullptr);
        CloseHandle(file);
    }

    std::string toUtf8(const std::wstring& value)
    {
        if (value.empty())
            return std::string();

        int length = WideCharToMultiByte(CP_UTF8, 0, value.c_str(), -1, nullptr, 0, nullptr, nullptr);
        if (length <= 0)
            return std::string();

        std::string result(static_cast<size_t>(length - 1), '\0');
        WideCharToMultiByte(CP_UTF8, 0, value.c_str(), -1, result.empty() ? nullptr : &result[0], length, nullptr, nullptr);
        return result;
    }

    int patchGetProcAddressImports(HMODULE module, FARPROC replacement)
    {
        if (module == nullptr)
            return 0;

        BYTE* base = reinterpret_cast<BYTE*>(module);
        IMAGE_DOS_HEADER* dos = reinterpret_cast<IMAGE_DOS_HEADER*>(base);
        if (dos->e_magic != IMAGE_DOS_SIGNATURE)
            return 0;

        IMAGE_NT_HEADERS* nt = reinterpret_cast<IMAGE_NT_HEADERS*>(base + dos->e_lfanew);
        if (nt->Signature != IMAGE_NT_SIGNATURE)
            return 0;

        IMAGE_DATA_DIRECTORY directory =
            nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT];
        if (directory.VirtualAddress == 0 || directory.Size == 0)
            return 0;

        IMAGE_IMPORT_DESCRIPTOR* import =
            reinterpret_cast<IMAGE_IMPORT_DESCRIPTOR*>(base + directory.VirtualAddress);

        int patched = 0;
        for (; import->Name != 0; ++import)
        {
            if (import->OriginalFirstThunk == 0)
                continue;

            IMAGE_THUNK_DATA* names =
                reinterpret_cast<IMAGE_THUNK_DATA*>(base + import->OriginalFirstThunk);
            IMAGE_THUNK_DATA* thunks =
                reinterpret_cast<IMAGE_THUNK_DATA*>(base + import->FirstThunk);

            for (; names->u1.AddressOfData != 0; ++names, ++thunks)
            {
                if (IMAGE_SNAP_BY_ORDINAL(names->u1.Ordinal))
                    continue;

                IMAGE_IMPORT_BY_NAME* name =
                    reinterpret_cast<IMAGE_IMPORT_BY_NAME*>(base + names->u1.AddressOfData);
                if (strcmp(reinterpret_cast<const char*>(name->Name), "GetProcAddress") != 0)
                    continue;

                DWORD oldProtect = 0;
                if (!VirtualProtect(&thunks->u1.Function, sizeof(void*),
                                    PAGE_READWRITE, &oldProtect))
                    continue;

                thunks->u1.Function = reinterpret_cast<ULONG_PTR>(replacement);
                VirtualProtect(&thunks->u1.Function, sizeof(void*), oldProtect, &oldProtect);
                ++patched;
            }
        }

        return patched;
    }

    void* resolveMono(const char* name)
    {
        if (g_realGetProcAddress == nullptr || g_monoModule == nullptr)
            return nullptr;
        return reinterpret_cast<void*>(g_realGetProcAddress(g_monoModule, name));
    }

    void bootstrapMono(void* domain)
    {
        if (g_bootstrapped || domain == nullptr)
            return;
        g_bootstrapped = true;

        auto threadCurrent = reinterpret_cast<MonoThreadCurrentFn>(resolveMono("mono_thread_current"));
        auto threadSetMain = reinterpret_cast<MonoThreadSetMainFn>(resolveMono("mono_thread_set_main"));
        if (threadCurrent != nullptr && threadSetMain != nullptr)
            threadSetMain(threadCurrent());

        auto setAssembliesPath = reinterpret_cast<MonoSetAssembliesPathFn>(resolveMono("mono_set_assemblies_path"));
        std::wstring managedFolder = std::wstring(g_gameRoot) + L"\\Pathologic_Data\\Managed";
        if (setAssembliesPath != nullptr)
        {
            std::string managedFolderUtf8 = toUtf8(managedFolder);
            setAssembliesPath(managedFolderUtf8.c_str());
        }

        auto domainAssemblyOpen =
            reinterpret_cast<MonoDomainAssemblyOpenFn>(resolveMono("mono_domain_assembly_open"));
        auto assemblyGetImage =
            reinterpret_cast<MonoAssemblyGetImageFn>(resolveMono("mono_assembly_get_image"));
        auto methodDescNew =
            reinterpret_cast<MonoMethodDescNewFn>(resolveMono("mono_method_desc_new"));
        auto methodDescSearch =
            reinterpret_cast<MonoMethodDescSearchInImageFn>(resolveMono("mono_method_desc_search_in_image"));
        auto methodDescFree =
            reinterpret_cast<MonoMethodDescFreeFn>(resolveMono("mono_method_desc_free"));
        auto runtimeInvoke =
            reinterpret_cast<MonoRuntimeInvokeFn>(resolveMono("mono_runtime_invoke"));
        auto objectToString =
            reinterpret_cast<MonoObjectToStringFn>(resolveMono("mono_object_to_string"));
        auto stringToUtf8 =
            reinterpret_cast<MonoStringToUtf8Fn>(resolveMono("mono_string_to_utf8"));
        auto monoFree = reinterpret_cast<MonoFreeFn>(resolveMono("mono_free"));

        if (domainAssemblyOpen == nullptr || assemblyGetImage == nullptr ||
            methodDescNew == nullptr || methodDescSearch == nullptr ||
            runtimeInvoke == nullptr)
        {
            logMessage("bootstrap failed: required mono exports are missing");
            return;
        }

        std::wstring pluginPath =
            std::wstring(g_gameRoot) + L"\\Pathologic_Data\\Managed\\Pathologic2Zh.Plugin.dll";
        std::string pluginPathUtf8 = toUtf8(pluginPath);
        logMessage("opening managed assembly: %s", pluginPathUtf8.c_str());

        void* assembly = domainAssemblyOpen(domain, pluginPathUtf8.c_str());
        if (assembly == nullptr)
        {
            logMessage("mono_domain_assembly_open returned null");
            return;
        }

        void* image = assemblyGetImage(assembly);
        if (image == nullptr)
        {
            logMessage("mono_assembly_get_image returned null");
            return;
        }

        void* descriptor = methodDescNew("Pathologic2Zh.Entrypoint:Start", 1);
        if (descriptor == nullptr)
        {
            logMessage("mono_method_desc_new returned null");
            return;
        }

        void* method = methodDescSearch(descriptor, image);
        if (methodDescFree != nullptr)
            methodDescFree(descriptor);

        if (method == nullptr)
        {
            logMessage("managed entry point not found: Pathologic2Zh.Entrypoint:Start");
            return;
        }

        void* exception = nullptr;
        runtimeInvoke(method, nullptr, nullptr, &exception);
        if (exception != nullptr)
        {
            logMessage("managed entry point threw an exception");
            if (objectToString != nullptr && stringToUtf8 != nullptr)
            {
                void* ignored = nullptr;
                void* text = objectToString(exception, &ignored);
                if (text != nullptr)
                {
                    char* utf8 = stringToUtf8(text);
                    if (utf8 != nullptr)
                    {
                        logMessage("exception: %s", utf8);
                        if (monoFree != nullptr)
                            monoFree(utf8);
                    }
                }
            }
            return;
        }

        logMessage("managed entry point completed");
    }

    void* __cdecl hookMonoJitInitVersion(const char* rootDomainName, const char* runtimeVersion)
    {
        if (g_realMonoJitInitVersion == nullptr)
        {
            g_realMonoJitInitVersion = resolveMono("mono_jit_init_version");
        }

        if (g_realMonoJitInitVersion == nullptr)
        {
            logMessage("failed to resolve real mono_jit_init_version");
            return nullptr;
        }

        auto realInit = reinterpret_cast<MonoJitInitVersionFn>(g_realMonoJitInitVersion);
        void* domain = realInit(rootDomainName, runtimeVersion);
        logMessage("mono_jit_init_version returned domain=%p", domain);

        if (domain != nullptr)
            bootstrapMono(domain);

        return domain;
    }

    FARPROC WINAPI hookGetProcAddress(HMODULE module, LPCSTR procedureName)
    {
        if (procedureName != nullptr &&
            (reinterpret_cast<uintptr_t>(procedureName) >> 16) != 0 &&
            strcmp(procedureName, "mono_jit_init_version") == 0)
        {
            g_monoModule = module;
            logMessage("intercepted GetProcAddress(mono_jit_init_version), module=%p", module);
            return reinterpret_cast<FARPROC>(hookMonoJitInitVersion);
        }

        return g_realGetProcAddress(module, procedureName);
    }
}

BOOL APIENTRY DllMain(HMODULE module, DWORD reason, LPVOID reserved)
{
    UNREFERENCED_PARAMETER(reserved);

    if (reason == DLL_PROCESS_ATTACH)
    {
        DisableThreadLibraryCalls(module);
        initPaths();
        logMessage("winhttp proxy loaded");

        g_realGetProcAddress = reinterpret_cast<GetProcAddressFn>(
            GetProcAddress(GetModuleHandleW(L"kernel32.dll"), "GetProcAddress"));
        if (g_realGetProcAddress == nullptr)
        {
            logMessage("failed to resolve real GetProcAddress");
            return TRUE;
        }

        HMODULE unityPlayer = GetModuleHandleW(L"UnityPlayer.dll");
        int unityPatched = patchGetProcAddressImports(unityPlayer,
                                                       reinterpret_cast<FARPROC>(hookGetProcAddress));
        int exePatched = patchGetProcAddressImports(GetModuleHandleW(nullptr),
                                                     reinterpret_cast<FARPROC>(hookGetProcAddress));
        logMessage("GetProcAddress hooks installed: UnityPlayer=%d, exe=%d",
                   unityPatched, exePatched);
    }

    return TRUE;
}
