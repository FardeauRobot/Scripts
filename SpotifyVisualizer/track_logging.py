import os
from datetime import datetime
from typing import Iterable


class TrackLogger:
    """Persist playback history entries to disk."""

    def __init__(self, history_path: str):
        self.history_path = history_path

    def log(self, track_name: str, artists: str, genres: Iterable[str]) -> None:
        try:
            os.makedirs(os.path.dirname(self.history_path), exist_ok=True)
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            genres_text = ', '.join(genres) if genres else 'Unknown genre'
            line = f"{timestamp} - {track_name} - {artists} - {genres_text}\n"
            with open(self.history_path, 'a', encoding='utf-8') as history_file:
                history_file.write(line)
        except Exception:
            pass
