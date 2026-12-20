Unicode true
Target amd64-unicode
!define MUI_ICON "assets\icons\JucaiBot.ico"
!define MUI_UNICON "assets\icons\JucaiBot.ico"
!include "MUI2.nsh"
!include "LogicLib.nsh"
Name "聚财Bot"
OutFile "publish\JucaiBot-Setup-x64.exe"
InstallDir "$LOCALAPPDATA\Programs\聚财Bot"
RequestExecutionLevel user
SetCompressor zlib
BrandingText "聚财Bot"
ShowInstDetails nevershow
ShowUninstDetails nevershow
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\JucaiBotDesktop"
!define MUI_ABORTWARNING
!define MUI_COMPONENTSPAGE_SMALLDESC
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\聚财Bot.exe"
!define MUI_FINISHPAGE_RUN_TEXT "启动聚财Bot"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"

Function .onInit
 SetShellVarContext current
 SetRegView 64
 StrCpy $INSTDIR "$LOCALAPPDATA\Programs\聚财Bot"
 IfFileExists "$INSTDIR\*.*" 0 done
 MessageBox MB_ICONSTOP|MB_OK "安装目录已有文件。请先退出聚财Bot，卸载旧程序并保留您的数据。" /SD IDOK
 SetErrorLevel 2
 Abort
 done:
FunctionEnd

Section "聚财Bot 主程序" Core
 SectionIn RO
 SetOutPath "$INSTDIR"
 File "release\聚财Bot\聚财Bot.exe"
 File "README.md"
 File "BitBrowser_API配置说明.md"
 SetOutPath "$INSTDIR\_internal"
 File /r "release\聚财Bot\_internal\*"
 SetOutPath "$INSTDIR"
 WriteUninstaller "$INSTDIR\卸载聚财Bot.exe"
 CreateShortCut "$SMPROGRAMS\聚财Bot.lnk" "$INSTDIR\聚财Bot.exe" "" "$INSTDIR\_internal\assets\icons\JucaiBot.ico" 0
 WriteRegStr HKCU "${KEY}" "DisplayName" "聚财Bot"
 WriteRegStr HKCU "${KEY}" "InstallLocation" "$INSTDIR"
 WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\聚财Bot.exe"
 WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\卸载聚财Bot.exe"'
 WriteRegDWORD HKCU "${KEY}" "NoModify" 1
 WriteRegDWORD HKCU "${KEY}" "NoRepair" 1
SectionEnd

Section "创建桌面快捷方式" Desktop
 CreateShortCut "$DESKTOP\聚财Bot.lnk" "$INSTDIR\聚财Bot.exe" "" "$INSTDIR\_internal\assets\icons\JucaiBot.ico" 0
 WriteRegDWORD HKCU "${KEY}" "DesktopShortcut" 1
SectionEnd
!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
 !insertmacro MUI_DESCRIPTION_TEXT ${Core} "安装至当前用户目录，添加开始菜单入口。BitBrowser 需另外安装。"
 !insertmacro MUI_DESCRIPTION_TEXT ${Desktop} "在当前用户的桌面上添加聚财Bot快捷方式。"
!insertmacro MUI_FUNCTION_DESCRIPTION_END

Section "Uninstall"
 SetShellVarContext current
 SetRegView 64
 ReadRegStr $0 HKCU "${KEY}" "InstallLocation"
 ${If} $0 != $INSTDIR
  Abort
 ${EndIf}
 ClearErrors
 Delete "$INSTDIR\聚财Bot.exe"
 IfErrors 0 closed
 MessageBox MB_ICONSTOP|MB_OK "请退出聚财Bot后再卸载。" /SD IDOK
 SetErrorLevel 3
 Abort
 closed:
 ReadRegDWORD $0 HKCU "${KEY}" "DesktopShortcut"
 ${If} $0 == 1
  Delete "$DESKTOP\聚财Bot.lnk"
 ${EndIf}
 Delete "$SMPROGRAMS\聚财Bot.lnk"
 !include "work\uninstall-files.nsh"
 Delete "$INSTDIR\README.md"
 Delete "$INSTDIR\BitBrowser_API配置说明.md"
 Delete "$INSTDIR\卸载聚财Bot.exe"
 DeleteRegKey HKCU "${KEY}"
 RMDir "$INSTDIR"
SectionEnd
