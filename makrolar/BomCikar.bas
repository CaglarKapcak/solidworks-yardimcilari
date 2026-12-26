Attribute VB_Name = "BomCikar"
' Aktif montajın üst seviye bileşenlerinden BOM'u CSV olarak yazar (Dosya; Açıklama; Malzeme; Revizyon; Miktar).
' Kullanım: SolidWorks > Araçlar > Makro > Düzenle (ya da Yeni) > bu dosyayı içe aktarın > main'i çalıştırın.
Option Explicit

Dim swApp As SldWorks.SldWorks

Sub main()
    Set swApp = Application.SldWorks
    Dim model As SldWorks.ModelDoc2
    Set model = swApp.ActiveDoc
    If model Is Nothing Then
        MsgBox "Açık bir belge yok.", vbExclamation, "BOM çıkar"
        Exit Sub
    End If
    If model.GetType <> swDocASSEMBLY Then
        MsgBox "Aktif belge bir montaj değil.", vbExclamation, "BOM çıkar"
        Exit Sub
    End If

    Dim bilesenler As Variant
    bilesenler = model.GetComponents(True)           ' True: yalnızca üst seviye bileşenler
    If IsEmpty(bilesenler) Then
        MsgBox "Montajda bileşen yok.", vbInformation, "BOM çıkar"
        Exit Sub
    End If

    Dim yollar As Object, sayac As Object
    Set yollar = CreateObject("Scripting.Dictionary")
    Dim i As Long, c As SldWorks.Component2, yol As String
    For i = 0 To UBound(bilesenler)
        Set c = bilesenler(i)
        If Not c.IsSuppressed Then
            yol = c.GetPathName
            If yollar.Exists(yol) Then
                yollar(yol) = yollar(yol) + 1
            Else
                yollar.Add yol, 1
            End If
        End If
    Next i

    Dim hedef As String
    hedef = Left(model.GetPathName, InStrRev(model.GetPathName, ".") - 1) & "_BOM.csv"
    Dim dosyaNo As Integer: dosyaNo = FreeFile
    Open hedef For Output As #dosyaNo
    Print #dosyaNo, "Dosya;Açıklama;Malzeme;Revizyon;Miktar"

    Dim anahtar As Variant
    For Each anahtar In yollar.Keys
        Print #dosyaNo, DosyaAdi(CStr(anahtar)) & ";" & Ozellik(CStr(anahtar), "Description") & ";" & _
                        Ozellik(CStr(anahtar), "Material") & ";" & Ozellik(CStr(anahtar), "Revision") & ";" & yollar(anahtar)
    Next anahtar
    Close #dosyaNo
    MsgBox yollar.Count & " satır yazıldı:" & vbCrLf & hedef, vbInformation, "BOM çıkar"
End Sub

Private Function DosyaAdi(ByVal yol As String) As String
    Dim ad As String: ad = Mid(yol, InStrRev(yol, "\") + 1)
    DosyaAdi = Left(ad, InStrRev(ad, ".") - 1)
End Function

' Bileşenin dosya düzeyi özel özelliğini okur (belge açık değilse sessizce açar, işi bitince kapatır).
Private Function Ozellik(ByVal yol As String, ByVal ad As String) As String
    Dim m As SldWorks.ModelDoc2, bizAcmadik As Boolean
    Set m = swApp.GetOpenDocumentByName(yol)
    If m Is Nothing Then
        Dim hata As Long, uyari As Long
        Dim tip As Long: tip = IIf(LCase(Right(yol, 6)) = "sldasm", swDocASSEMBLY, swDocPART)
        Set m = swApp.OpenDoc6(yol, tip, swOpenDocOptions_Silent, "", hata, uyari)
        bizAcmadik = True
    End If
    If m Is Nothing Then Exit Function
    Ozellik = m.Extension.CustomPropertyManager("").Get(ad)
    If bizAcmadik Then swApp.CloseDoc m.GetTitle
End Function
