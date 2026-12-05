#!/usr/bin/env python3
"""Read-only Windows hardware snapshot. No serials, usernames, installed-app lists, or secrets."""
from __future__ import annotations

import json
import subprocess
import sys

POWERSHELL = r"""
$ErrorActionPreference = 'Stop'
$os = Get-CimInstance Win32_OperatingSystem
$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
$ram = (Get-CimInstance Win32_PhysicalMemory | Measure-Object -Property Capacity -Sum).Sum
$ramGb = $null
if ($ram) { $ramGb = [math]::Round($ram / 1GB, 1) }

$gpus = @(Get-CimInstance Win32_VideoController | ForEach-Object {
  $memoryGb = $null
  if ($_.AdapterRAM) { $memoryGb = [math]::Round($_.AdapterRAM / 1GB, 2) }
  [pscustomobject]@{ Name = $_.Name; AdapterRAM_GB = $memoryGb }
})
$disks = @(Get-CimInstance Win32_DiskDrive | ForEach-Object {
  $sizeGb = $null
  if ($_.Size) { $sizeGb = [math]::Round($_.Size / 1GB, 1) }
  [pscustomobject]@{ Model = $_.Model; Size_GB = $sizeGb; Interface = $_.InterfaceType }
})
[pscustomobject]@{
  OS = "$($os.Caption) (build $($os.BuildNumber))"
  CPU = $cpu.Name
  CPU_Cores = $cpu.NumberOfCores
  CPU_LogicalProcessors = $cpu.NumberOfLogicalProcessors
  RAM_GB = $ramGb
  GPUs = $gpus
  PhysicalDisks = $disks
} | ConvertTo-Json -Depth 5 -Compress
"""


def collect() -> dict:
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", POWERSHELL],
        capture_output=True, text=True, timeout=30, check=True,
    )
    data = json.loads(result.stdout)
    if not isinstance(data, dict):
        raise ValueError("PowerShell returned an unexpected diagnostics format.")
    return data


def main() -> int:
    if sys.platform != "win32":
        print("PC diagnostics are currently supported on Windows only.", file=sys.stderr)
        return 1
    try:
        print(json.dumps(collect(), ensure_ascii=False, indent=2))
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError, ValueError) as exc:
        print(f"Could not collect PC diagnostics: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
