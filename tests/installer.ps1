# Only run on a disposable GitHub-hosted VM.
$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted' -or
    $env:GITHUB_REPOSITORY -ne 'vitubeck007/Atlas-Asset-Converter') { throw 'Expected GitHub-hosted Atlas CI' }
$tag = $env:VERSION
if ($tag -notmatch '^v[0-9]+(\.[0-9]+){1,2}$') { throw 'Invalid tag' }
$out = (New-Item -ItemType Directory -Path evidence).FullName
$dest = Join-Path $env:LOCALAPPDATA 'Programs\Atlas Asset Converter'
$reg = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{BAA219B4-97E4-41BA-B393-1DEACDB40AC2}_is1'
$links = @(
    (Join-Path ([Environment]::GetFolderPath('Programs')) 'Atlas Asset Converter\Atlas.lnk')
    (Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'Atlas.lnk')
)
$exe = "$dest\Atlas.exe"
function Record-Check($text) {
    Write-Host $text
    Add-Content $env:GITHUB_STEP_SUMMARY "- $text"
    Add-Content "$out\summary.log" $text
}
function Invoke-Installer($file, $phase, $options) {
    $proc = Start-Process -FilePath $file -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP- /LOG=""$out\$phase.log"" $options" -PassThru -Wait -WindowStyle Hidden
    if ($proc.ExitCode -ne 0) {
        Get-Content "$out\$phase.log" -Tail 12
        throw "$phase failed ($($proc.ExitCode))"
    }
    Record-Check "$phase completed with exit code 0"
}
function Get-Snapshot($folder) {
    (Get-ChildItem -LiteralPath $folder -File -Recurse | Sort-Object FullName | ForEach-Object {
        $_.FullName + ' ' + (Get-FileHash -LiteralPath $_.FullName).Hash
    }) -join [Environment]::NewLine
}
foreach ($item in @($dest,$reg) + $links) {
    if (Test-Path -LiteralPath $item) { throw "Already present $item" }
}
$base = "https://github.com/vitubeck007/Atlas-Asset-Converter/releases/download/$tag"
$name = "Atlas-$tag-Setup.exe"
$setup = "$env:RUNNER_TEMP\$name"
foreach ($suffix in @('', '.sha256')) {
    Invoke-WebRequest "$base/$name$suffix" -OutFile "$setup$suffix"
}
$hash = (Get-FileHash $setup).Hash
if ((Get-Content "$setup.sha256" -Raw).Trim() -ne "$hash  $name") { throw 'Checksum mismatch' }
if ($tag -eq 'v0.5' -and $hash -ne '94d283e33f0957e26c4128a0c31db48efc063ca3523a8b5c635bcd19da7a009d') { throw 'Changed v0.5' }
Record-Check "$tag on $env:ImageOS $env:ImageVersion SHA-256 $hash"
Invoke-Installer $setup install '/LANG=en /TASKS=desktopicon'
foreach ($item in @($exe,$reg,"$dest\runtime\python.exe") + $links) {
    if (!(Test-Path -LiteralPath $item)) { throw "Missing $item" }
}
$shell = New-Object -ComObject WScript.Shell
foreach ($link in $links) {
    if ($shell.CreateShortcut($link).TargetPath -ne $exe) { throw "Invalid shortcut $link" }
}
Record-Check 'Windows registration and both shortcut targets verified'
$chrome = "$env:ProgramFiles\Google\Chrome\Application\chrome.exe"
node "$PSScriptRoot\installed.cjs" $exe $out $chrome
if ($LASTEXITCODE) { throw 'Atlas export failed' }
$report = Get-Content "$out\navegador.json" -Raw | ConvertFrom-Json
if ($report.amostras -ne 22 -or $report.pacotes -ne 11 -or !$report.duplicata_recusada) { throw 'Incomplete validation' }
Record-Check '22 examples exported into 11 packs, duplicate roof component rejected'
$data = Join-Path $report.perfil 'dados'
$before = Get-Snapshot $data
if (!$before) { throw 'Empty profile' }
$check = "$dest\atlas\web\theme.css"
$expected = (Get-FileHash $check).Hash
Move-Item -LiteralPath $check -Destination "$out\theme.css.test-backup"
Invoke-Installer $setup repair '/LANG=ptBR /TASKS=desktopicon'
if ((Get-FileHash $check).Hash -ne $expected -or (Get-Snapshot $data) -cne $before) { throw 'Repair mismatch' }
Record-Check 'Repair restored missing CSS and preserved the working profile'
Invoke-Installer "$dest\unins000.exe" uninstall ''
foreach ($item in @($exe,$reg,"$dest\runtime\python.exe",$check) + $links) {
    if (Test-Path -LiteralPath $item) { throw "Leftover $item" }
}
if ((Get-Snapshot $data) -cne $before) { throw 'Data changed' }
Record-Check 'Uninstall removed registered files and shortcuts and preserved working data'
