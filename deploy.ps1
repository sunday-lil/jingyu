#requires -Version 5.1
<#
.SYNOPSIS
    Jingyu (静屿) one-command deployment script for Windows Server.

.DESCRIPTION
    Fresh deploy and update are the same command. The script:
      1. Installs missing Git, Python 3.11+ and Node.js 18+ when running as Administrator.
      2. Clones or fast-forward pulls the repository.
      3. Creates/updates .venv and installs backend requirements.
      4. Creates .env on first run with a random session secret and admin password.
      5. Runs npm ci and rebuilds frontend static/dist.
      6. Adds a Windows Firewall rule, restarts the service and verifies HTTP 200.
    Existing .env and data/healing.db are never overwritten.

.EXAMPLE
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\deploy.ps1

.EXAMPLE
    # Update an existing install without touching prerequisites/firewall.
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\jingyu\deploy.ps1 -SkipPrerequisites -SkipFirewall

.EXAMPLE
    # Cloud VM directly accessed by public IP. Prefer HTTPS reverse proxy for long-term use.
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File C:\deploy.ps1 -AllowPublicFirewall
#>
[CmdletBinding()]
param(
    [string]$InstallDir = 'C:\jingyu',
    [string]$Branch = 'main',
    [string]$RepoUrl = 'https://github.com/sunday-lil/jingyu.git',
    [int]$Port = 5000,
    [switch]$SkipPrerequisites,
    [switch]$SkipFirewall,
    [switch]$AllowPublicFirewall,
    [switch]$NoStart
)

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$script:DownloadHeaders = @{ 'User-Agent' = 'Jingyu-Deploy-Script' }

