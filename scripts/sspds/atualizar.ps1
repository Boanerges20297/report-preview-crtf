<#
SSPDS CVLI/CVP rolling-window refresh, safe by default.
Default is validation-only (no MySQL writes, no local publication).
The -Executar switch authorizes MySQL upserts and local staged export.
No Task Scheduler job is installed by this script.
#>
param(
    [switch]$Executar,
    [switch]$SomenteFortaleza,
    [ValidateRange(7, 365)]
    [int]$Dias = 100
)
$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$python = Join-Path $root ".venv\Scripts\python.exe"
$collector = Join-Path $PSScriptRoot "processar_dados_status_mysql.py"
if (-not (Test-Path $python)) { throw "Ambiente Python do projeto ausente. Instale requirements.txt" }
$start = [DateTime]::Today.AddDays(-$Dias).ToString("yyyy-MM-dd")
$end = [DateTime]::Today.ToString("yyyy-MM-dd")
$args = @("-B", $collector, "--inicio", $start, "--fim", $end)
if ($SomenteFortaleza) { $args += "--somente-fortaleza" }
if ($Executar) {
    $args += "--reprocessar"
    $args += "--confirmar-gravacao"
    Write-Output "SSPDS: atualização AUTORIZADA (MySQL + CSV local), $start a $end"
} else {
    $args += "--validar-fonte"
    Write-Output "SSPDS: VALIDAÇÃO SOMENTE LEITURA, $start a $end"
}
Push-Location $root
try {
    & $python @args
    if ($LASTEXITCODE -ne 0) { throw "Coletor interrompido; código $LASTEXITCODE." }
}
finally { Pop-Location }
