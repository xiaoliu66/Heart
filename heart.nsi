Unicode true
!include "MUI2.nsh"
!include "x64.nsh"
!include "Win\COM.nsh"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\HeartWebView2"
!define MUI_ICON "static\heart.ico"
Name "heart"
OutFile "dist-webview\heart-setup.exe"
InstallDir "$LOCALAPPDATA\Programs\Heart"
InstallDirRegKey HKCU "${KEY}" "InstallLocation"
RequestExecutionLevel user
SetCompressor /SOLID lzma
VIProductVersion "1.2.0.0"
VIAddVersionKey "ProductName" "heart"
VIAddVersionKey "FileDescription" "heart 安装程序"
VIAddVersionKey "FileVersion" "1.2.0"
VIAddVersionKey "LegalCopyright" "xiaoliu66"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\heart.exe"
!define MUI_FINISHPAGE_RUN_TEXT "立即运行 heart"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_OK "需要 64 位 Windows。"
    Abort
  ${EndIf}
FunctionEnd

; Only remove a link if its target matches the registered installation.
!macro RemoveOwnedLink FILE DIR
  ${If} "${DIR}" != ""
  ${AndIf} ${FileExists} "${FILE}"
    !insertmacro ComHlpr_CreateInProcInstance ${CLSID_ShellLink} ${IID_IShellLink} r0 ""
    ${If} $0 P<> 0
      ${IUnknown::QueryInterface} $0 '("${IID_IPersistFile}",.r1)'
      ${If} $1 P<> 0
        ${IPersistFile::Load} $1 '("${FILE}",0).r2'
        ${If} $2 = 0
          ${IShellLink::GetPath} $0 '(.r3,${NSIS_MAX_STRLEN},0,0).r2'
        ${EndIf}
        ${IUnknown::Release} $1 ""
        ${If} $2 = 0
        ${AndIf} $3 == "${DIR}\heart.exe"
          Delete "${FILE}"
        ${EndIf}
      ${EndIf}
      ${IUnknown::Release} $0 ""
    ${EndIf}
  ${EndIf}
!macroend

Section "heart"
  SetOutPath "$INSTDIR"
  File /r "dist-webview\heart\*"
  WriteUninstaller "$INSTDIR\Uninstall-Heart.exe"
  ReadRegStr $4 HKCU "${KEY}" "InstallLocation"
  CreateShortcut "$DESKTOP\heart.lnk" "$INSTDIR\heart.exe"
  !insertmacro RemoveOwnedLink "$DESKTOP\心率记录器.lnk" "$4"
  WriteRegStr HKCU "${KEY}" "DisplayName" "heart"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "1.2.0"
  WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\heart.exe"
  WriteRegStr HKCU "${KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Uninstall-Heart.exe"'
SectionEnd

Section "Uninstall"
  !insertmacro RemoveOwnedLink "$DESKTOP\heart.lnk" "$INSTDIR"
  !include "dist-webview\uninstall.nsh"
  Delete "$INSTDIR\Uninstall-Heart.exe"
  DeleteRegKey HKCU "${KEY}"
  RMDir "$INSTDIR"
SectionEnd
