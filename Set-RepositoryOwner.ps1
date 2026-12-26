param(
    [Parameter(Mandatory)]
    [ValidatePattern('^[a-zA-Z0-9][a-zA-Z0-9-]{0,38}$')]
    [string]$GitHubUser,
    [ValidatePattern('^[a-zA-Z0-9_.-]+$')]
    [string]$RepositoryName = 'eta-vital-gym-ble'
)
$ErrorActionPreference = 'Stop'
$manifestPath = Join-Path $PSScriptRoot 'custom_components/eta_vital_gym/manifest.json'
$manifest = Get-Content -Raw -LiteralPath $manifestPath | ConvertFrom-Json
$url = "https://github.com/$GitHubUser/$RepositoryName"
$manifest.codeowners = @("@$GitHubUser")
$manifest.documentation = $url
$manifest | Add-Member -NotePropertyName issue_tracker -NotePropertyValue "$url/issues" -Force
$sorted = [ordered]@{ domain = $manifest.domain; name = $manifest.name }
$manifest.PSObject.Properties | Where-Object { $_.Name -notin @('domain','name') } | Sort-Object Name | ForEach-Object { $sorted[$_.Name] = $_.Value }
[System.IO.File]::WriteAllText($manifestPath, ($sorted | ConvertTo-Json -Depth 10) + [Environment]::NewLine, [System.Text.UTF8Encoding]::new($false))
Write-Host "Manifest updated for $url. No remote or upload was performed."
