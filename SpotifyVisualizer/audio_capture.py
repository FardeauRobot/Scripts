import subprocess
import threading
import time
from typing import Optional

import numpy as np


class AudioCapture:
    """Capture system audio using parec and expose a normalized spectrum."""

    def __init__(self, chunk: int = 2048, rate: int = 44100, num_bars: int = 50):
        self.chunk = chunk
        self.rate = rate
        self.num_bars = num_bars
        self.process: Optional[subprocess.Popen] = None
        self.thread: Optional[threading.Thread] = None
        self._running = False
        self.spectrum = np.zeros(num_bars)

    @property
    def is_running(self) -> bool:
        return self._running

    def start(self) -> bool:
        if self._running:
            return True
        try:
            self.process = self._spawn_process()
        except Exception:
            self.process = None
            return False
        if not self.process or not self.process.stdout:
            return False
        self._running = True
        self.thread = threading.Thread(target=self._audio_loop, daemon=True)
        self.thread.start()
        return True

    def stop(self) -> None:
        self._running = False
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=1)
            except Exception:
                self.process.kill()
        self.process = None
        self.thread = None

    def get_spectrum(self) -> np.ndarray:
        return np.copy(self.spectrum)

    def _spawn_process(self) -> subprocess.Popen:
        monitor_source = self._detect_monitor_source()
        command = ['parec', '--format=s16le', f'--rate={self.rate}', '--channels=1']
        if monitor_source:
            command.insert(1, f'--device={monitor_source}')
        return subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=self.chunk * 2
        )

    def _detect_monitor_source(self) -> Optional[str]:
        try:
            sources = subprocess.check_output(['pactl', 'list', 'short', 'sources'], text=True)
        except Exception:
            return None
        monitor_source = None
        for line in sources.splitlines():
            if 'monitor' not in line.lower():
                continue
            fields = line.split()
            if not fields:
                continue
            source_name = fields[1]
            if 'bluez' in source_name:
                return source_name
            if not monitor_source:
                monitor_source = source_name
        return monitor_source

    def _audio_loop(self) -> None:
        nyquist = self.rate / 2
        while self._running and self.process and self.process.stdout:
            try:
                raw_data = self.process.stdout.read(self.chunk * 2)
                if not raw_data or len(raw_data) < self.chunk * 2:
                    time.sleep(0.01)
                    continue
                audio_data = np.frombuffer(raw_data, dtype=np.int16)
                fft = np.abs(np.fft.rfft(audio_data))
                min_freq_bin = max(2, int(len(fft) * 40 / nyquist))
                freq_bins = np.logspace(
                    np.log10(min_freq_bin),
                    np.log10(max(len(fft), min_freq_bin + 1)),
                    self.num_bars + 1,
                    dtype=int
                )
                new_spectrum = []
                for i in range(self.num_bars):
                    start = freq_bins[i]
                    end = min(freq_bins[i + 1], len(fft))
                    if end <= start:
                        new_spectrum.append(0)
                        continue
                    bar_value = np.mean(fft[start:end])
                    if i < self.num_bars * 0.25:
                        bar_value *= 1.3
                    new_spectrum.append(bar_value)
                if new_spectrum:
                    max_val = max(new_spectrum) or 1
                    self.spectrum = np.array([v / max_val for v in new_spectrum])
            except Exception:
                break
        self._running = False
