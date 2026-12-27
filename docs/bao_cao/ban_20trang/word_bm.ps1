param([string]$src, [string]$pdf, [string]$out, [string]$prefix = "_dm_")
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($src, $false, $true, $false)
    $doc.Repaginate()
    $doc.Bookmarks.ShowHidden = $true
    $lines = New-Object System.Collections.Generic.List[string]
    foreach ($b in $doc.Bookmarks) {
        if ($b.Name.StartsWith($prefix)) {
            $lines.Add($b.Name + "`t" + $b.Range.Information(1).ToString())
        }
    }
    foreach ($p in $doc.Paragraphs) {
        if ($p.OutlineLevel -le 3) {
            $lines.Add("#H`t" + $p.Range.Information(1).ToString() + "`t" + $p.Range.Text.Trim())
        }
    }
    [System.IO.File]::WriteAllLines($out, $lines, (New-Object System.Text.UTF8Encoding($false)))
    "pages=" + $doc.ComputeStatistics(2)
    if ($pdf) { $doc.ExportAsFixedFormat($pdf, 17) }
    $doc.Close([ref]0)
} finally {
    try { $word.Quit() } catch {}
}
