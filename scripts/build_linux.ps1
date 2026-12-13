# Builds the Linux .deb (Ubuntu 22.04+ / Debian 12+) from Windows through Docker.
#   powershell -ExecutionPolicy Bypass -File scripts\build_linux.ps1
# Output: dist\curator_<ver>_amd64.deb and dist\Curator-<ver>-linux-amd64.tar.gz
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
docker build -t curator-linux-build (Join-Path $root "packaging\linux")
if ($LASTEXITCODE) { exit $LASTEXITCODE }
# The build runs on a copy inside the container: Windows bind mounts do not keep Unix permissions.
docker run --rm -v "${root}:/src" curator-linux-build sh -c @'
set -e
mkdir /work
tar -C /src --exclude=./build --exclude=./dist --exclude=./.git --exclude=./.vs --exclude=./.venv --exclude=./packaging/third_party -cf - . | tar -C /work -xf -
cd /work
python scripts/build_deb.py
mkdir -p /src/dist
cp dist/*.deb dist/*.tar.gz /src/dist/
'@
exit $LASTEXITCODE
