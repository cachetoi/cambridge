"""Build an additional Windows setup ZIP without altering the updater ZIP format."""
import hashlib
import zipfile
from pathlib import Path

START = """CAMBridge Windows setup
======================
1. Extract this entire ZIP (do not run from inside the ZIP).
2. Save your work and close all Fusion windows.
3. Double-click Install-CAMBridge.cmd, review the destination, and type INSTALL.
4. Open Fusion, open a design, find Design > Utilities (or Tools) >
   Add-Ins > Scripts and Add-Ins. Select CAMBridge in Add-Ins and Run.
5. Switch to Manufacture for CAM commands.

No admin rights, Python installation or PowerShell execution-policy change is
required on a standard Windows installation. Managed device policies may block
the launcher; if so, ask your administrator or use the documented manual copy
method. This experimental installer has not been validated in live Fusion.

For future updates, download the newest Windows setup ZIP and repeat these
steps. Any existing installation is retained under the API/CAMBridge-backups
folder. Do not delete backups until the new version works.
Verify the ZIP's SHA-256 against the matching published .sha256 asset.
"""

# The generated .cmd invokes ordinary inline PowerShell commands, not a .ps1
# file or ExecutionPolicy Bypass. All data values are fixed or generated hashes.
SCRIPT = r"""
$ErrorActionPreference='Stop';
function Assert-Closed { if (Get-Process | Where-Object { $_.ProcessName -match 'fusion' }) { throw 'Close Fusion completely and try again.' } };
function Assert-Plain($p) { if ((Test-Path -LiteralPath $p) -and ((Get-Item -LiteralPath $p -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw ('Linked or redirected path rejected: '+$p) } };
function Assert-Payload($folder) { foreach($n in $hashes.Keys) { $f=Join-Path $folder $n; Assert-Plain $f; if (!(Test-Path -LiteralPath $f -PathType Leaf)) { throw ('Missing: '+$n) }; if ((Get-FileHash -LiteralPath $f -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hashes[$n]) { throw ('File verification failed: '+$n) } } };
$source=Join-Path $env:CAMBRIDGE_SETUP_DIR 'CAMBridge';
$api=Join-Path $env:APPDATA 'Autodesk\Autodesk Fusion 360\API';
$addins=Join-Path $api 'AddIns';
$target=Join-Path $addins 'CAMBridge';
$backups=Join-Path $api 'CAMBridge-backups';
$lock=Join-Path $addins '.CAMBridge-update.lock';
$stage=$null;
$backup=$null;
$locked=$false;
try {
Assert-Closed;
Assert-Plain $source;
Assert-Payload $source;
foreach($p in @($api,$addins,$target,$backups)) { Assert-Plain $p };
$ancestor=Get-Item -LiteralPath $env:APPDATA;
while($ancestor) { if (Test-Path -LiteralPath (Join-Path $ancestor.FullName '.git')) { throw 'Refusing to install inside a Git working tree.' }; $ancestor=$ancestor.Parent };
if (Test-Path -LiteralPath $target) {
if (!(Test-Path -LiteralPath $target -PathType Container) -or !(Test-Path -LiteralPath (Join-Path $target 'CAMBridge.py') -PathType Leaf)) { throw 'Destination is not a recognized CAMBridge installation.' };
Assert-Plain (Join-Path $target 'CAMBridge.manifest');
$old=Get-Content -LiteralPath (Join-Path $target 'CAMBridge.manifest') -Raw | ConvertFrom-Json;
if ($old.autodeskProduct -ne 'Fusion360' -or $old.type -ne 'addin') { throw 'Unrecognized existing manifest.' };
if ([version]$old.version -gt [version]$release) { throw 'A newer version is already installed.' };
Write-Host ('Existing version: '+$old.version+' (will be backed up)');
};
Write-Host ('CAMBridge '+$release+' will be installed in:');
Write-Host $target;
Write-Host 'Save your work. Make sure Fusion is closed. Type INSTALL to approve:';
if ([Console]::ReadLine() -cne 'INSTALL') { Write-Host 'Cancelled. No installation files changed.'; exit 0 };
Assert-Closed;
New-Item -ItemType Directory -Path $addins -Force | Out-Null;
New-Item -ItemType Directory -Path $lock -ErrorAction Stop | Out-Null;
$locked=$true;
New-Item -ItemType Directory -Path $addins,$backups -Force | Out-Null;
foreach($p in @($api,$addins,$target,$backups)) { Assert-Plain $p };
if (Test-Path -LiteralPath $target) { Assert-Plain (Join-Path $target 'CAMBridge.manifest'); $current=Get-Content -LiteralPath (Join-Path $target 'CAMBridge.manifest') -Raw | ConvertFrom-Json; if (!(Test-Path -LiteralPath (Join-Path $target 'CAMBridge.py') -PathType Leaf) -or $current.autodeskProduct -ne 'Fusion360' -or $current.type -ne 'addin' -or [version]$current.version -gt [version]$release) { throw 'Destination changed or is unrecognized.' } };
$id=[guid]::NewGuid().ToString('N');
$stage=Join-Path $api ('.CAMBridge-stage-'+$id);
New-Item -ItemType Directory -Path $stage | Out-Null;
foreach($n in $hashes.Keys) { Copy-Item -LiteralPath (Join-Path $source $n) -Destination (Join-Path $stage $n) };
Assert-Payload $stage;
Assert-Closed;
if (Test-Path -LiteralPath $target) {
$backup=Join-Path $backups ('CAMBridge-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+$id);
Move-Item -LiteralPath $target -Destination $backup;
};
try { Move-Item -LiteralPath $stage -Destination $target } catch { if ($backup -and !(Test-Path -LiteralPath $target)) { Move-Item -LiteralPath $backup -Destination $target }; throw };
Write-Host 'CAMBridge installed. Open Fusion and run CAMBridge from Scripts and Add-Ins.';
if ($backup) { Write-Host ('Previous version saved at: '+$backup) };
} catch {
Write-Host ('Installation stopped: '+$_.Exception.Message) -ForegroundColor Red;
if ($backup -and (Test-Path -LiteralPath $backup)) { Write-Host ('Backup retained at: '+$backup) };
exit 1;
} finally {
if ($stage -and (Test-Path -LiteralPath $stage)) { Remove-Item -LiteralPath $stage -Recurse -Force };
if ($locked) { Remove-Item -LiteralPath $lock -Force };
}
"""

