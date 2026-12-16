# Word COM: სარჩევის სტილები, ველების (TOC, PAGE) განახლება, DOCX-ის შენახვა და PDF ექსპორტი.
param([string]$Docx, [string]$Pdf)
$ErrorActionPreference = "Stop"
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($Docx, $false, $false)
    foreach ($lvl in 1, 2) {
        $st = $doc.Styles.Item(-19 - $lvl)   # wdStyleTOC1 = -20, wdStyleTOC2 = -21
        $st.Font.Name = "Sylfaen"
        $st.Font.Size = 12
        $st.Font.Bold = ($lvl -eq 1)
        $st.ParagraphFormat.LineSpacingRule = 0   # wdLineSpaceSingle
        $st.ParagraphFormat.SpaceBefore = 0
        $st.ParagraphFormat.SpaceAfter = 4
        $st.ParagraphFormat.FirstLineIndent = 0
        $st.ParagraphFormat.Alignment = 0
        $st.ParagraphFormat.LeftIndent = ($lvl - 1) * 14
    }
    $doc.TablesOfContents.Item(1).Update()
    $doc.Fields.Update() | Out-Null
    $doc.TablesOfContents.Item(1).Update()
    $doc.Save()
    $doc.ExportAsFixedFormat($Pdf, 17)        # wdExportFormatPDF
    "pages: " + $doc.ComputeStatistics(2)     # wdStatisticPages
    $doc.Close($false)
}
finally {
    $word.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
