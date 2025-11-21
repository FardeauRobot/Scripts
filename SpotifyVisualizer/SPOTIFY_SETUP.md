# Spotify Now Playing Display - Setup Instructions

## Prerequisites

1. Install required Python packages:
```bash
pip3 install --user spotipy pillow
```

## Spotify API Setup

1. Go to [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
2. Log in with your Spotify account
3. Click "Create an App"
4. Fill in:
   - App name: "Now Playing Display" (or any name)
   - App description: "Display current track"
   - Redirect URI: `http://localhost:8888/callback`
5. Accept terms and create
6. You'll get your **Client ID** and **Client Secret**

## Configuration

Edit the script `/home/tibras/Documents/Scripts/SpotifyVisualizer/spotify_display.py`:

Replace these lines:
```python
client_id="YOUR_CLIENT_ID",
client_secret="YOUR_CLIENT_SECRET",
```

With your actual credentials from the Spotify dashboard.

## Usage

Run the script:
```bash
python3 ~/Documents/Scripts/SpotifyVisualizer/spotify_display.py
```

Or create an alias in your `~/.zshrc`:
```bash
alias spotify-display="python3 ~/Documents/Scripts/SpotifyVisualizer/spotify_display.py"
```

## First Run

The first time you run it, a browser will open asking you to authorize the app. 
Log in and accept, then the app will work automatically from then on.

## Features

- Shows current track name
- Shows artist(s)
- Shows album name
- Displays album cover (300x300)
- Updates every 2 seconds
- Shows play/pause status
- Spotify-themed colors (dark background, green accent)

## Troubleshooting

If you get authentication errors:
- Make sure your Client ID and Secret are correct
- Check that redirect URI is exactly: `http://localhost:8888/callback`
- Delete `~/.cache-YOUR_USERNAME` and try again