def launcher(version, payload):
    pairs = ";".join("'" + name + "'='" + hashlib.sha256(raw).hexdigest() + "'" for name, raw in sorted(payload.items()))
    command = "$hashes=@{" + pairs + "};$release='" + version + "'; " + " ".join(line.strip() for line in SCRIPT.splitlines() if line.strip())
    # No embedded double quotes or % expansion in inline program.
    assert '"' not in command and '%' not in command
    line = '%SystemRoot%\\System32\\WindowsPowerShell\\v1.0\\powershell.exe -NoProfile -Command "& { ' + command + ' }"'
    assert len(line) < 7900, "cmd.exe command length"
    return ("@echo off\r\nsetlocal DisableDelayedExpansion\r\n"
            'set "CAMBRIDGE_SETUP_DIR=%~dp0"\r\n' + line + "\r\n"
            'set "RESULT=%ERRORLEVEL%"\r\necho.\r\npause\r\nexit /b %RESULT%\r\n').encode("ascii")

def package_windows(output, version, payload):
    archive = Path(output) / ("CAMBridge-v" + version + "-windows-setup.zip")
    files = {"Install-CAMBridge.cmd": launcher(version, payload),
             "START-HERE.txt": START.encode("utf-8"),
             **{"CAMBridge/" + name: raw for name, raw in payload.items()}}
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for name, raw in sorted(files.items()):
            info = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))
            info.external_attr = (0o100644 << 16)
            z.writestr(info, raw, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert {name: z.read(name) for name in z.namelist()} == files
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    Path(str(archive) + ".sha256").write_text(digest + "  " + archive.name + "\n", encoding="ascii")
    return archive
