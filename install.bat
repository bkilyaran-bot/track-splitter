@echo off
echo ============================================
echo   Track Splitter - Setup
echo ============================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found.
    echo Please install Python 3.10+ from https://python.org
    pause
    exit /b 1
)

echo [1/5] Creating virtual environment...
if exist venv rmdir /s /q venv
python -m venv venv
call venv\Scripts\activate.bat

echo [2/5] Upgrading pip and clearing cache...
python -m pip install --upgrade pip --quiet
pip cache purge >nul 2>&1

echo [3/5] Installing PyTorch CPU (large download ~800MB, please wait)...
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
if errorlevel 1 (
    echo Retrying without index URL...
    pip install torch torchaudio
)

echo [4/5] Installing core packages...
pip install flask demucs librosa scipy numpy
if errorlevel 1 ( echo FAILED installing core packages & pause & exit /b 1 )

echo [5/6] Installing extra packages...
pip install yt-dlp mutagen pyacoustid musicbrainzngs essentia
if errorlevel 1 ( echo FAILED installing extra packages & pause & exit /b 1 )

echo [6/6] Downloading ffmpeg and fpcalc...
if not exist ffmpeg mkdir ffmpeg

powershell -Command "& { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; [Net.ServicePointManager]::ServerCertificateValidationCallback = { $true }; $url='https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip'; $zip='ffmpeg.zip'; Write-Host 'Downloading ffmpeg...'; (New-Object Net.WebClient).DownloadFile($url,$zip); Write-Host 'Extracting...'; Add-Type -AssemblyName System.IO.Compression.FileSystem; $z=[IO.Compression.ZipFile]::OpenRead($zip); foreach($e in $z.Entries){ if($e.Name -match '^(ffmpeg|ffprobe)\.exe$'){ [IO.Compression.ZipFileExtensions]::ExtractToFile($e,'ffmpeg\'+$e.Name,$true) } }; $z.Dispose(); Remove-Item $zip -Force }"
if not exist ffmpeg\ffmpeg.exe ( echo WARNING: ffmpeg download failed. Trying alternate source...
  powershell -Command "& { [Net.ServicePointManager]::ServerCertificateValidationCallback={$true}; $url='https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip'; (New-Object Net.WebClient).DownloadFile($url,'ffmpeg2.zip'); Add-Type -AssemblyName System.IO.Compression.FileSystem; $z=[IO.Compression.ZipFile]::OpenRead('ffmpeg2.zip'); foreach($e in $z.Entries){ if($e.Name -match '^(ffmpeg|ffprobe)\.exe$'){ [IO.Compression.ZipFileExtensions]::ExtractToFile($e,'ffmpeg\'+$e.Name,$true) } }; $z.Dispose(); Remove-Item ffmpeg2.zip -Force }"
)

powershell -Command "& { [Net.ServicePointManager]::ServerCertificateValidationCallback={$true}; $url='https://github.com/acoustid/chromaprint/releases/download/v1.5.1/chromaprint-fpcalc-1.5.1-windows-x86_64.zip'; (New-Object Net.WebClient).DownloadFile($url,'fpcalc.zip'); Add-Type -AssemblyName System.IO.Compression.FileSystem; $z=[IO.Compression.ZipFile]::OpenRead('fpcalc.zip'); foreach($e in $z.Entries){ if($e.Name -eq 'fpcalc.exe'){ [IO.Compression.ZipFileExtensions]::ExtractToFile($e,'fpcalc.exe',$true) } }; $z.Dispose(); Remove-Item fpcalc.zip -Force }" >nul 2>&1
if not exist fpcalc.exe ( echo WARNING: fpcalc download failed - song ID will use filename only )

echo.
echo ============================================
echo   Setup complete!
echo   Run start.bat to launch the app.
echo ============================================
pause
