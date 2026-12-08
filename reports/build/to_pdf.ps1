# Convierte .docx a .pdf con Microsoft Word (local) y reporta el número de páginas.
# Uso: powershell -File reports/build/to_pdf.ps1 reports/documento_tecnico.docx [más archivos]
param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Files)
$word = New-Object -ComObject Word.Application
$word.Visible = $false
try {
    foreach ($f in $Files) {
        $in = (Resolve-Path $f).Path
        $out = [System.IO.Path]::ChangeExtension($in, ".pdf")
        $doc = $word.Documents.Open($in, $false, $true)
        $pages = $doc.ComputeStatistics(2)  # wdStatisticPages
        $doc.SaveAs([ref]$out, [ref]17)      # wdFormatPDF
        $doc.Close([ref]$false)
        Write-Output "$out : $pages paginas"
    }
} finally {
    $word.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
