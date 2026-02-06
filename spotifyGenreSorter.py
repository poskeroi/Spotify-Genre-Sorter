import os
from dotenv import load_dotenv
import spotipy
from spotipy.oauth2 import SpotifyOAuth

# Try to load .env file (change to 'spotify.env' if that's what you named it)
load_dotenv('.env')  # Change this to load_dotenv('spotify.env') if needed

# Get your credentials
client_id = os.getenv("SPOTIPY_CLIENT_ID")
client_secret = os.getenv("SPOTIPY_CLIENT_SECRET") 
redirect_uri = os.getenv("SPOTIPY_REDIRECT_URI")

# Check if we got the credentials
print("Checking credentials...")
print(f"Client ID: {client_id[:8]}..." if client_id else "Client ID: None")
print(f"Client Secret: {client_secret[:8]}..." if client_secret else "Client Secret: None")
print(f"Redirect URI: {redirect_uri}")

if not client_id or not client_secret:
    print("\n❌ ERROR: Missing Spotify credentials!")
    print("Make sure your .env file has the correct values.")
    print("Current working directory:", os.getcwd())
    print(".env file exists:", os.path.exists('.env'))
    exit()

# Verify credentials format
if len(client_id) < 20 or len(client_secret) < 20:
    print("\n⚠️  WARNING: Your credentials look too short!")
    print("Make sure you copied the full Client ID and Client Secret.")
    print(f"Client ID length: {len(client_id)}")
    print(f"Client Secret length: {len(client_secret)}")
    exit()

# Set up Spotify connection
scope = "user-library-read playlist-modify-public playlist-modify-private"

# Use the original port that should already be configured
auth_manager = SpotifyOAuth(
    client_id=client_id,
    client_secret=client_secret,
    redirect_uri="http://127.0.0.1:8888/callback",  # Back to original port
    scope=scope
)

sp = spotipy.Spotify(auth_manager=auth_manager)

try:
    print("\n🔄 Connecting to Spotify...")
    
    # Test the connection
    user = sp.current_user()
    print(f"✅ Successfully logged in as: {user['display_name']}")
    
    # Get some liked songs to test
    print("\n🎵 Fetching your liked songs...")
    results = sp.current_user_saved_tracks(limit=5)
    
    if results['items']:
        print("Your first 5 liked songs:")
        for i, item in enumerate(results['items'], 1):
            track = item['track']
            artist = track['artists'][0]['name']
            song = track['name']
            print(f"{i}. {song} by {artist}")
            
        print(f"\nTotal liked songs: {results['total']}")
        print("\n🎉 Setup complete! Your Spotify connection is working perfectly.")
    else:
        print("No liked songs found. Try liking some songs on Spotify first!")
    
except Exception as e:
    print(f"\n❌ Error connecting to Spotify: {e}")
    print("The authentication worked, but there might be an API issue.")
    print("Try running the script again.")