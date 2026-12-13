# Build environment for the Linux .deb (Ubuntu 22.04 base: glibc 2.35, so the
# binaries run on Ubuntu 22.04+ and Debian 12+). Used by scripts/build_linux.ps1.
FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
        software-properties-common gpg-agent ca-certificates binutils dpkg-dev fakeroot \
    && add-apt-repository -y ppa:deadsnakes/ppa \
    && apt-get update && apt-get install -y --no-install-recommends \
        python3.12 python3.12-venv python3.12-dev \
        libgl1 libegl1 libxkbcommon0 libxkbcommon-x11-0 libfontconfig1 libdbus-1-3 \
        libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-randr0 \
        libxcb-render-util0 libxcb-shape0 libxcb-xinerama0 libxcb-xkb1 libglib2.0-0 \
        libpulse0 \
    && rm -rf /var/lib/apt/lists/*

RUN python3.12 -m venv /opt/venv
ENV PATH=/opt/venv/bin:$PATH
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir "pyinstaller>=6.5" "PySide6>=6.6" "mutagen>=1.47" "numpy>=1.26" \
        "requests>=2.31" "send2trash>=1.8" "platformdirs>=4.0"

WORKDIR /src
