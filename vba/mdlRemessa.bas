Attribute VB_Name = "mdlRemessa"
'==============================================================================
' Exportador de remessa em largura fixa (layout fictício ALFA-200 v1) - versão VBA
' Autor: Gabriel Antônio Ribeiro
'
' Lê a aba "Pagamentos" (cabeçalho na linha 1, colunas na mesma ordem do CSV de
' exemplo) e grava header/detalhes/trailer de 200 posições.
'
' Lições aplicadas da versão original:
'  - Caminho escolhido por Application.GetSaveAsFilename: evita o erro 52
'    ("nome ou número de arquivo incorreto") em pastas sincronizadas pelo OneDrive,
'    onde ThisWorkbook.Path retorna uma URL https:// em vez de um caminho local.
'  - Toda linha é conferida (Len = 200) antes de gravar; se algo falhar, nada é salvo.
'  - Valores somados em Currency (sem erro de ponto flutuante no trailer).
'==============================================================================
Option Explicit

Private Const TAM As Long = 200

Public Sub GerarRemessa()
    Dim ws As Worksheet, ultima As Long, i As Long, seq As Long
    Dim linhas() As String, n As Long, total As Currency, valor As Currency
    Dim arq As Variant, f As Integer, erro As String

    Set ws = ThisWorkbook.Worksheets("Pagamentos")
    ultima = ws.Cells(ws.Rows.Count, 1).End(xlUp).Row
    If ultima < 2 Then MsgBox "Nenhum pagamento na aba Pagamentos.", vbExclamation: Exit Sub

    ReDim linhas(1 To ultima + 1)
    seq = 1
    linhas(seq) = "0" & Num("1234567", 10) & Alfa("COOPERATIVA DE CREDITO ALFA LTDA", 40) & _
                  Format(Date, "ddmmyyyy") & Num("1", 6) & Space(129) & Num(CStr(seq), 6)

    For i = 2 To ultima
        valor = CCur(ws.Cells(i, 9).Value)
        erro = ValidarLinha(ws, i, valor)
        If Len(erro) > 0 Then MsgBox "Linha " & i & ": " & erro & vbCrLf & "Nada foi gerado.", vbCritical: Exit Sub
        seq = seq + 1
        total = total + valor
        linhas(seq) = "1" & Alfa(ws.Cells(i, 1).Value, 15) & Num(ws.Cells(i, 2).Value, 14) & _
                      Alfa(ws.Cells(i, 3).Value, 30) & Num(ws.Cells(i, 4).Value, 3) & Num(ws.Cells(i, 5).Value, 5) & _
                      Num(ws.Cells(i, 6).Value, 12) & Alfa(ws.Cells(i, 7).Value, 1) & _
                      Format(CDate(ws.Cells(i, 8).Value), "ddmmyyyy") & Num(CStr(Round(valor * 100, 0)), 15) & _
                      Alfa(ws.Cells(i, 10).Value, 40) & Space(50) & Num(CStr(seq), 6)
    Next i
    seq = seq + 1
    linhas(seq) = "9" & Num(CStr(ultima - 1), 6) & Num(CStr(Round(total * 100, 0)), 18) & Space(169) & Num(CStr(seq), 6)

    For n = 1 To seq
        If Len(linhas(n)) <> TAM Then MsgBox "Registro " & n & " com " & Len(linhas(n)) & " posições.", vbCritical: Exit Sub
    Next n

    arq = Application.GetSaveAsFilename("REMESSA_" & Format(Date, "yyyymmdd") & ".txt", "Texto (*.txt),*.txt")
    If VarType(arq) = vbBoolean Then Exit Sub
    f = FreeFile
    Open arq For Output As #f
    For n = 1 To seq
        Print #f, linhas(n)       ' Print termina cada linha com CRLF
    Next n
    Close #f
    MsgBox (ultima - 1) & " pagamento(s), total " & Format(total, "#,##0.00") & vbCrLf & arq, vbInformation
End Sub

Private Function ValidarLinha(ws As Worksheet, i As Long, valor As Currency) As String
    Dim doc As String
    doc = SoDigitos(CStr(ws.Cells(i, 2).Value))
    If Len(doc) <> 11 And Len(doc) <> 14 Then ValidarLinha = "CPF/CNPJ com tamanho inválido": Exit Function
    If valor <= 0 Then ValidarLinha = "valor deve ser maior que zero": Exit Function
    If Len(Trim$(ws.Cells(i, 3).Value)) = 0 Then ValidarLinha = "favorecido vazio": Exit Function
    If Not IsDate(ws.Cells(i, 8).Value) Then ValidarLinha = "data de pagamento inválida"
End Function

' --- formatação ---------------------------------------------------------------
Private Function Num(ByVal v As String, ByVal tam As Long) As String
    v = SoDigitos(v)
    If Len(v) > tam Then Err.Raise vbObjectError + 1, , "Campo numérico excede " & tam & " posições: " & v
    Num = String(tam - Len(v), "0") & v
End Function

Private Function Alfa(ByVal v As String, ByVal tam As Long) As String
    v = UCase$(SemAcentos(Trim$(v)))
    Alfa = Left$(v & Space(tam), tam)
End Function

Private Function SoDigitos(ByVal v As String) As String
    Dim i As Long, ch As String
    For i = 1 To Len(v)
        ch = Mid$(v, i, 1)
        If ch Like "#" Then SoDigitos = SoDigitos & ch
    Next i
End Function

Private Function SemAcentos(ByVal v As String) As String
    Const COM As String = "ÁÀÂÃÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇÑáàâãäéèêëíìîïóòôõöúùûüçñ"
    Const SEM As String = "AAAAAEEEEIIIIOOOOOUUUUCNaaaaaeeeeiiiiooooouuuucn"
    Dim i As Long
    For i = 1 To Len(COM)
        v = Replace(v, Mid$(COM, i, 1), Mid$(SEM, i, 1))
    Next i
    SemAcentos = v
End Function
