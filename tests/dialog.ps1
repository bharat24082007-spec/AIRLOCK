# Invoke only controls owned by a browser running the current disposable AIRLOCK profile.
param([Parameter(Mandatory)][string]$Fixture, [switch]$Paste, [switch]$Edge, [switch]$OpenTestFile)
$ErrorActionPreference='Stop'
if ($Fixture -notmatch '^[a-f0-9]{16}$') { throw "Invalid fixture" }
$folder=Join-Path $env:LOCALAPPDATA "AIRLOCK-test-$Fixture"
$profile=Join-Path $folder 'profile'
$extension=Join-Path $folder 'extension'
if (-not (Test-Path -LiteralPath "$extension\manifest.json")) { throw 'Missing extension' }
$selection=$extension
$confirmName="Select Folder"
if ($OpenTestFile) {
  $selection=Join-Path $folder "AIRLOCK generated selection.txt"
  if (!(Test-Path -LiteralPath $selection -PathType Leaf)) {throw "Missing generated file"}
  $confirmName="Open"
}
$executable=if ($Edge) {'msedge.exe'} else {'chrome.exe'}
$owned=@(Get-CimInstance Win32_Process -Filter "Name='$executable'" | Where-Object {
  $_.CommandLine -and $_.CommandLine.Contains("--user-data-dir=$profile") -and $_.CommandLine -notmatch ' --type='
})
if ($owned.Count -ne 1) { throw 'Ambiguous browser process' }
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$ae=[Windows.Automation.AutomationElement]
$desc=[Windows.Automation.TreeScope]::Descendants
$match=New-Object Windows.Automation.PropertyCondition($ae::ProcessIdProperty,[int]$owned[0].ProcessId)
# The disposable browser can finish presenting its picker after the first UIA query.
$until=[DateTime]::UtcNow.AddSeconds(4)
do {
$windows=$ae::RootElement.FindAll([Windows.Automation.TreeScope]::Children,$match)
foreach($win in $windows) {
  if ($Paste) {
    try {
      $items=$win.FindAll($desc,[Windows.Automation.Condition]::TrueCondition)
      foreach($item in $items) {
        if ($item.Current.Name -match '^Paste(\s+Ctrl\+V)?$') {
          $item.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke()
          Write-Output "Invoked native Paste"
          exit 0
        }
      }
    } catch { Write-Output "Menu not accessible on $($win.Current.ClassName)" }
    continue
  }
  $dialogs=@($win)+@($win.FindAll($desc,(New-Object Windows.Automation.PropertyCondition($ae::ClassNameProperty,'#32770'))))
  foreach ($dialog in $dialogs) {
    if ($dialog.Current.ClassName -ne '#32770') {continue}
    if ($dialog.Current.ProcessId -ne $owned[0].ProcessId) {
      $owner=Get-CimInstance Win32_Process -Filter "ProcessId=$($dialog.Current.ProcessId)"
      if ($owner.Name -ne $executable -or $owner.ParentProcessId -ne $owned[0].ProcessId) {continue}
    }
    $edit=$dialog.FindAll($desc,(New-Object Windows.Automation.PropertyCondition($ae::AutomationIdProperty,'1152'))) |
      Where-Object {$_.Current.ClassName -eq 'Edit' -and !$_.Current.IsOffscreen -and $_.Current.NativeWindowHandle -ne 0} |
      Select-Object -First 1
    $ok=$dialog.FindAll($desc,(New-Object Windows.Automation.PropertyCondition($ae::AutomationIdProperty,'1'))) |
      Where-Object {$_.Current.Name -eq $confirmName -and $_.Current.ClassName -eq 'Button'} |
      Select-Object -First 1
    if ($edit -and $ok) {
      # Windows exposes no UIA ValuePattern on this standard folder picker.
      Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class TestFolderPicker {
  [DllImport("user32.dll")]
  public static extern IntPtr GetDlgItem(IntPtr parent, int id);
  [DllImport("user32.dll")]
  public static extern IntPtr GetAncestor(IntPtr child, uint flag);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)]
  public static extern IntPtr SendMessageTimeout(IntPtr edit, uint message, IntPtr reserved,
      string folder, uint flags, uint timeout, out IntPtr result);
}
'@
      $result=[IntPtr]::Zero
      $sent=[TestFolderPicker]::SendMessageTimeout($edit.Current.NativeWindowHandle,12,0,$selection,2,2000,[ref]$result)
      if (!$sent -or !$result) {throw "Could not fill disposable picker"}
      $button=[TestFolderPicker]::GetDlgItem($dialog.Current.NativeWindowHandle,1)
      if ($button -eq [IntPtr]::Zero) {
        $picker=[TestFolderPicker]::GetAncestor($edit.Current.NativeWindowHandle,2)
        $button=[TestFolderPicker]::GetDlgItem($picker,1)
      }
      if ($button -eq [IntPtr]::Zero) {
        $ok.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke()
      } else {
        $clicked=[TestFolderPicker]::SendMessageTimeout($button,245,0,$null,2,4000,[ref]$result)
        if (!$clicked) {throw "Picker did not confirm"}
      }
      if ($OpenTestFile) { Write-Output 'Selected generated file through native Windows Open dialog' }
      else { Write-Output 'Selected isolated extension in Load unpacked' }
      exit 0
    }

  }
}
Start-Sleep -Milliseconds 220
} while ([DateTime]::UtcNow -lt $until)
Write-Output 'No matching dialog or menu'
exit 1