function Test-IsAdministrator {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Refresh-SessionPath {
    $machinePath = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    $parts = @($machinePath, $userPath) | Where-Object { $_ }
    $env:Path = $parts -join ';'

    # The installer updates the machine PATH, but this process needs an explicit refresh.
    $gitCmd = 'C:\Program Files\Git\cmd'
    if ((Test-Path $gitCmd) -and ($env:Path -notlike "*$gitCmd*")) {
        $env:Path = "$gitCmd;$env:Path"
    }
}

function Invoke-WingetInstall {
    param([Parameter(Mandatory = $true)][string]$Id)
    $winget = Get-Command winget -ErrorAction SilentlyContinue
    if (-not $winget) { return $false }
    Write-Host "[prereq] winget install $Id ..."
    $previousPreference = $ErrorActionPreference
    try {
        # winget writes progress to stderr; keep it non-terminating on Windows
        # PowerShell 5.1 while capturing its real exit code.
        $ErrorActionPreference = 'Continue'
        & winget install --id $Id -e --source winget --accept-package-agreements --accept-source-agreements --silent *> $null
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $previousPreference
    }
    return ($code -eq 0)
}

function Test-GitReady {
    return [bool](Get-Command git -ErrorAction SilentlyContinue)
}

function Ensure-Git {
    Refresh-SessionPath
    if (Test-GitReady) { return }

    Write-Host '[prereq] Git not found; installing Git for Windows...'
    [void](Invoke-WingetInstall -Id 'Git.Git')
    Refresh-SessionPath
    if (Test-GitReady) { return }

    Write-Warning 'winget unavailable or failed; downloading the official Git for Windows installer.'
    $release = Invoke-RestMethod -Uri 'https://api.github.com/repos/git-for-windows/git/releases/latest' -Headers $script:DownloadHeaders
    $asset = @($release.assets) |
        Where-Object { $_.name -match '^Git-[0-9.]+-64-bit\.exe$' } |
        Select-Object -First 1
    if (-not $asset) { throw 'Could not find the Git for Windows 64-bit installer in the latest release.' }

    $installer = Join-Path $env:TEMP 'jingyu-git-64-bit.exe'
    Write-Host "[prereq] Downloading $($asset.name)..."
    Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $installer -UseBasicParsing
    $proc = Start-Process -FilePath $installer `
        -ArgumentList @('/VERYSILENT', '/NORESTART', '/NOCANCEL', '/SP-', '/CLOSEAPPLICATIONS', '/RESTARTAPPLICATIONS') `
        -Wait -PassThru
    if ($proc.ExitCode -notin @(0, 3010)) { throw "Git installer failed with exit code $($proc.ExitCode)." }

    Refresh-SessionPath
    if (-not (Test-GitReady)) { throw 'Git was installed but is not in PATH. Reopen PowerShell and run this script again.' }
    Write-Host ("[prereq] Git ready: " + (& git --version))
}

function Test-PythonReady {
    if (-not (Get-Command python -ErrorAction SilentlyContinue)) { return $false }
    try {
        $ver = (& python -c "import sys; print(sys.version_info[0]*100+sys.version_info[1])" 2>$null | Select-Object -Last 1)
        if ($LASTEXITCODE -ne 0 -or -not $ver) { return $false }
        return ([int]$ver -ge 311)
    } catch {
        return $false
    }
}

function Ensure-Python {
    Refresh-SessionPath
    if (Test-PythonReady) {
        $pyver = (& python -c "import sys; print(sys.version.split()[0])" 2>$null | Select-Object -Last 1)
        Write-Host "[prereq] Python ready: $pyver"
        return
    }

    Write-Host '[prereq] Python 3.11+ not found; installing Python 3.12...'
    [void](Invoke-WingetInstall -Id 'Python.Python.3.12')
    Refresh-SessionPath
    if (Test-PythonReady) { return }

    Write-Warning 'winget unavailable or failed; downloading Python 3.12 from python.org.'
    $index = Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/' -UseBasicParsing -Headers $script:DownloadHeaders
    $matches = [regex]::Matches($index.Content, 'href="(3\.12\.\d+)/"')
    $versions = @($matches | ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique | Sort-Object { [version]$_ })
    $ver = $versions | Select-Object -Last 1
    if (-not $ver) { throw 'Could not resolve a Python 3.12 installer from python.org.' }

    $url = "https://www.python.org/ftp/python/$ver/python-$ver-amd64.exe"
    $installer = Join-Path $env:TEMP 'jingyu-python-3.12-amd64.exe'
    Write-Host "[prereq] Downloading Python $ver..."
    Invoke-WebRequest -Uri $url -OutFile $installer -UseBasicParsing
    $proc = Start-Process -FilePath $installer `
        -ArgumentList @('/quiet', 'InstallAllUsers=1', 'PrependPath=1', 'Include_test=0') `
        -Wait -PassThru
    if ($proc.ExitCode -notin @(0, 3010)) { throw "Python installer failed with exit code $($proc.ExitCode)." }

    Refresh-SessionPath
    if (-not (Test-PythonReady)) { throw 'Python was installed but is not ready in PATH. Reopen PowerShell and run this script again.' }
}

function Test-NodeReady {
    if (-not (Get-Command node -ErrorAction SilentlyContinue)) { return $false }
    if (-not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) { return $false }
    try {
        $ver = (& node -p "process.versions.node" 2>$null | Select-Object -Last 1)
        if ($LASTEXITCODE -ne 0 -or -not $ver) { return $false }
        return ([int]($ver.Split('.')[0]) -ge 18)
    } catch {
        return $false
    }
}

function Ensure-Node {
    Refresh-SessionPath
    if (Test-NodeReady) {
        $nodever = (& node -p "process.versions.node" 2>$null | Select-Object -Last 1)
        Write-Host "[prereq] Node.js ready: $nodever"
        return
    }

    Write-Host '[prereq] Node.js 18+ not found; installing latest LTS...'
    [void](Invoke-WingetInstall -Id 'OpenJS.NodeJS.LTS')
    Refresh-SessionPath
    if (Test-NodeReady) { return }

    Write-Warning 'winget unavailable or failed; downloading the official Node.js LTS MSI.'
    $index = Invoke-RestMethod -Uri 'https://nodejs.org/dist/index.json' -Headers $script:DownloadHeaders
    $lts = @($index) | Where-Object { $_.lts -ne $false } | Select-Object -First 1
    if (-not $lts) { throw 'Could not resolve the latest Node.js LTS release.' }

    $ver = $lts.version
    $url = "https://nodejs.org/dist/$ver/node-$ver-x64.msi"
    $msi = Join-Path $env:TEMP 'jingyu-node-lts-x64.msi'
    Write-Host "[prereq] Downloading Node.js $ver..."
    Invoke-WebRequest -Uri $url -OutFile $msi -UseBasicParsing
    $proc = Start-Process -FilePath 'msiexec.exe' `
        -ArgumentList @('/i', ('"{0}"' -f $msi), '/qn', '/norestart') `
        -Wait -PassThru
    if ($proc.ExitCode -notin @(0, 3010)) { throw "Node.js MSI failed with exit code $($proc.ExitCode)." }

    Refresh-SessionPath
    if (-not (Test-NodeReady)) { throw 'Node.js was installed but is not ready in PATH. Reopen PowerShell and run this script again.' }
}

function Get-Repo {
    param([string]$Directory, [string]$GitBranch, [string]$Url)
    if (Test-Path (Join-Path $Directory '.git')) {
        Write-Host "[repo] Pulling latest $GitBranch (fast-forward only)..."
        Push-Location $Directory
        try {
            & git pull --ff-only origin $GitBranch
            if ($LASTEXITCODE -ne 0) {
                throw 'git pull --ff-only failed. Commit/stash local changes or resolve conflicts, then rerun.'
            }
        } finally {
            Pop-Location
        }
    } elseif (Test-Path $Directory) {
        if (@(Get-ChildItem -Force $Directory).Count -gt 0) {
            throw "$Directory exists but is not a git repository. Use an empty directory or remove it manually."
        }
        & git clone --branch $GitBranch --single-branch $Url $Directory
        if ($LASTEXITCODE -ne 0) { throw 'git clone failed.' }
    } else {
        Write-Host "[repo] Cloning $Url into $Directory ..."
        $parent = Split-Path -Parent $Directory
        if ($parent -and -not (Test-Path $parent)) {
            New-Item -ItemType Directory -Path $parent -Force | Out-Null
        }
        & git clone --branch $GitBranch --single-branch $Url $Directory
        if ($LASTEXITCODE -ne 0) { throw 'git clone failed.' }
    }

    $sha = (& git -C $Directory rev-parse --short HEAD | Select-Object -Last 1)
    Write-Host "[repo] Ready at commit $sha"
}

function Initialize-EnvFile {
    param([string]$Directory, [string]$VenvPython, [int]$ServicePort)
    $envPath = Join-Path $Directory '.env'
    if (Test-Path $envPath) {
        Write-Host '[env] Existing .env kept unchanged. For remote access ensure QI_HOST=0.0.0.0.'
        return
    }

    Write-Host '[env] Creating .env with random secrets...'
    Copy-Item (Join-Path $Directory '.env.example') $envPath

    $secret = (& $VenvPython -c 'import secrets; print(secrets.token_hex(32))' | Select-Object -Last 1)
    if ($LASTEXITCODE -ne 0 -or -not $secret) { throw 'Could not generate QI_SECRET_KEY.' }
    $adminPass = (& $VenvPython -c 'import secrets; print(secrets.token_urlsafe(18))' | Select-Object -Last 1)
    if ($LASTEXITCODE -ne 0 -or -not $adminPass) { throw 'Could not generate QI_ADMIN_PASSWORD.' }

    $utf8 = [Text.Encoding]::UTF8
    $text = [IO.File]::ReadAllText($envPath, $utf8)
    $text = $text.Replace("`r`n", "`n")
    $text = [regex]::Replace($text, '(?m)^QI_SECRET_KEY=.*$', "QI_SECRET_KEY=$secret")
    $text = [regex]::Replace($text, '(?m)^QI_DEBUG=.*$', 'QI_DEBUG=false')
    $text = [regex]::Replace($text, '(?m)^QI_HOST=.*$', 'QI_HOST=0.0.0.0')
    $text = [regex]::Replace($text, '(?m)^QI_PORT=.*$', "QI_PORT=$ServicePort")
    $text = [regex]::Replace($text, '(?m)^# QI_ADMIN_USERNAME=.*$', 'QI_ADMIN_USERNAME=admin')
    $text = [regex]::Replace($text, '(?m)^# QI_ADMIN_PASSWORD=.*$', "QI_ADMIN_PASSWORD=$adminPass")
    [IO.File]::WriteAllText($envPath, $text, (New-Object System.Text.UTF8Encoding($false)))

    Write-Host ''
    Write-Host '============================================================' -ForegroundColor Yellow
    Write-Host ' Admin account created: admin'
    Write-Host " Admin password: $adminPass"
    Write-Host ' Save this password now. It is also stored in .env (gitignored).'
    Write-Host ' Admin URL: /admin/login'
    Write-Host '============================================================' -ForegroundColor Yellow
    Write-Host ''
}

function Set-FirewallRule {
    param([int]$ServicePort, [bool]$AllowPublic, [bool]$Disabled)
    if ($Disabled) {
        Write-Host '[firewall] Skipped (-SkipFirewall).'
        return
    }
    $ruleName = "Jingyu TCP $ServicePort"
    $existing = Get-NetFirewallRule -DisplayName $ruleName -ErrorAction SilentlyContinue
    if ($existing) {
        if ($AllowPublic) {
            Set-NetFirewallRule -DisplayName $ruleName -Profile Any -Enabled True -Action Allow | Out-Null
            Write-Host "[firewall] Rule updated: $ruleName (profile: Any)."
        } else {
            Write-Host "[firewall] Rule already exists: $ruleName"
        }
        return
    }
    $profile = 'Private,Domain'
    if ($AllowPublic) { $profile = 'Any' }
    New-NetFirewallRule -DisplayName $ruleName -Direction Inbound -Protocol TCP -LocalPort $ServicePort -Action Allow -Profile $profile | Out-Null
    Write-Host "[firewall] Opened TCP $ServicePort (profile: $profile)."
    if (-not $AllowPublic) {
        Write-Host '[firewall] For a cloud VM/public IP, rerun with -AllowPublicFirewall (or use an HTTPS reverse proxy).'
    }
}

function Wait-HttpOk {
    param([string]$Url, [int]$TimeoutSeconds = 30)
    for ($i = 0; $i -lt $TimeoutSeconds; $i++) {
        try {
            $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 5
            if ($response.StatusCode -eq 200) { return $true }
        } catch {
            # Service may still be starting.
        }
        Start-Sleep -Seconds 1
    }
    return $false
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
$InstallDir = [IO.Path]::GetFullPath($InstallDir)

if (-not (Test-IsAdministrator)) {
    throw 'Please run this script in PowerShell as Administrator (right-click -> Run as administrator).'
}

if ($SkipPrerequisites) {
    Refresh-SessionPath
    Write-Host '[prereq] Skipped installation; checking existing tools...'
    if (-not (Test-GitReady)) { throw 'git is not available. Remove -SkipPrerequisites or install Git first.' }
    if (-not (Test-PythonReady)) { throw 'Python 3.11+ is not available. Remove -SkipPrerequisites or install Python first.' }
    if (-not (Test-NodeReady)) { throw 'Node.js 18+ / npm is not available. Remove -SkipPrerequisites or install Node.js first.' }
} else {
    Ensure-Git
    Ensure-Python
    Ensure-Node
}

Write-Host ''
Write-Host '[1/7] Fetch repository...'
Get-Repo -Directory $InstallDir -GitBranch $Branch -Url $RepoUrl

Write-Host ''
Write-Host '[2/7] Prepare Python virtual environment...'
$venvDir = Join-Path $InstallDir '.venv'
$venvPython = Join-Path $venvDir 'Scripts\python.exe'
if (-not (Test-Path $venvPython)) {
    Push-Location $InstallDir
    try {
        & python -m venv $venvDir
        if ($LASTEXITCODE -ne 0) { throw 'python -m venv failed.' }
    } finally {
        Pop-Location
    }
}
if (-not (Test-Path $venvPython)) { throw "Virtual environment was not created at $venvDir." }

Write-Host ''
Write-Host '[3/7] Install backend dependencies...'
& $venvPython -m pip install --upgrade pip --disable-pip-version-check
if ($LASTEXITCODE -ne 0) { throw 'pip upgrade failed.' }
& $venvPython -m pip install -r (Join-Path $InstallDir 'requirements.txt') --disable-pip-version-check
if ($LASTEXITCODE -ne 0) { throw 'pip install -r requirements.txt failed.' }

Write-Host ''
Write-Host '[4/7] Prepare .env...'
Initialize-EnvFile -Directory $InstallDir -VenvPython $venvPython -ServicePort $Port

Write-Host ''
Write-Host '[5/7] Install frontend dependencies and build...'
$frontendDir = Join-Path $InstallDir 'frontend'
Push-Location $frontendDir
try {
    # Lockfile is pinned to the official registry; npm 12 blocks mismatched
    # third-party tarball hosts (EALLOWREMOTE), so keep registry aligned.
    & npm.cmd ci --registry=https://registry.npmjs.org --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) { throw 'npm ci failed.' }
} finally {
    Pop-Location
}
Push-Location $InstallDir
try {
    & $venvPython start.py build
    if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed.' }
} finally {
    Pop-Location
}

Write-Host ''
Write-Host '[6/7] Firewall and service...'
Set-FirewallRule -ServicePort $Port -AllowPublic ([bool]$AllowPublicFirewall) -Disabled ([bool]$SkipFirewall)

if ($NoStart) {
    Write-Host '[service] Skipped start (-NoStart).'
} else {
    Push-Location $InstallDir
    try {
        & $venvPython start.py restart
        if ($LASTEXITCODE -ne 0) { throw 'start.py restart failed.' }
    } finally {
        Pop-Location
    }
    $serviceUrl = "http://127.0.0.1:$Port/api/music"
    if (-not (Wait-HttpOk -Url $serviceUrl -TimeoutSeconds 30)) {
        throw "Service did not return HTTP 200 at $serviceUrl. Check log: $(Join-Path $InstallDir 'logs\healing.log')"
    }
    Write-Host "[service] HTTP 200 verified: $serviceUrl"
}

Write-Host ''
Write-Host '[7/7] Deployment complete.'
Write-Host "  Directory : $InstallDir"
Write-Host "  Frontend  : http://127.0.0.1:$Port/"
Write-Host "  Admin     : http://127.0.0.1:$Port/admin/login"
Write-Host "  Logs      : $(Join-Path $InstallDir 'logs\healing.log')"
Write-Host "  Update    : .\deploy.ps1 -SkipPrerequisites -SkipFirewall"
Write-Host '  Note      : Existing .env and data\healing.db were not overwritten.'
