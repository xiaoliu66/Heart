Unicode true
!include "MUI2.nsh"
!include "x64.nsh"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\HeartWebView2"
!define MUI_ICON "static\heart.ico"
Name "心率记录器"
OutFile "dist-webview\heart-setup.exe"
InstallDir "$LOCALAPPDATA\Programs\Heart"
InstallDirRegKey HKCU "${KEY}" "InstallLocation"
RequestExecutionLevel user
SetCompressor /SOLID lzma
VIProductVersion "1.2.0.0"
VIAddVersionKey "ProductName" "Heart"
VIAddVersionKey "FileDescription" "心率记录器安装程序"
VIAddVersionKey "FileVersion" "1.2.0"
VIAddVersionKey "LegalCopyright" "xiaoliu66"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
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

Section "Heart"
  SetOutPath "$INSTDIR"
  File /r "dist-webview\heart\*"
  WriteUninstaller "$INSTDIR\Uninstall-Heart.exe"
  CreateShortcut "$DESKTOP\心率记录器.lnk" "$INSTDIR\heart.exe"
  WriteRegStr HKCU "${KEY}" "DisplayName" "心率记录器"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "1.2.0"
  WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\heart.exe"
  WriteRegStr HKCU "${KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Uninstall-Heart.exe"'
SectionEnd

Section "Uninstall"
  !include "dist-webview\uninstall.nsh"
  Delete "$DESKTOP\心率记录器.lnk"
  Delete "$INSTDIR\Uninstall-Heart.exe"
  DeleteRegKey HKCU "${KEY}"
  RMDir "$INSTDIR"
SectionEnd
