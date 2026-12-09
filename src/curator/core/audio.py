"""Audio decoding and signal analysis: content hash, fingerprint, waveform,
spectral cut-off.

WAV files are decoded natively; everything else goes through ffmpeg (run as a
separate process, never linked).
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import subprocess
import wave
from pathlib import Path

import numpy as np

from curator.core.paths import is_safe_local_path

FP_RATE = 11025
_BASE_FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_BELOW_NORMAL = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
_NOWIN = _BASE_FLAGS | _BELOW_NORMAL


def set_performance(high: bool) -> None:
    """High performance: decoders at normal priority. Balanced: below normal,
    so the computer stays responsive during long analyses."""
    global _NOWIN
    _NOWIN = _BASE_FLAGS | (0 if high else _BELOW_NORMAL)


class DecodeError(RuntimeError):
    pass


def _local_input(path: str) -> str:
    if not is_safe_local_path(path) or not os.path.isfile(path):
        raise DecodeError(f"not a local file: {path}")
    return os.path.abspath(path)


# -- decoding --------------------------------------------------------------
def _read_wav(path: str) -> tuple[np.ndarray, int]:
    with wave.open(path, "rb") as w:
        ch, width, rate, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if width == 1:
        a = (np.frombuffer(raw, np.uint8).astype(np.float32) - 128) / 128
    elif width == 2:
        a = np.frombuffer(raw, "<i2").astype(np.float32) / 32768
    elif width == 3:
        b = np.frombuffer(raw, np.uint8).reshape(-1, 3)
        i = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16))
        i = np.where(i & 0x800000, i - 0x1000000, i)
        a = i.astype(np.float32) / 8388608
    elif width == 4:
        a = np.frombuffer(raw, "<i4").astype(np.float32) / 2147483648
    else:
        raise DecodeError(f"unsupported sample width {width}")
    return a.reshape(-1, ch), rate


def _resample(x: np.ndarray, src: int, dst: int) -> np.ndarray:
    if src == dst or len(x) == 0:
        return x
    n = int(len(x) * dst / src)
    # crude anti-alias: moving average before linear interpolation
    k = max(1, int(round(src / dst)))
    if k > 1:
        x = np.convolve(x, np.ones(k, np.float32) / k, mode="same")
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)


def decode_mono(path: str, rate: int, ffmpeg: str | None, seconds: float | None = None,
                start: float = 0.0) -> np.ndarray:
    """Decode to mono float32 at ``rate``."""
    if Path(path).suffix.lower() in (".wav", ".wave"):
        try:
            a, sr = _read_wav(path)
            a = a[int(start * sr):]
            if seconds:
                a = a[: int(seconds * sr)]
            return _resample(a.mean(axis=1).astype(np.float32), sr, rate)
        except (wave.Error, EOFError, DecodeError):
            pass  # e.g. float or extensible WAV: let ffmpeg handle it
    if not ffmpeg:
        raise DecodeError("ffmpeg not found")
    src = _local_input(path)
    cmd = [ffmpeg, "-v", "error", "-nostdin", "-protocol_whitelist", "file,pipe"]
    if start:
        cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", src, "-vn", "-ac", "1", "-ar", str(rate)]
    if seconds:
        cmd += ["-t", f"{seconds:.3f}"]
    cmd += ["-f", "f32le", "-"]
    try:
        r = subprocess.run(cmd, capture_output=True, stdin=subprocess.DEVNULL, timeout=600, creationflags=_NOWIN)
    except (OSError, subprocess.SubprocessError) as exc:
        raise DecodeError(str(exc)) from exc
    if r.returncode != 0 and not r.stdout:
        raise DecodeError(r.stderr.decode("utf-8", "replace").strip()[:300])
    return np.frombuffer(r.stdout, "<f4").copy()


def audio_hash(path: str, ffmpeg: str | None) -> str | None:
    """Hash of the decoded audio stream: identical audio with different tags
    gives the same value."""
    ext = Path(path).suffix.lower()
    if ext == ".flac":
        try:
            from mutagen.flac import FLAC
            md5 = FLAC(path).info.md5_signature
            if md5:
                return f"flacmd5:{md5:032x}"
        except Exception:
            pass
    if ext in (".wav", ".wave"):
        try:
            with wave.open(path, "rb") as w:
                h = hashlib.blake2b(digest_size=16)
                h.update(f"{w.getnchannels()}:{w.getsampwidth()}:{w.getframerate()}".encode())
                while chunk := w.readframes(65536):
                    h.update(chunk)
                return "pcm:" + h.hexdigest()
        except (wave.Error, EOFError):
            pass
    if not ffmpeg or not is_safe_local_path(path) or not os.path.isfile(path):
        return None
    try:
        r = subprocess.run(
            [ffmpeg, "-v", "error", "-nostdin", "-protocol_whitelist", "file,pipe",
             "-i", os.path.abspath(path), "-vn", "-map", "0:a:0",
             "-f", "hash", "-hash", "md5", "-"],
            capture_output=True, stdin=subprocess.DEVNULL, timeout=900, creationflags=_NOWIN,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    out = r.stdout.decode("ascii", "replace").strip()
    return f"dec:{out.split('=', 1)[-1]}" if out.startswith("MD5=") else None


def native_hash(path: str) -> str | None:
    """Audio hash available without decoding (FLAC MD5, WAV frames)."""
    ext = Path(path).suffix.lower()
    if ext == ".flac":
        try:
            from mutagen.flac import FLAC
            md5 = FLAC(path).info.md5_signature
            if md5:
                return f"flacmd5:{md5:032x}"
        except Exception:
            pass
    if ext in (".wav", ".wave"):
        try:
            with wave.open(path, "rb") as w:
                h = hashlib.blake2b(digest_size=16)
                h.update(f"{w.getnchannels()}:{w.getsampwidth()}:{w.getframerate()}".encode())
                while chunk := w.readframes(65536):
                    h.update(chunk)
                return "pcm:" + h.hexdigest()
        except (wave.Error, EOFError):
            pass
    return None


def container_problem(path: str) -> str | None:
    """Structural check for WAV/AIFF, whose decoders silently accept a cut
    file: a chunk that claims more bytes than the file holds means the file
    was truncated (interrupted copy or download)."""
    import struct
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            head = f.read(12)
            if head[:4] in (b"RIFF", b"RF64") and head[8:12] == b"WAVE":
                little, pos = True, 12
            elif head[:4] == b"FORM" and head[8:12] in (b"AIFF", b"AIFC"):
                little, pos = False, 12
            else:
                return None
            while pos + 8 <= size:
                f.seek(pos)
                hdr = f.read(8)
                cid = hdr[:4]
                n = struct.unpack("<I" if little else ">I", hdr[4:])[0]
                if cid in (b"data", b"SSND") and n not in (0, 0xFFFFFFFF) and pos + 8 + n > size:
                    return f"truncated: audio chunk declares {n} bytes, file has {size - pos - 8}"
                if cid in (b"data", b"SSND"):
                    return None
                pos += 8 + n + (n & 1)
    except (OSError, struct.error):
        return None
    return None


def decode_all(path: str, ffmpeg: str | None, *, want_hash: bool, want_mono: bool,
               spectral: tuple[float, float] | None) -> dict:
    """One decoding pass that yields everything the analysis needs:
    'hash' (MD5 of decoded audio), 'mono' (11 025 Hz float32) and
    'spectral' (native-rate mono segment: (start, seconds))."""
    import os
    import tempfile

    out: dict = {}
    is_wav = Path(path).suffix.lower() in (".wav", ".wave")
    if is_wav:
        try:
            a, sr = _read_wav(path)
            mono = a.mean(axis=1).astype(np.float32)
            if want_mono:
                out["mono"] = _resample(mono, sr, FP_RATE)
            if spectral:
                st, secs = spectral
                out["spectral"] = mono[int(st * sr): int((st + secs) * sr)]
            return out
        except (wave.Error, EOFError, DecodeError):
            pass  # float/extensible WAV: ffmpeg below
    if not ffmpeg:
        raise DecodeError("ffmpeg not found")
    src = _local_input(path)
    with tempfile.TemporaryDirectory(prefix="curator-") as tmp:
        cmd = [ffmpeg, "-v", "error", "-nostdin", "-protocol_whitelist", "file,pipe", "-i", src, "-vn"]
        hash_file = os.path.join(tmp, "h.txt")
        spec_file = os.path.join(tmp, "s.raw")
        if want_hash:
            cmd += ["-map", "0:a:0", "-f", "hash", "-hash", "md5", hash_file]
        if spectral:
            st, secs = spectral
            cmd += ["-map", "0:a:0", "-ss", f"{st:.3f}", "-t", f"{secs:.3f}", "-ac", "1",
                    "-c:a", "pcm_f32le", "-f", "f32le", spec_file]
        if want_mono:
            cmd += ["-map", "0:a:0", "-ac", "1", "-ar", str(FP_RATE), "-c:a", "pcm_f32le", "-f", "f32le", "pipe:1"]
        else:
            cmd += ["-map", "0:a:0", "-f", "null", "-"]
        try:
            r = subprocess.run(cmd, capture_output=True, stdin=subprocess.DEVNULL, timeout=900,
                               creationflags=_NOWIN)
        except (OSError, subprocess.SubprocessError) as exc:
            raise DecodeError(str(exc)) from exc
        if r.returncode != 0 and not r.stdout:
            raise DecodeError(r.stderr.decode("utf-8", "replace").strip()[:300] or "decode failed")
        warnings = r.stderr.decode("utf-8", "replace").strip()
        if warnings:   # decoder errors on a file that still plays: damaged frames
            out["warnings"] = warnings[:2000]
        if want_mono:
            out["mono"] = np.frombuffer(r.stdout, "<f4").copy()
        if want_hash and os.path.exists(hash_file):
            txt = open(hash_file, encoding="ascii", errors="replace").read().strip()
            if txt.startswith("MD5="):
                out["hash"] = "dec:" + txt[4:]
        if spectral and os.path.exists(spec_file):
            out["spectral"] = np.fromfile(spec_file, "<f4")
    return out


# -- fingerprint -----------------------------------------------------------
_PAIRS = [(i, j) for i in range(12) for j in range(i + 1, 12)]
_SEL = [_PAIRS[k] for k in np.random.default_rng(42).choice(len(_PAIRS), 32, replace=False)]
_WEIGHTS = 1 << np.arange(32, dtype=np.uint64)


def builtin_fingerprint(x: np.ndarray, rate: int = FP_RATE) -> np.ndarray:
    """32-bit sub-fingerprints (one per ~93 ms) from a smoothed chromagram.

    Half of the bits compare the relative strength of pitch classes, the other
    half how they change over time. Pitch-class energy survives re-encoding,
    bitrate, EQ, volume changes and moderate noise.
    """
    n_fft, hop, smooth = 4096, 1024, 8
    if len(x) < n_fft * 2:
        return np.zeros(0, np.uint32)
    win = np.hanning(n_fft).astype(np.float32)
    frames = np.lib.stride_tricks.sliding_window_view(x, n_fft)[::hop] * win
    spec = np.abs(np.fft.rfft(frames, axis=1)) ** 2
    freqs = np.fft.rfftfreq(n_fft, 1 / rate)
    ok = (freqs >= 80) & (freqs <= 4000)
    pitch = (np.round(12 * np.log2(freqs[ok] / 440)) % 12).astype(int)
    band = spec[:, ok]
    chroma = np.stack([band[:, pitch == k].sum(axis=1) for k in range(12)], axis=1)
    chroma /= chroma.sum(axis=1, keepdims=True) + 1e-12
    kernel = np.ones(smooth) / smooth
    chroma = np.stack([np.convolve(chroma[:, k], kernel, mode="same") for k in range(12)], axis=1)
    delta = np.diff(chroma, axis=0)
    c = chroma[1:]
    bits = np.stack([c[:, i] > c[:, j] for i, j in _SEL[:16]]
                    + [delta[:, i] > delta[:, j] for i, j in _SEL[16:]], axis=1)
    return (bits.astype(np.uint64) * _WEIGHTS).sum(axis=1).astype(np.uint32)


def fpcalc_fingerprint(path: str, fpcalc: str, seconds: int) -> tuple[np.ndarray, float] | None:
    if not is_safe_local_path(path) or not os.path.isfile(path):
        return None
    try:
        r = subprocess.run([fpcalc, "-raw", "-json", "-length", str(seconds), os.path.abspath(path)],
                           capture_output=True, stdin=subprocess.DEVNULL, timeout=300, creationflags=_NOWIN)
        data = json.loads(r.stdout.decode("utf-8", "replace"))
        return np.array(data["fingerprint"], dtype=np.int64).astype(np.uint32), float(data.get("duration", 0))
    except (OSError, subprocess.SubprocessError, ValueError, KeyError):
        return None


def encode_fp(fp: np.ndarray) -> str:
    return base64.b64encode(fp.astype("<u4").tobytes()).decode("ascii")


def decode_fp(s: str | None) -> np.ndarray:
    if not s:
        return np.zeros(0, np.uint32)
    return np.frombuffer(base64.b64decode(s), "<u4")


_POPCOUNT = np.array([bin(i).count("1") for i in range(256)], np.uint8)


def _bit_errors(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    x = np.bitwise_xor(a, b).view(np.uint8)
    return _POPCOUNT[x].reshape(-1, 4).sum(axis=1)


def similarity(a: np.ndarray, b: np.ndarray, max_offset: int = 80, min_overlap: int = 40) -> float:
    """Best alignment similarity, 0 (unrelated) .. 1 (identical)."""
    if len(a) < min_overlap or len(b) < min_overlap:
        return 0.0
    best = 1.0
    for off in range(-max_offset, max_offset + 1, 1):
        if off >= 0:
            x, y = a[off:], b
        else:
            x, y = a, b[-off:]
        n = min(len(x), len(y))
        if n < min_overlap:
            continue
        ber = _bit_errors(x[:n], y[:n]).sum() / (n * 32)
        if ber < best:
            best = ber
            if best < 0.02:
                break
    return float(max(0.0, 1.0 - 2.0 * best))  # BER 0.5 (random) -> 0


# -- waveform & spectrum ---------------------------------------------------
def waveform(x: np.ndarray, points: int) -> dict:
    """Peak and RMS envelope, ``points`` columns, values 0..1."""
    if len(x) == 0:
        return {"peak": [], "rms": []}
    points = max(1, min(points, len(x)))
    n = len(x) // points
    a = np.abs(x[: n * points]).reshape(points, n)
    peak = a.max(axis=1)
    rms = np.sqrt((a.astype(np.float64) ** 2).mean(axis=1))
    return {"peak": [round(float(v), 3) for v in peak], "rms": [round(float(v), 3) for v in rms]}


def spectral_cutoff(x: np.ndarray, rate: int) -> tuple[float, float] | None:
    """(cut-off Hz, steepness dB).

    cut-off: highest frequency whose average level is within 60 dB of the
    1-4 kHz median. steepness: level just below the cut-off minus the level
    just above it. Lossy encoders apply a brick-wall low-pass (steep drop,
    typically > 25 dB within ~1 kHz); natural roll-off of old recordings or
    soft material is gradual.
    """
    n_fft = 4096
    if len(x) < n_fft * 4:
        return None
    win = np.hanning(n_fft).astype(np.float32)
    frames = np.lib.stride_tricks.sliding_window_view(x, n_fft)[:: n_fft // 2] * win
    spec = (np.abs(np.fft.rfft(frames, axis=1)) ** 2).mean(axis=0)
    db = 10 * np.log10(spec + 1e-20)
    freqs = np.fft.rfftfreq(n_fft, 1 / rate)
    ref_band = (freqs > 1000) & (freqs < 4000)
    if not ref_band.any():
        return None
    ref = np.median(db[ref_band])
    above = np.nonzero(db > ref - 60)[0]
    if len(above) == 0:
        return None
    cut = float(freqs[above[-1]])
    below = (freqs > cut - 1500) & (freqs < cut - 500)
    over = (freqs > cut + 200) & (freqs < cut + 1200)
    steep = float(np.median(db[below]) - np.median(db[over])) if below.any() and over.any() else 0.0
    return cut, steep


def spectrogram(x: np.ndarray, rate: int, columns: int = 1200, n_fft: int = 2048) -> np.ndarray:
    """Power spectrogram in dB, shape (n_fft/2+1, <=columns), newest column right."""
    if len(x) < n_fft:
        return np.zeros((n_fft // 2 + 1, 0), np.float32)
    hop = max(n_fft // 4, (len(x) - n_fft) // columns)
    frames = np.lib.stride_tricks.sliding_window_view(x, n_fft)[::hop][:columns]
    win = np.hanning(n_fft).astype(np.float32)
    spec = np.abs(np.fft.rfft(frames * win, axis=1)) ** 2
    return (10 * np.log10(spec.T + 1e-12)).astype(np.float32)


def spectrogram_stream(chunks, total_samples: int, columns: int = 1600, n_fft: int = 4096,
                       sub: int = 4) -> np.ndarray:
    """Spectrogram of a whole file read in pieces (constant memory).

    ``chunks`` yields float32 mono blocks; ``total_samples`` is an estimate of
    the length. Each column averages up to ``sub`` FFT frames spread across its
    stretch of audio, so nothing between columns is skipped. Returns dB,
    shape (n_fft/2+1, columns_found)."""
    total_samples = max(int(total_samples), n_fft)
    hop = max(1, total_samples // columns)
    span = max(hop, n_fft)
    win = np.hanning(n_fft).astype(np.float32)
    k = int(min(sub, max(1, hop // (n_fft // 2))))
    buf = np.zeros(0, np.float32)
    buf_start = 0
    col = 0
    out: list[np.ndarray] = []

    def take(seg: np.ndarray) -> None:
        if len(seg) < n_fft:
            seg = np.pad(seg, (0, n_fft - len(seg)))
        pos = np.linspace(0, len(seg) - n_fft, k).astype(int)
        frames = np.stack([seg[p:p + n_fft] for p in pos]) * win
        out.append((np.abs(np.fft.rfft(frames, axis=1)) ** 2).mean(axis=0).astype(np.float32))

    for chunk in chunks:
        if len(chunk) == 0:
            continue
        buf = np.concatenate([buf, chunk.astype(np.float32, copy=False)])
        while col < columns:
            start = col * hop - buf_start
            if start + span > len(buf):
                break
            take(buf[start:start + span])
            col += 1
        drop = min(col * hop - buf_start, len(buf) - n_fft)     # keep one window for the tail
        if drop > 0:
            buf = buf[drop:]
            buf_start += drop
    # the length estimate can be a little long: use what is left
    while col < columns and col * hop - buf_start < len(buf) - n_fft // 2:
        start = col * hop - buf_start
        seg = buf[start:start + span]
        if len(seg) < n_fft and len(buf) >= n_fft:
            seg = buf[-n_fft:]          # zero padding would smear a bright line at the end
        take(seg)
        col += 1
    if not out:
        return np.zeros((n_fft // 2 + 1, 0), np.float32)
    return (10 * np.log10(np.stack(out, axis=1) + 1e-12)).astype(np.float32)


def iter_decode(path: str, rate: int, ffmpeg: str | None, block: int = 1 << 16):
    """Decode to mono float32 at ``rate`` in blocks (no full copy in memory)."""
    if not ffmpeg:
        x = decode_mono(path, rate, None)
        for i in range(0, len(x), block):
            yield x[i:i + block]
        return
    src = _local_input(path)
    cmd = [ffmpeg, "-v", "error", "-nostdin", "-protocol_whitelist", "file,pipe",
           "-i", src, "-vn", "-ac", "1", "-ar", str(rate), "-f", "f32le", "-"]
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                                creationflags=_NOWIN)
    except OSError as exc:
        raise DecodeError(str(exc)) from exc
    try:
        rest = b""
        while True:
            data = proc.stdout.read(block * 4)
            if not data:
                break
            data = rest + data
            n = len(data) // 4 * 4
            rest = data[n:]
            yield np.frombuffer(data[:n], "<f4")
    finally:
        proc.stdout.close()
        try:
            proc.kill()
        except OSError:
            pass
        proc.wait()
