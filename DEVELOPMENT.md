# Running from source on Windows x64

The two folders are independent snapshots of the editions shipped with this beta. Use **Wayfinder Public** for Community or **Wayfinder Connected** for the optional PoB trade panel. Both require a trusted local English PoB 2 installation. Development and distribution used Python 3.14.11 x64.

## Set up the runtime

From the repository root in PowerShell, select one edition. The following commands download the official [CPython embedded distribution](https://www.python.org/downloads/release/python-31411/), verify the archive and enable local imports. Use a clean checkout.

```powershell
$edition = 'Wayfinder Connected'
$zip = Join-Path $env:TEMP 'python-3.14.11-embed-amd64.zip'
Invoke-WebRequest 'https://www.python.org/ftp/python/3.14.11/python-3.14.11-embed-amd64.zip' -OutFile $zip
$expected = '52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964'
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) { throw 'Runtime checksum mismatch' }
Set-Location -LiteralPath $edition
Expand-Archive -LiteralPath $zip -DestinationPath runtime
Add-Content -LiteralPath runtime\python314._pth -Encoding ascii -Value "`r`n..\app"
.\runtime\python.exe -B -X utf8 tests\check.py -v
if (Test-Path tests\test_bridge.py) { .\runtime\python.exe -B -X utf8 tests\test_bridge.py -v }
if (Test-Path tests\test_location.py) { .\runtime\python.exe -B -X utf8 tests\test_location.py -v }
.\runtime\python.exe -B -X utf8 app\server.py
```

The local interface uses port 48957 for Community and 48958 for Connected. Keep the server on loopback. Full packages include the modified portable PoB. Lite reuses the player’s installed PoB and includes the reversible panel installer. Exclude caches, account details, saves, local settings, clipboard data, backups and logs.

## Testing

The offline checks use synthetic items. They do not contact the market, use a real clipboard or patch an installed PoB. Test panel installation and recovery only on a disposable copy of the supported version. Never bypass the panel digest check when PoB changes.

## Package Connected Lite on Windows

Lite is the primary download. Use the verified Python ZIP above and Python 3.11 or later. From the repository root run the following command.

~~~powershell
python -B package_lite.py python-3.14.11-embed-amd64.zip Release
~~~

The Lite packager shares the Full file list and omits the PoB directory. Run the offline tests in the extracted package. For installation, transfer and restore tests use a disposable copy of stock PoB. The portable-only tests skip when PoB is absent.

## Package Connected Full on Windows

Use a clean checkout and Python 3.11 or later. From the repository root, run the packaging script with the official [Python 3.14.11 embedded x64 ZIP](https://www.python.org/ftp/python/3.14.11/python-3.14.11-embed-amd64.zip), the [PoB 2 v0.28.0 portable ZIP](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/releases/download/v0.28.0/PathOfBuildingCommunity-PoE2-Portable.zip) and the output folder.

~~~powershell
python -B package_connected.py python-3.14.11-embed-amd64.zip PathOfBuildingCommunity-PoE2-Portable.zip Release
~~~

Both archives are mandatory and pinned by SHA-256. The packager uses an explicit file list, applies the verified trade panel, reads back every file, checks all three buttons and emits a ZIP and checksum. Never build a release from a used PoB directory. When updating PoB, review licensing, executable, stock and patched panel hashes, update the pins and test again.

Extract the Windows ZIP to a fresh folder. From its Wayfinder Connected folder run all checks including the portable integration tests.

~~~powershell
Get-ChildItem tests/*.py | ForEach-Object {
    .\runtime\python.exe -B -X utf8 $_.FullName -v
    if ($LASTEXITCODE) { throw "Test failed" }
}
~~~
