import base64
import httpx
from app.utils.config import DEEPGRAM_API_KEY

# Specify MP3 format explicitly for browser compatibility
# Note: Deepgram does not allow sample_rate when encoding=mp3.
DEEPGRAM_TTS_URL = 'https://api.deepgram.com/v1/speak?model=aura-luna-en&encoding=mp3'

async def text_to_speech(text: str, lang: str = "en") -> str:
    """
    Convert text to speech using Deepgram TTS
    Returns base64 encoded audio data (MP3 format)
    
    Args:
        text: Text to convert to speech
        lang: Language code (default: "en" for English) - Deepgram model handles language
    
    Returns:
        Base64 encoded MP3 audio data
    """
    try:
        headers = {
            'Authorization': f'Token {DEEPGRAM_API_KEY}',
            'Content-Type': 'application/json'
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                DEEPGRAM_TTS_URL,
                headers=headers,
                json={'text': text},
                timeout=30.0
            )
            response.raise_for_status()
            
            # Get the audio data
            audio_data = response.content
            
            # Check if we got valid audio data
            if not audio_data or len(audio_data) == 0:
                raise ValueError("Empty audio response from Deepgram")
            
            # Encode to base64
            audio_base64 = base64.b64encode(audio_data).decode('utf-8')
            
            return audio_base64
    except httpx.HTTPStatusError as e:
        print(f"Deepgram TTS HTTP Error: {e.response.status_code} - {e.response.text}")
        raise
    except Exception as e:
        print(f"Deepgram TTS Error: {e}")
        raise
