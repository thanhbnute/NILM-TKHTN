param([string]$pdf, [string]$outdir, [int]$first = 1, [int]$last = 9999, [int]$width = 1100)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Data.Pdf.PdfDocument, Windows.Data.Pdf, ContentType = WindowsRuntime]
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Storage.StorageFolder, Windows.Storage, ContentType = WindowsRuntime]
$ext = [System.WindowsRuntimeSystemExtensions].GetMethods()
$asTaskOp = ($ext | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
$asTaskAct = ($ext | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' })[0]
function Wait-Op($op, [Type]$t) { $task = $asTaskOp.MakeGenericMethod($t).Invoke($null, @($op)); $null = $task.Wait(-1); $task.Result }
function Wait-Act($act) { $task = $asTaskAct.Invoke($null, @($act)); $null = $task.Wait(-1) }
New-Item -ItemType Directory -Force $outdir | Out-Null
$f = Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($pdf)) ([Windows.Storage.StorageFile])
$doc = Wait-Op ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($f)) ([Windows.Data.Pdf.PdfDocument])
$folder = Wait-Op ([Windows.Storage.StorageFolder]::GetFolderFromPathAsync($outdir)) ([Windows.Storage.StorageFolder])
$n = [int]$doc.PageCount
"pages=$n"
for ($i = [Math]::Max(1, $first); $i -le [Math]::Min($n, $last); $i++) {
    $page = $doc.GetPage($i - 1)
    $name = "p{0:D2}.png" -f $i
    $of = Wait-Op ($folder.CreateFileAsync($name, [Windows.Storage.CreationCollisionOption]::ReplaceExisting)) ([Windows.Storage.StorageFile])
    $st = Wait-Op ($of.OpenAsync([Windows.Storage.FileAccessMode]::ReadWrite)) ([Windows.Storage.Streams.IRandomAccessStream])
    $opt = New-Object Windows.Data.Pdf.PdfPageRenderOptions
    $opt.DestinationWidth = $width
    Wait-Act ($page.RenderToStreamAsync($st, $opt))
    $st.Dispose()
    $page.Dispose()
}
