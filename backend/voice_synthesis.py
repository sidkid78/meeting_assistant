"""
Voice Synthesis for Meeting Assistant

This module provides text-to-speech (TTS) capabilities for the meeting assistant,
allowing it to speak responses using either Google Cloud TTS or ElevenLabs.

Key Features:
    - Multiple TTS providers (Google Cloud, ElevenLabs)
    - Voice cloning support (ElevenLabs)
    - Audio playback and file saving
    - Configurable voice parameters (speed, pitch, volume)

Classes:
    TTSProvider: Enum of available TTS providers
    VoiceConfig: Configuration dataclass for voice synthesis
    GoogleTTS: Google Cloud Text-to-Speech implementation
    ElevenLabsTTS: ElevenLabs TTS with voice cloning
    AudioPlayer: Audio playback and file saving
    VoiceAssistant: High-level interface combining TTS and playback

Example:
    >>> from voice_synthesis import VoiceAssistant, TTSProvider
    >>> 
    >>> # Initialize with Google TTS
    >>> assistant = VoiceAssistant(
    ...     provider=TTSProvider.GOOGLE,
    ...     voice_name="en-US-Neural2-J"
    ... )
    >>> 
    >>> # Speak text
    >>> await assistant.speak("Hello, I'm your meeting assistant.")
    >>> 
    >>> # Or with ElevenLabs for voice cloning
    >>> assistant = VoiceAssistant(
    ...     provider=TTSProvider.ELEVENLABS,
    ...     api_key="your_api_key",
    ...     voice_id="your_cloned_voice_id"
    ... )

Requirements:
    - google-cloud-texttospeech (for Google TTS)
    - elevenlabs (for ElevenLabs TTS)
    - sounddevice and soundfile (for audio playback)

Environment Variables:
    ELEVENLABS_API_KEY: API key for ElevenLabs (if using ElevenLabs)
    GOOGLE_APPLICATION_CREDENTIALS: Path to Google Cloud credentials (if using Google TTS)
"""
import asyncio
import os
from typing import Optional, Union
from enum import Enum
from dataclasses import dataclass
import logging

# Audio playback
try:
    import sounddevice as sd
    import soundfile as sf
except ImportError:
    sd = None
    sf = None

# TTS providers
try:
    from google.cloud import texttospeech_v1 as tts
except ImportError:
    tts = None

try:
    from elevenlabs.client import ElevenLabs
    from elevenlabs import VoiceSettings
except ImportError:
    ElevenLabs = None

logger = logging.getLogger(__name__)


class TTSProvider(Enum):
    """Available text-to-speech providers"""
    GOOGLE = "google"
    ELEVENLABS = "elevenlabs"
    PLAYHT = "playht"


@dataclass
class VoiceConfig:
    """Configuration for voice synthesis"""
    provider: TTSProvider = TTSProvider.GOOGLE
    voice_id: Optional[str] = None  # Provider-specific voice ID
    speed: float = 1.0  # Speaking rate (0.5 - 2.0)
    pitch: float = 0.0  # Pitch adjustment (-20 to 20)
    volume_db: float = 0.0  # Volume gain in dB


class VoiceSynthesisError(Exception):
    """Raised when voice synthesis fails"""
    pass


class GoogleTTS:
    """
    Google Cloud Text-to-Speech
    High quality, many voices, reasonable pricing
    """
    
    def __init__(
        self,
        voice_name: str = "en-US-Neural2-J",  # Male voice
        language_code: str = "en-US"
    ):
        """
        Initialize Google TTS
        
        Args:
            voice_name: Google voice ID
            language_code: Language code
        """
        if tts is None:
            raise VoiceSynthesisError(
                "Google Cloud TTS not installed. "
                "Install: pip install google-cloud-texttospeech"
            )
        
        self.client = tts.TextToSpeechClient()
        self.voice_name = voice_name
        self.language_code = language_code
        
        logger.info(f"Google TTS initialized with voice: {voice_name}")

    def list_voices(self) -> list:
        """List available voices"""
        response = self.client.list_voices(
            language_code=self.language_code
        )
        return [
            {
                "name": voice.name,
                "language": voice.language_codes[0],
                "gender": voice.ssml_gender.name
            }
            for voice in response.voices
        ]

    async def synthesize(
        self,
        text: str,
        config: VoiceConfig
    ) -> bytes:
        """
        Synthesize speech from text
        
        Args:
            text: Text to convert to speech
            config: Voice configuration
            
        Returns:
            Audio data as bytes (WAV format)
        """
        synthesis_input = tts.SynthesisInput(text=text)
        
        voice = tts.VoiceSelectionParams(
            language_code=self.language_code,
            name=self.voice_name
        )
        
        audio_config = tts.AudioConfig(
            audio_encoding=tts.AudioEncoding.LINEAR16,
            speaking_rate=config.speed,
            pitch=config.pitch,
            volume_gain_db=config.volume_db,
        )
        
        # Synthesize speech
        response = await asyncio.to_thread(
            self.client.synthesize_speech,
            input=synthesis_input,
            voice=voice,
            audio_config=audio_config
        )
        
        logger.info(f"Synthesized {len(response.audio_content)} bytes")
        return response.audio_content


