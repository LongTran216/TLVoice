Option Explicit
Dim shell, fso, root, exe, script, command, result, args, base
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
root = fso.GetParentFolderName(WScript.ScriptFullName)
exe = fso.BuildPath(root, ".venv\Scripts\pythonw.exe")
script = fso.BuildPath(root, "run_vnvoice.py")
If Not fso.FileExists(exe) Then
    MsgBox "Run INSTALL.bat first.", vbExclamation, "VNVoice"
    WScript.Quit 1
End If
shell.CurrentDirectory = root
shell.Environment("Process")("PYTHONUTF8") = "1"
shell.Environment("Process")("PATH") = fso.BuildPath(root, "tools\ffmpeg\bin") & ";" & shell.Environment("Process")("PATH")
args = ""
If WScript.Arguments.Count > 0 Then
    If WScript.Arguments(0) = "--safe-start" Then args = " --safe-start"
End If
command = Chr(34) & exe & Chr(34) & " " & Chr(34) & script & Chr(34) & args
On Error Resume Next
result = shell.Run(command, 0, True)
If Err.Number <> 0 Then
    MsgBox "Cannot launch VNVoice: " & Err.Description, vbCritical, "VNVoice"
    WScript.Quit 1
End If
On Error GoTo 0
If result <> 0 Then
    base = shell.Environment("Process")("VNVOICE_DATA_DIR")
    If base = "" Then base = shell.ExpandEnvironmentStrings("%LOCALAPPDATA%\VNVoice")
    MsgBox "VNVoice exited with code " & result & vbCrLf & "Logs: " & base & "\logs" & vbCrLf & "Fallback: %TEMP%\VNVoice-logs" & vbCrLf & "Try START_SAFE.vbs or RUN.bat for diagnostics.", vbCritical, "VNVoice"
End If
WScript.Quit result
