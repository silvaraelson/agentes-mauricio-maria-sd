' Inicia o Vigia da Troca de Titularidade escondido (Aelson, 28/11/2026). So le o MK.
Set fso = CreateObject("Scripting.FileSystemObject")
pasta = fso.GetParentFolderName(WScript.ScriptFullName)
Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = pasta
sh.Run "py -I -X utf8 vigia_titularidade.py rodar", 0, False
