@echo off
chcp 65001 >nul
title Lokum Ustasi - imza anahtari
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t=[IO.File]::ReadAllText('%~f0',[Text.Encoding]::UTF8); Invoke-Expression $t.Substring($t.LastIndexOf('#PS#')+4)"
pause
exit /b
#PS#
# Lokum Ustasi'nin Android imza anahtarini GitHub'a TEK gizli kayit (ANDROID_IMZA) olarak eklemeye yardim eder.
# Degerler yalniz panoya kopyalanir (pano gecmisine de girmez); bu dosya hicbir yere bir sey gondermez, ekrana sifre yazmaz.
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$g = 'C:\LokumUstasi\gizli'; $h = @{}
if (Test-Path "$g\keystore.txt") { Get-Content "$g\keystore.txt" -Encoding UTF8 | ForEach-Object { if ($_ -match '^\s*([A-Za-z]+)\s*=\s*(.*?)\s*$') { $h[$matches[1].ToLower()] = $matches[2] } } }
$ks = $h['keystore']; if (-not $ks -or -not (Test-Path $ks)) { $ks = "$g\lokumustasi.keystore" }
if (-not (Test-Path $ks) -or -not $h['storepass'] -or -not $h['alias']) { Write-Host ''; Write-Host '  EKSİK: C:\LokumUstasi\gizli içinde anahtar dosyası ya da keystore.txt bulunamadı. Bunu Claude''a yaz.'; return }
$kp = $h['keypass']; if (-not $kp) { $kp = $h['storepass'] }
$j = [ordered]@{ ks = [Convert]::ToBase64String([IO.File]::ReadAllBytes($ks)); sp = $h['storepass']; al = $h['alias']; kp = $kp } | ConvertTo-Json -Compress
$deger = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($j))
function Kopyala($metin) {
  try {
    Add-Type -AssemblyName System.Windows.Forms
    $d = New-Object System.Windows.Forms.DataObject
    $d.SetText($metin)
    foreach ($ad in 'ExcludeClipboardContentFromMonitorProcessing', 'CanIncludeInClipboardHistory', 'CanUploadToCloudClipboard') { $m = New-Object IO.MemoryStream; $m.Write([byte[]](0, 0, 0, 0), 0, 4); $d.SetData($ad, $m) }
    [System.Windows.Forms.Clipboard]::SetDataObject($d, $true, 10, 100)
  } catch { Set-Clipboard -Value $metin }
}
Write-Host ''
Write-Host '  LOKUM USTASI - İMZA ANAHTARI'
Write-Host '  -----------------------------------------------'
Kopyala 'ANDROID_IMZA'
Start-Process 'https://github.com/dsco-studio/lokumustasi/settings/secrets/actions/new'
Write-Host ''
Write-Host '  1) Açılan GitHub sayfasında üstteki "Name" kutusuna tıkla ve Ctrl+V yap.'
Read-Host '     Sonra bu pencereye dön ve Enter''a bas'
Kopyala $deger
Write-Host ''
Write-Host '  2) Alttaki "Secret" kutusuna tıkla ve Ctrl+V yap, sonra yeşil "Add secret" düğmesine bas.'
Read-Host '     Sonra bu pencereye dön ve Enter''a bas'
Kopyala ' '
Write-Host ''
Write-Host '  BİTTİ. Claude''a "anahtar tamam" yaz.'
Write-Host ''