class ElevenLabsTTS:
    """
    ElevenLabs Text-to-Speech
    Excellent voice cloning, very natural sounding
    Higher cost but best quality
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        voice_id: Optional[str] = None,  # Use your cloned voice ID
    ):
        """
        Initialize ElevenLabs TTS
        
        Args:
            api_key: ElevenLabs API key
            voice_id: Voice ID (can be cloned voice)
        """
        if ElevenLabs is None:
            raise VoiceSynthesisError(
                "ElevenLabs not installed. "
                "Install: pip install elevenlabs"
            )
        
        api_key = api_key or os.getenv("ELEVENLABS_API_KEY")
        if not api_key:
            raise VoiceSynthesisError("ElevenLabs API key required")
        
        self.client = ElevenLabs(api_key=api_key)
        self.voice_id = voice_id or "21m00Tcm4TlvDq8ikWAM"  # Default voice
        
        logger.info(f"ElevenLabs TTS initialized with voice: {self.voice_id}")

    def list_voices(self) -> list:
        """List available voices"""
        voices = self.client.voices.get_all()
        return [
            {
                "voice_id": voice.voice_id,
                "name": voice.name,
                "category": voice.category,
            }
            for voice in voices.voices
        ]

    async def synthesize(
        self,
        text: str,
        config: VoiceConfig
    ) -> bytes:
        """
        Synthesize speech using ElevenLabs
        
        Args:
            text: Text to synthesize
            config: Voice configuration
            
        Returns:
            Audio data as bytes (MP3 format)
        """
        # Call ElevenLabs API
        audio_generator = await asyncio.to_thread(
            self.client.generate,
            text=text,
            voice=self.voice_id,
            model="eleven_turbo_v2",  # Fast model
            voice_settings=VoiceSettings(
                stability=0.5,
                similarity_boost=0.75,
                style=0.0,
                use_speaker_boost=True
            )
        )
        
        # Collect audio chunks
        audio_bytes = b"".join([chunk for chunk in audio_generator])
        
        logger.info(f"Synthesized {len(audio_bytes)} bytes")
        return audio_bytes

    async def clone_voice(
        self,
        name: str,
        audio_files: list[str],
        description: str = "Cloned voice for meeting assistant"
    ) -> str:
        """
        Clone a voice from audio samples
        
        Args:
            name: Name for the cloned voice
            audio_files: List of paths to audio files (MP3/WAV)
            description: Voice description
            
        Returns:
            Voice ID of cloned voice
        """
        # Read audio files
        files = []
        for audio_file in audio_files:
            with open(audio_file, "rb") as f:
                files.append(("files", f.read()))
        
        # Clone voice
        voice = await asyncio.to_thread(
            self.client.voices.add,
            name=name,
            description=description,
            files=files
        )
        
        logger.info(f"Voice cloned successfully: {voice.voice_id}")
        return voice.voice_id


class AudioPlayer:
    """
    Audio playback for synthesized speech
    """
    
    def __init__(self, sample_rate: int = 24000):
        """
        Initialize audio player
        
        Args:
            sample_rate: Audio sample rate
        """
        if sd is None:
            raise VoiceSynthesisError(
                "sounddevice not installed. "
                "Install: pip install sounddevice soundfile"
            )
        
        self.sample_rate = sample_rate
        logger.info("Audio player initialized")

    async def play_audio(
        self,
        audio_data: bytes,
        sample_rate: Optional[int] = None
    ) -> None:
        """
        Play audio data
        
        Args:
            audio_data: Audio bytes to play
            sample_rate: Override sample rate if needed
        """
        import io
        import numpy as np
        
        # Use provided sample rate or default
        rate = sample_rate or self.sample_rate
        
        # Try to load with soundfile (handles various formats)
        try:
            data, rate = sf.read(io.BytesIO(audio_data))
        except Exception:
            # Fallback: assume raw PCM
            data = np.frombuffer(audio_data, dtype=np.int16)
            data = data.astype(np.float32) / 32768.0
        
        # Play audio
        sd.play(data, rate)
        sd.wait()  # Wait until playback finishes
        
        logger.info("Audio playback completed")

    def save_audio(
        self,
        audio_data: bytes,
        output_path: str,
        sample_rate: Optional[int] = None
    ) -> None:
        """
        Save audio to file
        
        Args:
            audio_data: Audio bytes
            output_path: Output file path
            sample_rate: Audio sample rate
        """
        import io
        
        rate = sample_rate or self.sample_rate
        
        try:
            data, rate = sf.read(io.BytesIO(audio_data))
            sf.write(output_path, data, rate)
        except Exception:
            # Save raw bytes
            with open(output_path, "wb") as f:
                f.write(audio_data)
        
        logger.info(f"Audio saved to {output_path}")


class VoiceAssistant:
    """
    Complete voice assistant combining TTS and playback
    """
    
    def __init__(
        self,
        provider: TTSProvider = TTSProvider.GOOGLE,
        voice_config: Optional[VoiceConfig] = None,
        **provider_kwargs
    ):
        """
        Initialize voice assistant
        
        Args:
            provider: TTS provider to use
            voice_config: Voice configuration
            **provider_kwargs: Provider-specific arguments
        """
        self.config = voice_config or VoiceConfig(provider=provider)
        
        # Initialize TTS provider
        if provider == TTSProvider.GOOGLE:
            self.tts = GoogleTTS(**provider_kwargs)
        elif provider == TTSProvider.ELEVENLABS:
            self.tts = ElevenLabsTTS(**provider_kwargs)
        else:
            raise VoiceSynthesisError(f"Provider {provider} not supported")
        
        # Initialize audio player
        self.player = AudioPlayer()
        
        logger.info(f"Voice assistant initialized with {provider.value}")

    async def speak(
        self,
        text: str,
        play: bool = True,
        save_path: Optional[str] = None
    ) -> bytes:
        """
        Synthesize and optionally play speech
        
        Args:
            text: Text to speak
            play: Whether to play audio
            save_path: Optional path to save audio
            
        Returns:
            Audio data as bytes
        """
        logger.info(f"Speaking: {text[:50]}...")
        
        # Synthesize
        audio_data = await self.tts.synthesize(text, self.config)
        
        # Save if requested
        if save_path:
            self.player.save_audio(audio_data, save_path)
        
        # Play if requested
        if play:
            await self.player.play_audio(audio_data)
        
        return audio_data


# Example usage
async def demo_tts():
    """Demo voice synthesis"""
    print("Voice Synthesis Demo\n")
    print("Choose TTS provider:")
    print("1. Google Cloud TTS (requires Google Cloud auth)")
    print("2. ElevenLabs (requires API key)")
    
    choice = input("\nEnter choice (1 or 2): ").strip()
    
    if choice == "1":
        assistant = VoiceAssistant(
            provider=TTSProvider.GOOGLE,
            voice_name="en-US-Neural2-J"  # Male voice
        )
    else:
        api_key = input("Enter ElevenLabs API key: ").strip()
        assistant = VoiceAssistant(
            provider=TTSProvider.ELEVENLABS,
            api_key=api_key
        )
    
    # Test phrases
    test_phrases = [
        "Hello, I'm your meeting assistant.",
        "I can listen to your meetings and provide real-time insights.",
        "I can also respond on your behalf when needed.",
    ]
    
    for phrase in test_phrases:
        print(f"\nSpeaking: {phrase}")
        await assistant.speak(phrase)
        await asyncio.sleep(1)


if __name__ == "__main__":
    asyncio.run(demo_tts())