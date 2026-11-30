; Installer hooks for the Windows desktop app (bundle.windows.nsis.installerHooks).
;
; Until desktop-v0.8.1-4 the app installed as "Hephaestus". Under its new product name it would
; install beside that copy, so remove the old one first. Settings live under the unchanged
; identifier (io.odinzen.hephaestus) and carry over; the silent uninstall leaves them alone.
!macro NSIS_HOOK_PREINSTALL
  IfFileExists "$LOCALAPPDATA\Hephaestus\uninstall.exe" 0 heph_old_done
    ExecWait '"$LOCALAPPDATA\Hephaestus\uninstall.exe" /S _?=$LOCALAPPDATA\Hephaestus'
    Delete "$LOCALAPPDATA\Hephaestus\uninstall.exe"
    RMDir "$LOCALAPPDATA\Hephaestus"
  heph_old_done:
!macroend
