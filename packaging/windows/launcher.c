#include <windows.h>
#include <wchar.h>
/* JJCPDFEditor.exe: inicia pythonw.exe con la aplicacion y los mismos argumentos */
int WINAPI wWinMain(HINSTANCE h, HINSTANCE p, PWSTR args, int show) {
    static wchar_t dir[MAX_PATH], cmd[32768];
    STARTUPINFOW si = { sizeof(si) };
    PROCESS_INFORMATION pi;
    GetModuleFileNameW(NULL, dir, MAX_PATH);
    *wcsrchr(dir, L'\\') = 0;
    _snwprintf(cmd, 32767, L"\"%ls\\python\\pythonw.exe\" -I \"%ls\\app\\main.py\" %ls", dir, dir, args);
    if (!CreateProcessW(NULL, cmd, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi)) {
        MessageBoxW(NULL, L"No se pudo iniciar JJC PDF EDITOR. Reinstale el programa.", L"JJC PDF EDITOR", MB_ICONERROR);
        return 1;
    }
    AllowSetForegroundWindow(pi.dwProcessId);
    CloseHandle(pi.hThread); CloseHandle(pi.hProcess);
    return 0;
}
