Unicode true
!include "MUI2.nsh"
!include "x64.nsh"
!define APP "JJC PDF EDITOR"
!define EXE "$INSTDIR\JJCPDFEditor.exe"
!define UNKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\JJCPDFEditor"
Name "${APP}"
OutFile "${SALIDA}"
InstallDir "$PROGRAMFILES64\JJC PDF Editor"
RequestExecutionLevel admin
SetCompressor /SOLID lzma
!define MUI_ICON "${FUENTE}/app/jjcpdf/icon.ico"
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_FUNCTION AbrirPrograma
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Spanish"

Function AbrirPrograma
  ; vía explorer: así el programa no arranca con permisos de administrador
  Exec '"$WINDIR\explorer.exe" "$INSTDIR\JJCPDFEditor.exe"'
FunctionEnd

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "Se necesita Windows 10/11 de 64 bits."
    Abort
  ${EndIf}
  SetRegView 64
FunctionEnd

Section
  SetShellVarContext all
  SetOutPath "$INSTDIR"
  File /r "${FUENTE}/*"
  WriteUninstaller "$INSTDIR\desinstalar.exe"
  CreateShortcut "$SMPROGRAMS\${APP}.lnk" "${EXE}"
  CreateShortcut "$DESKTOP\${APP}.lnk" "${EXE}"

  ; tipo de archivo y registro como lector de PDF
  WriteRegStr HKLM "Software\Classes\JJCPDFEditor.Document" "" "Documento PDF"
  WriteRegStr HKLM "Software\Classes\JJCPDFEditor.Document\DefaultIcon" "" "${EXE},0"
  WriteRegStr HKLM "Software\Classes\JJCPDFEditor.Document\shell\open\command" "" '"${EXE}" "%1"'
  WriteRegStr HKLM "Software\Classes\.pdf\OpenWithProgids" "JJCPDFEditor.Document" ""
  WriteRegStr HKLM "Software\JJC PDF Editor\Capabilities" "ApplicationName" "${APP}"
  WriteRegStr HKLM "Software\JJC PDF Editor\Capabilities" "ApplicationDescription" "Lector y editor de PDF"
  WriteRegStr HKLM "Software\JJC PDF Editor\Capabilities\FileAssociations" ".pdf" "JJCPDFEditor.Document"
  WriteRegStr HKLM "Software\RegisteredApplications" "${APP}" "Software\JJC PDF Editor\Capabilities"

  ; clic derecho sobre uno o varios PDF
  !define VERBO "Software\Classes\SystemFileAssociations\.pdf\shell\JJCCombinar"
  WriteRegStr HKLM "${VERBO}" "MUIVerb" "Combinar con ${APP}"
  WriteRegStr HKLM "${VERBO}" "Icon" "${EXE}"
  WriteRegStr HKLM "${VERBO}" "MultiSelectModel" "Player"
  WriteRegStr HKLM "${VERBO}\command" "" '"${EXE}" --combine "%1"'

  WriteRegStr HKLM "${UNKEY}" "DisplayName" "${APP}"
  WriteRegStr HKLM "${UNKEY}" "DisplayVersion" "0.1.0"
  WriteRegStr HKLM "${UNKEY}" "Publisher" "Juan Jose Chaparro"
  WriteRegStr HKLM "${UNKEY}" "DisplayIcon" "${EXE}"
  WriteRegStr HKLM "${UNKEY}" "UninstallString" '"$INSTDIR\desinstalar.exe"'

  SetShellVarContext current
  CreateShortcut "$SENDTO\Combinar con ${APP}.lnk" "${EXE}" "--combine"
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
SectionEnd

Section "Uninstall"
  SetRegView 64
  SetShellVarContext current
  Delete "$SENDTO\Combinar con ${APP}.lnk"
  SetShellVarContext all
  Delete "$SMPROGRAMS\${APP}.lnk"
  Delete "$DESKTOP\${APP}.lnk"
  DeleteRegKey HKLM "Software\Classes\JJCPDFEditor.Document"
  DeleteRegValue HKLM "Software\Classes\.pdf\OpenWithProgids" "JJCPDFEditor.Document"
  DeleteRegKey HKLM "Software\Classes\SystemFileAssociations\.pdf\shell\JJCCombinar"
  DeleteRegValue HKLM "Software\RegisteredApplications" "${APP}"
  DeleteRegKey HKLM "Software\JJC PDF Editor"
  DeleteRegKey HKLM "${UNKEY}"
  ; solo se borra lo que instaló el programa, no la carpeta elegida completa
  RMDir /r "$INSTDIR\app"
  RMDir /r "$INSTDIR\python"
  Delete "$INSTDIR\JJCPDFEditor.exe"
  Delete "$INSTDIR\desinstalar.exe"
  RMDir "$INSTDIR"
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
SectionEnd
