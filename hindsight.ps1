Set-Location $PSScriptRoot
$secret = Read-Host 'Hindsight Cloud API key' -AsSecureString
$env:HINDSIGHT_API_KEY = [System.Net.NetworkCredential]::new('', $secret).Password.Trim()
if ($env:HINDSIGHT_API_KEY.Length -lt 2 -or $env:HINDSIGHT_API_KEY -match '\s') {Remove-Item Env:HINDSIGHT_API_KEY -ErrorAction SilentlyContinue; throw 'Paste the entire API key without quotes, spaces or Bearer.'}
try {
  $env:HINDSIGHT_BANK_ID = Read-Host 'Existing bank ID (letters, digits, underscores or hyphens)'
  if ($env:HINDSIGHT_BANK_ID -notmatch '^[a-zA-Z0-9_-]+$') {throw 'Invalid bank ID'}
  if (Get-Command py -ErrorAction SilentlyContinue) {py -3 app.py} else {python app.py}
} finally {
  Remove-Item Env:HINDSIGHT_API_KEY
  Remove-Item Env:HINDSIGHT_BANK_ID -ErrorAction SilentlyContinue
}
