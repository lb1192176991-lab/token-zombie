# Native Windows checks: PowerShell + plain `python`, no Git Bash, no PYTHONUTF8, no test shim.
# Runs in CI on windows-latest BEFORE the Git Bash shim step. Exit 1 on any failure.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$bin = Join-Path $root 'bin'
Remove-Item Env:PYTHONUTF8 -ErrorAction SilentlyContinue
Remove-Item Env:HOME -ErrorAction SilentlyContinue
$t = Join-Path ([IO.Path]::GetTempPath()) ("tzwin-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $t | Out-Null
$env:USERPROFILE = $t   # Python's expanduser('~') reads USERPROFILE on Windows
$script:fail = 0; $script:pass = 0
$uni = 'caf' + [char]0xE9 + ' ' + [char]0x2192 + ' done'   # e-acute and an arrow: outside cp1252? arrow is.

function Run($name, $stdin, [string[]]$pyargs, $expect, [int[]]$codes = @(0)) {
  $psi = New-Object Diagnostics.ProcessStartInfo 'python'
  foreach ($a in $pyargs) { [void]$psi.ArgumentList.Add($a) }
  $psi.RedirectStandardInput = $true; $psi.RedirectStandardOutput = $true; $psi.RedirectStandardError = $true
  $psi.UseShellExecute = $false; $psi.WorkingDirectory = $t
  $psi.StandardInputEncoding = [Text.UTF8Encoding]::new($false)
  $p = [Diagnostics.Process]::Start($psi)
  if ($stdin) { $p.StandardInput.Write($stdin) }; $p.StandardInput.Close()
  $out = $p.StandardOutput.ReadToEnd(); $err = $p.StandardError.ReadToEnd(); $p.WaitForExit()
  $ok = ($codes -contains $p.ExitCode) -and ($err -notmatch 'Traceback') -and (-not $expect -or $out -match $expect)
  if ($ok) { $script:pass++; "PASS $name" } else { $script:fail++; "FAIL $name (exit $($p.ExitCode))"; $err.Substring(0, [Math]::Min(800, $err.Length)); "  stdout tail:"; ($out -split "`n" | Select-Object -Last 15) -join "`n" }
}

$ps = '{"hook_event_name":"UserPromptSubmit","session_id":"w1","cwd":"' + ($t -replace '\\','\\') + '","prompt":"' + $uni + '"}'
$ss = '{"hook_event_name":"SessionStart","session_id":"w1","source":"startup","cwd":"' + ($t -replace '\\','\\') + '"}'
Run 'session start hook' $ss @((Join-Path $bin 'tz-start.py')) ''
Run 'prompt hook with non-ASCII prompt' $ps @((Join-Path $bin 'tz-guard.py')) ''
Run 'tz doctor' '' @((Join-Path $bin 'tz'), 'doctor') 'tz.db|ledger'
$log = Join-Path $t 'chain.log'
Run 'logchain append non-ASCII' '' @((Join-Path $bin 'tzlogchain.py'), 'append', $log, $uni) 'caf'
Run 'logchain verify' '' @((Join-Path $bin 'tzlogchain.py'), 'verify', $log) 'chain ok'
Run 'ledger check (exit 1 = an item lacks evidence, e.g. proof in git-ignored handoffs/)' '' @((Join-Path $bin 'tzledger.py')) 'No/partial evidence' @(0, 1)

Set-Location $root; Remove-Item -Recurse -Force $t -ErrorAction SilentlyContinue
if (Test-Path $t) { $script:fail++; "FAIL temp dir left behind" } else { $script:pass++; "PASS temp dir removed" }
"win_native: pass $script:pass fail $script:fail"
if ($script:fail) { exit 1 }
