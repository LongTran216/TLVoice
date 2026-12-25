Option Explicit
Dim shell, fso, root, launcher
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
root = fso.GetParentFolderName(WScript.ScriptFullName)
launcher = fso.BuildPath(root, "START_VNVOICE.vbs")
shell.Run "wscript.exe " & Chr(34) & launcher & Chr(34) & " --safe-start", 0, False
