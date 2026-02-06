import os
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

# YOUR CUSTOM GENRE CATEGORIES
# Your personalized 9 categories!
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
    
    "Misc": [
        # This will catch everything else that doesn't fit above categories
        # We'll handle this specially in the code
    ]
}

def categorize_genre(spotify_genres):
    """Map Spotify's specific genres to your custom categories"""
    if not spotify_genres:
        return "Misc"
    
    # Convert to lowercase for matching
    spotify_genres_lower = [genre.lower() for genre in spotify_genres]
    
    # Check each custom category (except Misc - we'll handle that at the end)
    for category, keywords in CUSTOM_GENRES.items():
        if category == "Misc":  # Skip Misc for now
            continue
            
        for spotify_genre in spotify_genres_lower:
            for keyword in keywords:
                if keyword in spotify_genre:
                    return category
    
    # If no match found, it goes to Misc
    return "Misc"

def get_all_liked_songs():
    """Fetch all liked songs from Spotify"""
    print("🎵 Fetching all your liked songs...")
    
    songs = []
    results = sp.current_user_saved_tracks(limit=50)
    songs.extend(results['items'])
    
    while results['next']:
        results = sp.next(results)
        songs.extend(results['items'])
        print(f"   Fetched {len(songs)} songs so far...")
        time.sleep(0.1)
    
    print(f"✅ Total songs fetched: {len(songs)}")
    return songs

def get_artist_genres(artist_id):
    """Get genres for a specific artist"""
    try:
        artist = sp.artist(artist_id)
        return artist['genres']
    except:
        return []

def analyze_custom_genres(songs):
    """Analyze songs using your custom genre categories"""
    print("\n🔍 Categorizing songs into your custom genres...")
    
    category_songs = defaultdict(list)
    processed = 0
    
    for item in songs:
        track = item['track']
        if not track or not track['artists']:
            continue
            
        artist = track['artists'][0]
        artist_id = artist['id']
        
        # Get Spotify's genres for this artist
        spotify_genres = get_artist_genres(artist_id)
        
        # Map to your custom category
        category = categorize_genre(spotify_genres)
        
        song_info = {
            'name': track['name'],
            'artist': artist['name'],
            'id': track['id'],
            'uri': track['uri'],
            'spotify_genres': spotify_genres  # Keep original for reference
        }
        
        category_songs[category].append(song_info)
        
        processed += 1
        if processed % 20 == 0:
            print(f"   Processed {processed}/{len(songs)} songs...")
        
        time.sleep(0.05)
    
    return dict(category_songs)

def display_custom_analysis(category_songs):
    """Display your custom genre breakdown"""
    print("\n" + "="*60)
    print("🎶 YOUR CUSTOM MUSIC CATEGORIES 🎶")
    print("="*60)
    
    # Sort by number of songs
    sorted_categories = sorted(category_songs.items(), key=lambda x: len(x[1]), reverse=True)
    total_songs = sum(len(songs) for songs in category_songs.values())
    
    for category, songs in sorted_categories:
        percentage = (len(songs) / total_songs) * 100
        print(f"\n🎵 {category}: {len(songs)} songs ({percentage:.1f}%)")
        
        # Show first 3 songs as examples
        for i, song in enumerate(songs[:3]):
            print(f"   {i+1}. {song['name']} by {song['artist']}")
        
        if len(songs) > 3:
            print(f"   ... and {len(songs) - 3} more songs")

def create_custom_playlists(category_songs):
    """Create playlists for your custom categories"""
    print("\n🎯 Creating playlists for your custom genres...")
    
    user = sp.current_user()
    user_id = user['id']
    created_playlists = []
    
    # Only create playlists for categories with enough songs
    min_songs = int(input("Minimum songs needed to create a playlist (default: 10): ") or "10")
    
    for category, songs in category_songs.items():
        if len(songs) < min_songs:
            print(f"⏭️  Skipping {category} (only {len(songs)} songs)")
            continue
            
        playlist_name = f"🎵 {category}"
        
        try:
            # Create the playlist
            playlist = sp.user_playlist_create(
                user_id,
                playlist_name,
                public=False,
                description=f"Custom category with {len(songs)} songs"
            )
            
            # Add songs to playlist
            song_uris = [song['uri'] for song in songs]
            
            for i in range(0, len(song_uris), 100):
                batch = song_uris[i:i+100]
                sp.playlist_add_items(playlist['id'], batch)
            
            created_playlists.append({
                'name': playlist_name,
                'category': category,
                'song_count': len(songs)
            })
            
            print(f"✅ Created: {playlist_name} ({len(songs)} songs)")
            
        except Exception as e:
            print(f"❌ Failed to create playlist for {category}: {e}")
    
    return created_playlists

def main():
    print("🎶 Welcome to Custom Genre Sorter! 🎶")
    print("This will organize your music into broader, more useful categories.\n")
    
    try:
        # Get all songs
        songs = get_all_liked_songs()
        
        if not songs:
            print("No liked songs found!")
            return
        
        # Categorize using custom genres
        category_songs = analyze_custom_genres(songs)
        
        # Show results
        display_custom_analysis(category_songs)
        
        # Ask about creating playlists
        print("\n" + "-"*60)
        create_playlists = input("🎯 Create playlists for these categories? (y/n): ").lower().strip()
        
        if create_playlists in ['y', 'yes']:
            created = create_custom_playlists(category_songs)
            
            if created:
                print(f"\n🎉 Successfully created {len(created)} playlists!")
                print("Check your Spotify app to see your new organized playlists!")
        
        print("\n🎵 Custom genre sorting complete! 🎵")
        
    except Exception as e:
        print(f"\n❌ An error occurred: {e}")

if __name__ == "__main__":
    main()