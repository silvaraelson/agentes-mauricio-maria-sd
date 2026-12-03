' Roda um script PowerShell SEM abrir janela (as tarefas agendadas piscavam o console). Rebeca, 26/11/2026.
' Uso: wscript.exe oculto.vbs "C:\caminho\script.ps1" [argumentos...]   (27/11/2026: repassa os argumentos depois do script)
Set sh = CreateObject("WScript.Shell")
pw = sh.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Microsoft\WindowsApps\pwsh.exe"
extra = ""
For i = 1 To WScript.Arguments.Count - 1
  extra = extra & " """ & WScript.Arguments(i) & """"
Next
sh.Run """" & pw & """ -NoProfile -NonInteractive -File """ & WScript.Arguments(0) & """" & extra, 0, True
