Attribute VB_Name = "OzelOzellikYaz"
' Açık tüm belgelere aynı özel özelliği yazar (örn. Proje, Çizen, Revizyon).
' Çalışınca özellik adı ve değeri sorulur; değer boş bırakılırsa işlem iptal edilir.
Option Explicit

Sub main()
    Dim swApp As SldWorks.SldWorks
    Set swApp = Application.SldWorks

    Dim ad As String, deger As String
    ad = InputBox("Yazılacak özel özelliğin adı (örn. Proje):", "Özel özellik yaz")
    If Len(Trim(ad)) = 0 Then Exit Sub
    deger = InputBox("'" & ad & "' özelliği için değer:", "Özel özellik yaz")
    If Len(deger) = 0 Then Exit Sub

    Dim m As SldWorks.ModelDoc2, sayi As Long
    Set m = swApp.GetFirstDocument
    Do While Not m Is Nothing
        If Len(m.GetPathName) > 0 Then
            m.Extension.CustomPropertyManager("").Add3 ad, swCustomInfoText, deger, swCustomPropertyReplaceValue
            sayi = sayi + 1
        End If
        Set m = m.GetNext
    Loop
    MsgBox sayi & " belgeye '" & ad & "' = '" & deger & "' yazıldı. Kaydetmeyi unutmayın.", vbInformation, "Özel özellik yaz"
End Sub
