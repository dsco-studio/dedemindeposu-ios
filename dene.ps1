$ErrorActionPreference='Continue'
New-Item -ItemType Directory -Force C:\LokumUstasi\gizli | Out-Null
& keytool -genkeypair -keystore C:\LokumUstasi\gizli\lokumustasi.keystore -storepass 'Dene&me<1>x' -keypass 'Dene&me<1>x' -alias deneme -keyalg RSA -keysize 2048 -validity 300 -dname 'CN=deneme' 2>$null
Set-Content C:\LokumUstasi\gizli\keystore.txt -Encoding ascii -Value @('keystore=C:\LokumUstasi\gizli\lokumustasi.keystore','storepass=Dene&me<1>x','alias=deneme','keypass=Dene&me<1>x')
$t=[IO.File]::ReadAllText("$PWD\LOKUM_ANAHTAR.bat",[Text.Encoding]::UTF8)
# deneme kopyasi: tarayici acmaz; adim 2'deki pano degerini sonda birakir
$t2=$t.Replace("Start-Process 'https","Write-Host 'ACILIRDI https").Replace("Kopyala ' '`r`n","")
[IO.File]::WriteAllText('C:\LokumUstasi\LOKUM_ANAHTAR.bat',$t2,(New-Object Text.UTF8Encoding($false)))
[IO.File]::WriteAllText('C:\LokumUstasi\girdi.txt',"`r`n`r`n`r`n`r`n`r`n")
Push-Location C:\LokumUstasi
cmd /c "LOKUM_ANAHTAR.bat < girdi.txt > cikti.txt 2>&1"
Pop-Location
Write-Host '--- pencerede gorunen ---'; [Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-Content C:\LokumUstasi\cikti.txt -Encoding UTF8
Write-Host '--- pano ---'
powershell -NoProfile -STA -Command "Add-Type -AssemblyName System.Windows.Forms; `$d=[System.Windows.Forms.Clipboard]::GetDataObject(); 'bicimler: ' + (`$d.GetFormats() -join ', '); `$v=[System.Windows.Forms.Clipboard]::GetText(); [IO.File]::WriteAllText('C:\LokumUstasi\pano.txt',`$v)"
$v=[IO.File]::ReadAllText('C:\LokumUstasi\pano.txt'); "uzunluk: $($v.Length)"
$j=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($v)) | ConvertFrom-Json
$ayni=[Convert]::ToBase64String([IO.File]::ReadAllBytes('C:\LokumUstasi\gizli\lokumustasi.keystore')) -eq $j.ks
"anahtar dosyasi ayni: $ayni | sifre ayni: $($j.sp -ceq 'Dene&me<1>x') $($j.kp -ceq 'Dene&me<1>x') | takma ad: $($j.al)"
