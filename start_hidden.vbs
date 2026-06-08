Dim oShell, sDir, sPython, sCmd

' Get the folder where this script lives
sDir = Left(WScript.ScriptFullName, InStrRev(WScript.ScriptFullName, "\") - 1)

sPython = sDir & "\venv\Scripts\pythonw.exe"
sCmd    = """" & sPython & """ """ & sDir & "\app.py"""

Set oShell = CreateObject("WScript.Shell")
oShell.CurrentDirectory = sDir

' Launch Flask with no window (0 = hidden, False = don't wait)
oShell.Run sCmd, 0, False

' Wait up to 8 seconds for Flask to be ready
Dim i, ready
ready = False
For i = 1 To 16
    WScript.Sleep 500
    On Error Resume Next
    Dim oHTTP
    Set oHTTP = CreateObject("MSXML2.XMLHTTP")
    oHTTP.Open "GET", "http://localhost:5000", False
    oHTTP.Send
    If oHTTP.Status = 200 Then
        ready = True
        Exit For
    End If
    On Error GoTo 0
Next

' Open browser
oShell.Run "http://localhost:5000"

If Not ready Then
    MsgBox "Track Splitter is starting — if the page doesn't load, wait a few seconds and refresh.", 64, "Track Splitter"
End If
