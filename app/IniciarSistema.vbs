Dim WinScriptHost, shell, exec, output

Set shell = CreateObject("WScript.Shell")

Set exec = shell.Exec("cmd /c netstat -ano | findstr :8000")
output = exec.StdOut.ReadAll()

If InStr(output, ":8000") > 0 Then
    MsgBox "El sistema de facturación ya se encuentra en ejecución en el puerto 8000.", vbInformation, "Sistema Activo"
    WScript.Quit
End If

Set WinScriptHost = CreateObject("WScript.Shell")
WinScriptHost.CurrentDirectory = "C:\Users\User\Desktop\APPS\base_facturacion\app"
WinScriptHost.Run "waitress-serve --host=192.168.1.153 --port=8000 config.wsgi:application", 0, False



Set WinScriptHost = Nothing
Set shell = Nothing