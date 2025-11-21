#!/usr/bin/env python3
"""
Spotify Now Playing Display
Shows the current track, artist, and album cover in a simple window with audio visualizer.
Requires: spotipy, pillow, numpy
Install: pip3 install --user spotipy pillow numpy
"""

import sys
import tkinter as tk
from PIL import Image
import spotipy
from spotipy.oauth2 import SpotifyOAuth
import urllib.request
import io
import time
import numpy as np
import math
import signal
import os

from themes import Theme, PRESET_THEMES, build_cover_theme
from audio_capture import AudioCapture
from track_logging import TrackLogger
from ui_helpers import color_to_hex, blend_colors, format_time

class SpotifyDisplay:
    def __init__(self, root):
        self.root = root
        self.root.title("Spotify Now Playing")
        self.root.geometry("550x230")  # Fixed compact layout
        self.root.minsize(550, 230)
        self.root.maxsize(550, 230)
        self.root.configure(bg='#05020b')
        
        # Make window always on top (picture-in-picture mode)
        self.root.attributes('-topmost', True)
        
        # Lock window size for consistent styling
        self.root.resizable(False, False)
        
        # Track tracking
        self.current_track_id = None
        self.progress_ms = 0
        self.duration_ms = 1
        self.last_update_time = time.time()
        self.is_playing = False
        self.history_path = os.path.expanduser("~/Documents/Scripts/PlaylistTracker/history.txt")
        self.track_logger = TrackLogger(self.history_path)
        self.artist_genre_cache = {}
        self.current_album = ""
        self.current_artists = ""
        self.cover_dominant_color = (140, 90, 200)
        self.theme_defs = PRESET_THEMES
        self.current_theme_index = 0
        self.current_theme = self.theme_defs[0]
        # Layout metrics
        self.panel_x = 10
        self.panel_y = 10
        self.panel_width = 215
        self.panel_height = 210
        self.cover_size = 150
        self.panel_gap = 18  # horizontal gap between panel and visualizer
        
        # Audio capture variables
        self.audio_capture = None
        self.running = True
        self.bar_heights = [0.1 for _ in range(60)]
        
        # Initialize Spotify client
        try:
            self.sp = spotipy.Spotify(auth_manager=SpotifyOAuth(
                client_id="fd0a7f7a24384a628f9ced97761c493a",
                client_secret="58789811b226494eb5f2319996d8712b",
                redirect_uri="http://127.0.0.1:8888/callback",
                scope="user-read-currently-playing user-read-playback-state user-modify-playback-state",
                open_browser=True,
                cache_path=".spotify_cache"
            ))
        except Exception as e:
            self.show_error(f"Failed to authenticate with Spotify:\n{str(e)}")
            return
        
        # Create UI elements
        self.create_widgets()
        self.init_theme_system()
        
        # Setup audio capture
        self.setup_audio_capture()
        
        # Start updating
        self.update_track()
    
    def create_widgets(self):
        # Background canvas handles the visualizer and progress bar
        self.canvas = tk.Canvas(
            self.root,
            bg='#05020b',
            highlightthickness=0
        )
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)
        
        # Fixed left panel for album art + metadata
        self.left_frame = tk.Frame(self.root, bg='#05020b')
        self.left_frame.place(
            x=self.panel_x,
            y=self.panel_y,
            width=self.panel_width,
            height=self.panel_height
        )
        
        self.cover_wrapper = tk.Frame(self.left_frame, bg='#0d0619', bd=0, highlightthickness=0)
        self.cover_wrapper.pack(pady=(0, 4))
        
        self.cover_label = tk.Label(self.cover_wrapper, bg='#0d0619', borderwidth=0)
        self.cover_label.pack(padx=4, pady=4)
        
        self.info_label = tk.Label(
            self.left_frame,
            text="No track",
            font=('DejaVu Sans', 13, 'bold'),
            fg='#ff5ec6',
            bg='#05020b',
            anchor='center'
        )
        self.info_label.pack(pady=(0, 4), padx=4, fill='x')
        self.info_label.config(width=max(18, self.panel_width // 9))
        
        self.meta_label = tk.Label(
            self.left_frame,
            text="Waiting for playback",
            font=('DejaVu Sans', 9),
            fg='#b892f8',
            bg='#05020b',
            wraplength=self.panel_width - 20,
            justify='center'
        )
        self.meta_label.pack(padx=6, fill='x')
        
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
    
    def init_theme_system(self):
        self.current_theme = self.resolve_theme(self.theme_defs[self.current_theme_index])
        self.apply_theme(self.current_theme)
        self.root.bind('<space>', self.handle_theme_key)

    def handle_theme_key(self, event):
        self.cycle_theme()

    def cycle_theme(self):
        if not self.theme_defs:
            return
        self.current_theme_index = (self.current_theme_index + 1) % len(self.theme_defs)
        theme = self.resolve_theme(self.theme_defs[self.current_theme_index])
        self.apply_theme(theme)

    def resolve_theme(self, theme_def):
        if getattr(theme_def, 'use_cover_palette', False):
            return build_cover_theme(self.cover_dominant_color)
        return theme_def

    def apply_theme(self, theme):
        self.current_theme = theme
        root_color = color_to_hex(theme.panel_bg)
        panel_inner = color_to_hex(theme.panel_inner)
        self.root.configure(bg=root_color)
        self.canvas.configure(bg=color_to_hex(theme.background_gradient[0]))
        self.left_frame.configure(bg=root_color)
        self.cover_wrapper.configure(bg=panel_inner)
        self.cover_label.configure(bg=panel_inner)
        self.info_label.configure(bg=root_color, fg=color_to_hex(theme.info_color))
        self.meta_label.configure(bg=root_color, fg=color_to_hex(theme.meta_color))
        self.canvas.delete('all')
        self.root.title(f"Spotify Now Playing · {theme.name}")

    def update_cover_palette(self, image):
        try:
            rgb_image = image.convert('RGB')
            small = rgb_image.resize((32, 32), Image.LANCZOS)
            data = np.array(small)
            avg = data.reshape(-1, 3).mean(axis=0)
            self.cover_dominant_color = tuple(int(max(0, min(255, v))) for v in avg[:3])
            if getattr(self.theme_defs[self.current_theme_index], 'use_cover_palette', False):
                theme = self.resolve_theme(self.theme_defs[self.current_theme_index])
                self.apply_theme(theme)
        except Exception:
            pass

    
    def setup_audio_capture(self):
        try:
            capture = AudioCapture(num_bars=96)
            if capture.start():
                self.audio_capture = capture
            else:
                self.audio_capture = None
        except Exception:
            self.audio_capture = None
    
    def on_close(self):
        # Cleanup
        self.running = False
        if self.audio_capture:
            self.audio_capture.stop()
        self.root.quit()
        self.root.destroy()
        sys.exit(0)
    
    def show_error(self, message):
        error_label = tk.Label(
            self.root,
            text=message,
            font=('Helvetica', 12),
            fg='#FF0000',
            bg='#191414',
            wraplength=450
        )
        error_label.pack(pady=50)

    def set_marquee_text(self, track_name, artists, album_name):
        headline = (track_name or "No track").strip() or "No track"
        if len(headline) > 32:
            headline = headline[:29] + '...'
        self.info_label.config(text=headline)
        details = artists.strip() if artists else ''
        self.meta_label.config(text=details or "Waiting for playback")

    def get_genres(self, artist_ids):
        """Fetch genres for the first artist (cache results)"""
        if not artist_ids:
            return []
        primary_id = artist_ids[0]
        if primary_id in self.artist_genre_cache:
            return self.artist_genre_cache[primary_id]
        try:
            artist_info = self.sp.artist(primary_id)
            genres = artist_info.get('genres', []) or []
            self.artist_genre_cache[primary_id] = genres
            return genres
        except Exception:
            self.artist_genre_cache[primary_id] = []
            return []

    def get_progress_ratio(self):
        """Estimate current progress ratio between 0 and 1"""
        if self.duration_ms <= 0:
            return 0.0
        progress = self.progress_ms
        if self.is_playing:
            elapsed = (time.time() - self.last_update_time) * 1000
            progress = min(self.duration_ms, self.progress_ms + elapsed)
        ratio = progress / self.duration_ms
        return max(0.0, min(1.0, ratio))

    def draw_progress_bar(self, left_margin, width, top, bottom):
        if not self.current_track_id or self.duration_ms <= 0:
            return
        theme = self.current_theme or self.resolve_theme(self.theme_defs[self.current_theme_index])
        bar_height = max(4, bottom - top)
        y = top
        # Reserve space beside the bar so time labels do not overlap it
        label_padding = 48
        x1 = left_margin + label_padding
        x2 = max(x1 + 60, width - label_padding)
        if x2 <= x1:
            return
        ratio = self.get_progress_ratio()
        progress_width = x1 + (x2 - x1) * ratio
        # Background bar
        self.canvas.create_rectangle(
            x1, y, x2, y + bar_height,
            fill=color_to_hex(theme.progress_bg),
            outline=color_to_hex(theme.progress_outline),
            width=1
        )
        # Filled portion
        self.canvas.create_rectangle(
            x1, y, progress_width, y + bar_height,
            fill=color_to_hex(theme.progress_fill),
            outline=''
        )
        # Progress labels: elapsed (left) and remaining (right)
        if self.is_playing:
            elapsed = (time.time() - self.last_update_time) * 1000
            progress_ms = min(self.duration_ms, self.progress_ms + elapsed)
        else:
            progress_ms = self.progress_ms
        remaining_ms = max(0, self.duration_ms - progress_ms)
        text_y = y + bar_height / 2
        accent = color_to_hex(theme.accent)
        self.canvas.create_text(
            x1 - 4,
            text_y,
            text=format_time(progress_ms),
            fill=accent,
            font=('JetBrains Mono', 8, 'bold'),
            anchor='e'
        )
        remaining_label = f"-{format_time(remaining_ms)}"
        self.canvas.create_text(
            x2 + 4,
            text_y,
            text=remaining_label,
            fill=accent,
            font=('JetBrains Mono', 8, 'bold'),
            anchor='w'
        )
    
    def update_track(self):
        try:
            current = self.sp.current_playback()
            
            if current and current.get('item'):
                track = current['item']
                track_name = track['name']
                artists = ', '.join([artist['name'] for artist in track['artists']])
                album_name = track['album']['name'] if track.get('album') else ""
                artist_ids = [artist.get('id') for artist in track['artists'] if artist.get('id')]
                genres = self.get_genres(artist_ids)
                track_id = track['id']
                
                # Update track ID and print track name when it changes
                if track_id != self.current_track_id:
                    self.current_track_id = track_id
                    print(f"♫ Now playing: {track_name} - {artists}")
                    self.track_logger.log(track_name, artists, genres)
                
                # Update playback progress
                self.progress_ms = current.get('progress_ms', 0)
                self.duration_ms = track.get('duration_ms', 1)
                self.is_playing = current.get('is_playing', False)
                self.last_update_time = time.time()
                self.current_album = album_name
                self.current_artists = artists
                
                # Get album cover
                images = track['album']['images']
                if images:
                    cover_url = images[0]['url']  # Get largest image
                    self.load_album_cover(cover_url)
                
                # Update labels
                self.set_marquee_text(track_name, artists, album_name)
            else:
                self.set_marquee_text("No track playing", "Start playback", "")
                self.cover_label.config(image='')
                self.current_track_id = None
                self.is_playing = False
        
        except Exception as e:
            pass
        
        # Update every 2 seconds
        self.root.after(2000, self.update_track)
    
    def load_album_cover(self, url):
        try:
            with urllib.request.urlopen(url) as u:
                raw_data = u.read()
            
            image = Image.open(io.BytesIO(raw_data)).convert('RGB')
            self.update_cover_palette(image)
            
            # Fixed size for compact left panel
            cover_image = image.resize((self.cover_size, self.cover_size), Image.LANCZOS)
            
            # Convert to PPM format (tkinter native)
            with io.BytesIO() as output:
                cover_image.save(output, format='PPM')
                ppm_data = output.getvalue()
            
            photo = tk.PhotoImage(data=ppm_data)
            
            self.cover_label.config(image=photo)
            self.cover_label.image = photo  # Keep a reference
        except Exception as e:
            print(f"Failed to load album cover: {e}")
    
    def draw_visualizer(self):
        """Draw audio visualizer bars"""
        try:
            width = self.canvas.winfo_width()
            height = self.canvas.winfo_height()
            theme = self.current_theme or self.resolve_theme(self.theme_defs[self.current_theme_index])
            
            if width <= 1 or height <= 1:
                self.root.after(33, self.draw_visualizer)
                return
            
            self.canvas.delete('all')
            # Smooth vertical gradient background each frame
            gradient_steps = 48
            top_color = theme.background_gradient[0]
            bottom_color = theme.background_gradient[1]
            step_height = height / gradient_steps
            for i in range(gradient_steps):
                ratio = i / max(1, gradient_steps - 1)
                blend = blend_colors(top_color, bottom_color, ratio)
                color = color_to_hex(blend)
                y1 = i * step_height
                y2 = y1 + step_height + 1
                self.canvas.create_rectangle(0, y1, width, y2, fill=color, outline='')
            
            # Reserve space for left panel plus small gap
            panel_right = self.panel_x + self.panel_width
            left_margin = panel_right + self.panel_gap
            viz_width = max(40, width - left_margin - 12)
            top_margin = 15
            progress_reserved = 36  # vertical space for progress/time labels
            progress_top = max(top_margin + 20, height - progress_reserved + 8)
            progress_bottom = min(height - 6, progress_top + 8)
            viz_height = max(40, progress_top - top_margin - 5)
            bar_base_y = progress_top - 5  # bars rest slightly above progress bar area
            
            # Number of bars (denser layout looks sharper)
            num_bars = int(min(64, max(24, viz_width // 8)))
            bar_width = viz_width / num_bars
            bar_gap = max(1.0, bar_width * 0.18)
            effective_bar_width = max(1.0, bar_width - bar_gap)
            
            # Initialize bar buffers if needed
            if len(self.bar_heights) != num_bars:
                self.bar_heights = [0.1 for _ in range(num_bars)]
            
            # Use real-time spectrum if available
            bar_start, bar_end = theme.bar_gradient

            def render_bar(index: int) -> None:
                freq_pos = index / max(1, num_bars - 1)
                base_rgb = blend_colors(bar_start, bar_end, freq_pos)
                base_color = color_to_hex(base_rgb)
                shadow_color = color_to_hex(blend_colors(base_rgb, (0, 0, 0), 0.55))
                glow_color = color_to_hex(blend_colors(base_rgb, theme.background_gradient[1], 0.35))
                bar_height = viz_height * self.bar_heights[index]
                x1 = left_margin + index * bar_width + bar_gap / 2
                x2 = x1 + effective_bar_width
                y1 = bar_base_y - bar_height
                y2 = bar_base_y
                # Core bar fill
                self.canvas.create_rectangle(x1, y1, x2, y2, fill=base_color, outline='')
                # Darker foot to anchor bars visually
                self.canvas.create_rectangle(x1, max(y2 - 4, y1), x2, y2, fill=shadow_color, outline='')
                # Thin glow outline
                self.canvas.create_rectangle(x1 - 0.5, y1, x2 + 0.5, y2, outline=glow_color, width=1)

            spectrum = None
            if self.audio_capture and self.audio_capture.is_running:
                spectrum = self.audio_capture.get_spectrum()
            if spectrum is not None and len(spectrum) > 0:
                shaped = np.clip(spectrum, 0, 1)
                shaped = np.power(shaped, 0.65)
                bass_curve = np.linspace(1.35, 0.95, len(shaped))
                shaped = np.clip(shaped * bass_curve, 0, 1)
                spectrum_per_bar = max(1, len(shaped) // num_bars)
                for i in range(num_bars):
                    start_idx = i * spectrum_per_bar
                    end_idx = min(start_idx + spectrum_per_bar, len(shaped))
                    if start_idx >= len(shaped):
                        target = 0.08
                    else:
                        window = shaped[start_idx:end_idx]
                        peak_sample = float(np.max(window)) if len(window) else 0.0
                        mean_sample = float(np.mean(window)) if len(window) else 0.0
                        target = peak_sample * 0.4 + mean_sample * 0.6
                    target = max(0.04, min(1.0, target))
                    if target > self.bar_heights[i]:
                        smooth = 0.45
                    else:
                        smooth = 0.18
                        target *= 0.92
                    self.bar_heights[i] += (target - self.bar_heights[i]) * smooth
                    render_bar(i)
            else:
                # Fallback animation if no real audio (layered sine waves)
                t = time.time() * 4
                for i in range(num_bars):
                    phase1 = (i / max(1, num_bars - 1)) * math.pi * 3 + t
                    phase2 = (i / max(1, num_bars - 1)) * math.pi * 5 - t * 0.7
                    wave1 = (math.sin(phase1) + 1) / 2
                    wave2 = (math.sin(phase2) + 1) / 2
                    target = (wave1 * 0.6 + wave2 * 0.4) * 0.75 + 0.1
                    self.bar_heights[i] += (target - self.bar_heights[i]) * 0.35
                    render_bar(i)
            # Draw progress bar under visualizer (not at window bottom)
            self.draw_progress_bar(left_margin, width, progress_top, progress_bottom)
        except Exception as e:
            pass
        
        # Update at ~30 FPS for smooth animation
        self.root.after(33, self.draw_visualizer)

def main():
    root = tk.Tk()
    
    # Handle Ctrl+C gracefully
    def signal_handler(sig, frame):
        print('\nExiting...')
        root.quit()
        root.destroy()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    
    app = SpotifyDisplay(root)
    app.draw_visualizer()  # Start visualizer animation
    
    try:
        root.mainloop()
    except KeyboardInterrupt:
        print('\nExiting...')
        sys.exit(0)

if __name__ == "__main__":
    main()
