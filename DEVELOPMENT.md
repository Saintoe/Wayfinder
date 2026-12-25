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

The local interface uses port 48957 for Community and 48958 for Connected. Keep the server on loopback. To build a portable distribution include the edition's app, tests, runtime, readme and launcher, with the Python and PoB notices intact. Exclude caches, account details, saves, local settings, clipboard data, backups and logs.

## Testing

The offline checks use synthetic items. They do not contact the market, use a real clipboard or patch an installed PoB. Test panel installation and recovery only on a disposable copy of the supported version. Never bypass the panel digest check when PoB changes.
