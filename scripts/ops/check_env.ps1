param()

$repoRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSCommandPath))
$excluded = @('tests', 'TrueNestAssistant')
$files = Get-ChildItem -LiteralPath $repoRoot -Filter '*.py' -File -Recurse |
    Where-Object {
        $parts = $_.FullName.Substring($repoRoot.Length).TrimStart('\').Split('\')
        -not ($parts | Where-Object { $excluded -contains $_ })
    }

$readers = @{}
$defaults = @{}
foreach ($file in $files) {
    $source = Get-Content -LiteralPath $file.FullName -Raw
    $relative = $file.FullName.Substring($repoRoot.Length).TrimStart('\')

    # The second capture is intentionally only used as a presence flag.
    $getPattern = 'os\.(?:getenv|environ\.get)\(\s*["'']([^"'']+)["'']\s*(?:,\s*([^)]+))?\)'
    $names = [System.Collections.Generic.HashSet[string]]::new()
    foreach ($match in [regex]::Matches($source, $getPattern)) {
        $name = $match.Groups[1].Value
        [void]$names.Add($name)
        if ($match.Groups[2].Success) { $defaults[$name] = $true }
    }
    foreach ($match in [regex]::Matches($source, 'os\.environ\[\s*["'']([^"'']+)["'']\s*\]')) {
        [void]$names.Add($match.Groups[1].Value)
    }

    # db/logsetup.py reads these names through its local `env` loop.
    foreach ($match in [regex]::Matches($source, 'for\s+env\s+in\s*\(([^)]*)\)')) {
        foreach ($nameMatch in [regex]::Matches($match.Groups[1].Value, '["'']([^"'']+)["'']')) {
            [void]$names.Add($nameMatch.Groups[1].Value)
        }
    }

    foreach ($name in $names) {
        if (-not $readers.ContainsKey($name)) { $readers[$name] = [System.Collections.Generic.List[string]]::new() }
        $readers[$name].Add($relative)
    }
}

# These are the sources that start-all.ps1 loads or sets before launching code.
$startAllFiles = @{
    'TELEGRAM_BOT_TOKEN' = 'token.txt'
    'WEBAPP_URL' = 'webapp_url.txt'
    'ADMIN_TELEGRAM_ID' = 'admin_id.txt'
    'R2_ACCOUNT_ID' = 'r2_account.txt'
}
$startAllSets = @{
    'BOT_DB_PATH' = $true
    'TRUENEST_LOG_DIR' = $true
}

foreach ($name in ($readers.Keys | Sort-Object)) {
    $processSet = $null -ne [Environment]::GetEnvironmentVariable($name, 'Process')
    $userSet = $null -ne [Environment]::GetEnvironmentVariable($name, 'User')
    $machineSet = $null -ne [Environment]::GetEnvironmentVariable($name, 'Machine')
    $defaultState = if ($defaults.ContainsKey($name)) { 'OPTIONAL (default exists)' } else { 'REQUIRED (no default)' }

    $startAllDescription = $null
    $startAllReady = $false
    if ($startAllFiles.ContainsKey($name)) {
        $fileName = $startAllFiles[$name]
        $filePath = Join-Path $repoRoot $fileName
        $fileExists = Test-Path -LiteralPath $filePath -PathType Leaf
        $fileNonEmpty = $false
        if ($fileExists) {
            $fileNonEmpty = -not [string]::IsNullOrWhiteSpace((Get-Content -LiteralPath $filePath -Raw))
        }
        $startAllDescription = "file=$fileName; exists=$(if ($fileExists) {'YES'} else {'NO'}); non-empty=$(if ($fileNonEmpty) {'YES'} else {'NO'})"
        $startAllReady = $fileExists -and $fileNonEmpty
    } elseif ($startAllSets.ContainsKey($name)) {
        $startAllDescription = 'self-set by start-all.ps1'
        $startAllReady = $true
    }

    if ($startAllReady) {
        $status = "SET BY START-ALL ($startAllDescription)"
    } elseif ($processSet) {
        $status = "SET IN PROCESS$(if ($startAllDescription) {" ($startAllDescription)"})"
    } elseif ($userSet -or $machineSet) {
        $scope = @()
        if ($userSet) { $scope += 'USER' }
        if ($machineSet) { $scope += 'MACHINE' }
        $status = "SET IN USER OR MACHINE ENVIRONMENT (scope=$($scope -join '+'))$(if ($startAllDescription) {" ($startAllDescription)"})"
    } else {
        $status = "MISSING$(if ($startAllDescription) {" ($startAllDescription)"})"
    }

    $readerText = ($readers[$name] | Sort-Object -Unique) -join ', '
    Write-Output "$name | $defaultState | $status | files=$readerText"
}
