' Recuperacao: devolve todas as janelas ocultas, mesmo com o painel fechado.
Set fso = CreateObject("Scripting.FileSystemObject")
pasta = fso.GetParentFolderName(WScript.ScriptFullName)
CreateObject("WScript.Shell").Run "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File """ & pasta & "\painel.ps1"" -Cmd mostrartudo", 0, False
