# Upstage API 키를 final/.env 에 저장합니다.
# 아래 프롬프트에 키를 붙여넣고 Enter 만 누르세요.

$envPath = Join-Path $PSScriptRoot '.env'

Write-Host ''
Write-Host '  Upstage API 키를 붙여넣고 Enter 를 누르세요.' -ForegroundColor Cyan
Write-Host '  (입력한 키는 화면에 그대로 보입니다)' -ForegroundColor DarkGray
Write-Host ''

$key = Read-Host '  UPSTAGE_API_KEY'
$key = $key.Trim()

if ([string]::IsNullOrWhiteSpace($key)) {
    Write-Host ''
    Write-Host '  입력이 없어 아무것도 저장하지 않았습니다.' -ForegroundColor Yellow
    return
}

$lines = @()
if (Test-Path $envPath) {
    $lines = @(Get-Content $envPath | Where-Object { $_ -notmatch '^\s*UPSTAGE_API_KEY\s*=' })
}
$lines += "UPSTAGE_API_KEY=$key"

Set-Content -Path $envPath -Value $lines -Encoding utf8

Write-Host ''
Write-Host "  저장 완료: $envPath" -ForegroundColor Green
Write-Host ("  UPSTAGE_API_KEY = {0}... (길이 {1})" -f $key.Substring(0, [Math]::Min(6, $key.Length)), $key.Length) -ForegroundColor DarkGray
Write-Host ''
