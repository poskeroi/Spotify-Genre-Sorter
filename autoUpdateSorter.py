import os
import json
from datetime import datetime
from dotenv import load_dotenv
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from collections import defaultdict
import time

# Load environment variables
load_dotenv('.env')

# Get credentials
client_id = os.getenv("SPOTIPY_CLIENT_ID")
client_secret = os.getenv("SPOTIPY_CLIENT_SECRET")

# Set up Spotify connection
scope = "user-library-read playlist-modify-public playlist-modify-private"
auth_manager = SpotifyOAuth(
    client_id=client_id,
    client_secret=client_secret,
    redirect_uri="http://127.0.0.1:9999/callback",
    scope=scope
)
sp = spotipy.Spotify(auth_manager=auth_manager)

# File to store last update info
CACHE_FILE = "last_update.json"

# YOUR CUSTOM GENRE CATEGORIES
CUSTOM_GENRES = {
    "Hip Hop & Rap": [
        "hip hop", "rap", "trap", "drill", "gangsta rap", "conscious hip hop",
        "east coast hip hop", "west coast rap", "southern hip hop", "uk hip hop",
        "punjabi rap", "german hip hop", "french hip hop", "boom bap", "drill",
        "mumble rap", "old school hip hop", "underground hip hop", "latin hip hop"
    ],
    
    "Pop": [
        "pop", "electropop", "dance pop", "teen pop", "k-pop", "j-pop",
        "swedish pop", "uk pop", "latin pop", "synthpop", "power pop",
        "art pop", "chamber pop", "indie pop", "bubblegum pop", "europop"
    ],
    
    "Rock": [
        "rock", "indie rock", "alternative rock", "classic rock", "hard rock",
        "punk rock", "pop rock", "garage rock", "psychedelic rock",
        "progressive rock", "folk rock", "blues rock", "metal", "heavy metal",
        "soft rock", "arena rock", "grunge"
    ],
    
    "R&B & Soul": [
        "r&b", "soul", "neo soul", "contemporary r&b", "motown", "funk",
        "gospel", "rhythm and blues", "quiet storm", "new jack swing",
        "southern soul", "northern soul"
    ],
    
    "Indie & Alt": [
        "indie", "alternative", "indie folk", "indie rock", "shoegaze",
        "dream pop", "bedroom pop", "art rock", "pinoy indie", "indie hip hop",
        "indie pop", "indie electronic", "lo-fi indie", "indie singer-songwriter",
        "indie punk", "indie country"
    ],
    
    "Bollywood": [
        "bollywood", "indian", "hindi", "punjabi", "tamil", "telugu",
        "marathi", "gujarati", "bengali", "kannada", "malayalam",
        "indian classical", "bhangra", "qawwali", "devotional", "filmi"
    ],
    
    "Jazz & Blues": [
        "jazz", "blues", "smooth jazz", "bebop", "swing", "fusion",
        "acid jazz", "nu jazz", "traditional jazz", "contemporary jazz",
        "delta blues", "chicago blues", "electric blues"
    ],
    
    "Just Music": [
        "instrumental", "ambient", "chillwave", "lo-fi", "lofi", "study music",
        "background music", "video game music", "film score", "soundtrack",
        "new age", "meditation", "classical", "neoclassical", "post-rock",
        "experimental", "drone", "field recording", "nature sounds",
        "piano solo", "guitar instrumental", "orchestral", "cinematic",
        "minecraft", "undertale", "game soundtrack", "bgm"
    ],
    
    "Misc": []
}

