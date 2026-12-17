# Instaluje lub aktualizuje pluginy GroupOne w Antigravity (Windows).
# Bez gita:  irm https://raw.githubusercontent.com/ValueMedia/groupone-ai-plugins/main/install.ps1 | iex
# Z klonu:   powershell -ExecutionPolicy Bypass -File install.ps1 [plugin ...]
# Komunikaty bez polskich znakow: Windows PowerShell 5.1 czyta pliki bez BOM jako ANSI.
# Calosc w bloku i return zamiast exit: exit przy irm | iex zamknalby okno PowerShella.
& {
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$plugins = if ($args.Count -gt 0) { $args } else { @('groupone-antigravity') }

# Python: sprawdzamy, czy naprawde dziala, bo "python" bez instalacji to tylko skrot do Microsoft Store.
# Zwraca nazwe dzialajacego polecenia albo $null.
function Find-Python {
    foreach ($exe in 'python3', 'python', 'py') {
        try {
            $v = & $exe --version 2>&1
            if ($LASTEXITCODE -eq 0 -and "$v" -match '^Python 3\.') { return $exe }
        } catch {}
    }
    return $null
}

$py = Find-Python
if (-not $py) {
    Write-Host 'Brak Pythona 3. Instaluje przez winget (bez uprawnien administratora)...'
    winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'User') + ';' + [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $py = Find-Python
    if (-not $py) {
        Write-Host 'Nie udalo sie zainstalowac Pythona. Zainstaluj go z python.org i uruchom ponownie.'
        return
    }
}

# Uruchomiony z klonu bierze pliki obok siebie, a z irm | iex pobiera paczke z GitHuba
$src = $PSScriptRoot
$tmp = $null
if (-not $src -or -not (Test-Path (Join-Path $src 'plugins'))) {
    $tmp = Join-Path ([IO.Path]::GetTempPath()) ([Guid]::NewGuid())
    New-Item -ItemType Directory $tmp | Out-Null
    $zip = Join-Path $tmp 'paczka.zip'
    Invoke-WebRequest -UseBasicParsing 'https://codeload.github.com/ValueMedia/groupone-ai-plugins/zip/refs/heads/main' -OutFile $zip
    Expand-Archive $zip -DestinationPath $tmp
    $src = Join-Path $tmp 'groupone-ai-plugins-main'
}

try {
    $dest = Join-Path $HOME '.gemini\config\plugins'
    New-Item -ItemType Directory -Force $dest | Out-Null
    foreach ($p in $plugins) {
        $manifest = Join-Path $src "plugins\$p\plugin.json"
        if (-not (Test-Path $manifest)) {
            Write-Host "Nie ma pluginu: $p (dostepne: $((Get-ChildItem (Join-Path $src 'plugins')).Name -join ' '))"
            return
        }
        $target = Join-Path $dest $p
        if (Test-Path $target) { Remove-Item -Recurse -Force $target }
        Copy-Item -Recurse (Join-Path $src "plugins\$p") $dest
        Remove-Item -Recurse -Force (Join-Path $target 'scripts\__pycache__') -ErrorAction SilentlyContinue
        $version = (Get-Content -Raw -Encoding UTF8 $manifest | ConvertFrom-Json).version
        Write-Host "OK $p $version"
    }

    # Logowanie Google od razu przy instalacji: w oknie widac przegladarke i ewentualne bledy
    $auth = Join-Path $dest 'groupone-antigravity\scripts\auth.py'
    if (Test-Path $auth) {
        Write-Host 'Logowanie Google (pomiar kosztow)...'
        & $py $auth login --if-needed
        if ($LASTEXITCODE -ne 0) {
            Write-Host "Logowanie sie nie udalo. Ponow je poleceniem: $py `"$auth`" login"
        }
    }
    Write-Host 'Gotowe. Zamknij Antigravity i uruchom ponownie.'
} finally {
    if ($tmp) { Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue }
}
} @args
