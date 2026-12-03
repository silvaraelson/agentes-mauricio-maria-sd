' Inicia o painel na bandeja ao ligar o computador, sem abrir a janela dele.
Set fso = CreateObject("Scripting.FileSystemObject")
pasta = fso.GetParentFolderName(WScript.ScriptFullName)
CreateObject("WScript.Shell").Run "powershell.exe -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File """ & pasta & "\painel.ps1""", 0, False
