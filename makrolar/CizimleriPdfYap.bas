Attribute VB_Name = "CizimleriPdfYap"
' Açık tüm çizim belgelerini, kendi klasörlerinin altındaki "PDF" klasörüne <dosya>.pdf olarak kaydeder.
Option Explicit

Sub main()
    Dim swApp As SldWorks.SldWorks
    Set swApp = Application.SldWorks

    Dim m As SldWorks.ModelDoc2, sayi As Long, hatali As Long
    Set m = swApp.GetFirstDocument
    Do While Not m Is Nothing
        If m.GetType = swDocDRAWING And Len(m.GetPathName) > 0 Then
            Dim klasor As String, ad As String
            klasor = Left(m.GetPathName, InStrRev(m.GetPathName, "\")) & "PDF"
            If Dir(klasor, vbDirectory) = "" Then MkDir klasor
            ad = Mid(m.GetPathName, InStrRev(m.GetPathName, "\") + 1)
            ad = Left(ad, InStrRev(ad, ".") - 1)

            Dim hata As Long, uyari As Long
            If m.Extension.SaveAs3(klasor & "\" & ad & ".pdf", 0, swSaveAsOptions_Silent, Nothing, Nothing, hata, uyari) Then
                sayi = sayi + 1
            Else
                hatali = hatali + 1
            End If
        End If
        Set m = m.GetNext
    Loop
    MsgBox sayi & " çizim PDF'e aktarıldı, " & hatali & " hata.", vbInformation, "Çizimleri PDF yap"
End Sub
