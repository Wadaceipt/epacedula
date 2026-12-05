$ErrorActionPreference = 'Stop'
$project = 'C:\Users\Darrell Cabañal\OneDrive\Desktop\Aziz 2027\Programming\Attendance Systems\ePACedula'
$demo = Join-Path $project 'tmp\clickable-epacedula-demo'
$python = Join-Path $project '.venv\Scripts\python.exe'
$env:DATABASE_URL = 'sqlite:///C:/Users/Darrell Cabañal/OneDrive/Desktop/Aziz 2027/Programming/Attendance Systems/ePACedula/tmp/clickable-epacedula-demo/demo.sqlite'
$env:SECRET_KEY = 'epacedula-local-demo-' + [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
$keyBytes = [byte[]]::new(32)
$random = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$random.GetBytes($keyBytes)
$random.Dispose()
$env:TOKEN_ENCRYPTION_KEY = [Convert]::ToBase64String($keyBytes)
$env:UPLOAD_FOLDER = Join-Path $demo 'uploads'
$env:BASE_URL = 'http://127.0.0.1:5000'
$stdout = Join-Path $demo 'server.out.log'
$stderr = Join-Path $demo 'server.err.log'

$process = Start-Process -FilePath $python `
    -ArgumentList @('tmp\clickable-epacedula-demo\run_demo.py') `
    -WorkingDirectory $project `
    -WindowStyle Hidden `
    -PassThru `
    -RedirectStandardOutput $stdout `
    -RedirectStandardError $stderr

$process.Id | Set-Content -LiteralPath (Join-Path $demo 'server.pid')
$ready = $false
for ($attempt = 0; $attempt -lt 20; $attempt++) {
    Start-Sleep -Seconds 1
    try {
        $response = Invoke-WebRequest -Uri 'http://127.0.0.1:5000/' -UseBasicParsing -TimeoutSec 2
        if ($response.StatusCode -eq 200) {
            $ready = $true
            break
        }
    } catch {
    }
}

if (-not $ready) {
    if (Test-Path -LiteralPath $stderr) {
        Get-Content -LiteralPath $stderr -Tail 80
    }
    throw 'The local ePACedula demo did not start successfully.'
}

Write-Output "DEMO_URL http://127.0.0.1:5000/"
Write-Output "SERVER_PID $($process.Id)"
Write-Output "ISOLATED_DATABASE $(Join-Path $demo 'demo.sqlite')"