def load_cache():
    """Load info about last update"""
    try:
        with open(CACHE_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {"last_song_count": 0, "playlist_ids": {}, "last_update": None}

def save_cache(cache_data):
    """Save info about this update"""
    cache_data["last_update"] = datetime.now().isoformat()
    with open(CACHE_FILE, 'w') as f:
        json.dump(cache_data, f, indent=2)

def get_playlist_by_name(playlist_name):
    """Find existing playlist by name"""
    user = sp.current_user()
    playlists = sp.user_playlists(user['id'])
    
    for playlist in playlists['items']:
        if playlist['name'] == playlist_name:
            return playlist
    return None

def categorize_genre(spotify_genres):
    """Map Spotify's specific genres to your custom categories"""
    if not spotify_genres:
        return "Misc"
    
    spotify_genres_lower = [genre.lower() for genre in spotify_genres]
    
    for category, keywords in CUSTOM_GENRES.items():
        if category == "Misc":
            continue
            
        for spotify_genre in spotify_genres_lower:
            for keyword in keywords:
                if keyword in spotify_genre:
                    return category
    
    return "Misc"

def get_artist_genres(artist_id):
    """Get genres for a specific artist"""
    try:
        artist = sp.artist(artist_id)
        return artist['genres']
    except:
        return []

def get_new_songs(last_song_count):
    """Get only NEW songs since last update"""
    print("🔍 Checking for new liked songs...")
    
    # Get current total
    results = sp.current_user_saved_tracks(limit=1)
    current_total = results['total']
    
    new_song_count = current_total - last_song_count
    
    if new_song_count <= 0:
        print("✅ No new songs found!")
        return [], current_total
    
    print(f"🎵 Found {new_song_count} new songs!")
    
    # Get the new songs (they're at the beginning of the list)
    new_songs = []
    results = sp.current_user_saved_tracks(limit=min(50, new_song_count))
    new_songs.extend(results['items'][:new_song_count])
    
    # If more than 50 new songs, get the rest
    while len(new_songs) < new_song_count and results['next']:
        results = sp.next(results)
        remaining = new_song_count - len(new_songs)
        new_songs.extend(results['items'][:remaining])
    
    return new_songs[:new_song_count], current_total

def process_new_songs(new_songs):
    """Categorize new songs"""
    print(f"\n📝 Categorizing {len(new_songs)} new songs...")
    
    category_songs = defaultdict(list)
    
    for item in new_songs:
        track = item['track']
        if not track or not track['artists']:
            continue
            
        artist = track['artists'][0]
        artist_id = artist['id']
        
        spotify_genres = get_artist_genres(artist_id)
        category = categorize_genre(spotify_genres)
        
        song_info = {
            'name': track['name'],
            'artist': artist['name'],
            'uri': track['uri']
        }
        
        category_songs[category].append(song_info)
        print(f"   📂 {song_info['name']} by {song_info['artist']} → {category}")
        
        time.sleep(0.05)
    
    return dict(category_songs)

def update_playlists(category_songs, cache_data):
    """Add new songs to existing playlists or create new ones"""
    print("\n🎯 Updating playlists...")
    
    user = sp.current_user()
    user_id = user['id']
    playlist_ids = cache_data.get("playlist_ids", {})
    
    for category, songs in category_songs.items():
        if not songs:
            continue
            
        playlist_name = f"🎵 {category}"
        
        # Check if playlist already exists
        if category in playlist_ids:
            # Try to find existing playlist
            try:
                playlist = sp.playlist(playlist_ids[category])
                playlist_id = playlist['id']
                print(f"✅ Found existing playlist: {playlist_name}")
            except:
                # Playlist doesn't exist anymore, create new one
                playlist = None
        else:
            playlist = get_playlist_by_name(playlist_name)
            if playlist:
                playlist_id = playlist['id']
                playlist_ids[category] = playlist_id
                print(f"✅ Found existing playlist: {playlist_name}")
        
        # Create playlist if it doesn't exist
        if category not in playlist_ids or not playlist:
            try:
                playlist = sp.user_playlist_create(
                    user_id,
                    playlist_name,
                    public=False,
                    description=f"Auto-updated {category} collection"
                )
                playlist_id = playlist['id']
                playlist_ids[category] = playlist_id
                print(f"🆕 Created new playlist: {playlist_name}")
            except Exception as e:
                print(f"❌ Failed to create playlist for {category}: {e}")
                continue
        
        # Add new songs to playlist
        try:
            song_uris = [song['uri'] for song in songs]
            sp.playlist_add_items(playlist_id, song_uris)
            print(f"   ➕ Added {len(songs)} songs to {playlist_name}")
            
            for song in songs:
                print(f"      • {song['name']} by {song['artist']}")
                
        except Exception as e:
            print(f"❌ Failed to add songs to {category}: {e}")
    
    # Update cache with new playlist IDs
    cache_data["playlist_ids"] = playlist_ids
    return cache_data

def main():
    print("🔄 Smart Genre Sorter - Auto Update Mode 🔄\n")
    
    try:
        # Load previous state
        cache_data = load_cache()
        last_song_count = cache_data["last_song_count"]
        
        if cache_data["last_update"]:
            print(f"Last update: {cache_data['last_update']}")
        else:
            print("First time running - will process all songs")
        
        # Get new songs
        new_songs, current_total = get_new_songs(last_song_count)
        
        if not new_songs:
            print("🎵 All caught up! No new songs to process.")
            return
        
        # Process new songs
        category_songs = process_new_songs(new_songs)
        
        # Show what was found
        print(f"\n📊 New songs by category:")
        for category, songs in category_songs.items():
            print(f"   {category}: {len(songs)} songs")
        
        # Update playlists
        cache_data = update_playlists(category_songs, cache_data)
        
        # Save new state
        cache_data["last_song_count"] = current_total
        save_cache(cache_data)
        
        print(f"\n🎉 Update complete! Processed {len(new_songs)} new songs.")
        print("💡 Run this script anytime you add new songs to automatically sort them!")
        
    except Exception as e:
        print(f"\n❌ An error occurred: {e}")

if __name__ == "__main__":
    main()