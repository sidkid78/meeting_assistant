"""
Audio Capture and Real-time Speech-to-Text

This module provides audio capture and transcription capabilities for the meeting assistant.
It supports both cloud-based (Google Cloud Speech-to-Text) and local (Whisper) transcription.

Key Components:
    - AudioStreamCapture: Captures audio from microphone or system audio
    - GoogleSpeechTranscriber: Real-time transcription using Google Cloud Speech API
    - WhisperTranscriber: Local transcription using OpenAI's Whisper model

Example:
    Basic usage with Google Speech:
        >>> capture = AudioStreamCapture()
        >>> transcriber = GoogleSpeechTranscriber()
        >>> audio_stream = capture.start_capture()
        >>> async for segment in transcriber.transcribe_stream(audio_stream):
        ...     print(f"{segment.speaker}: {segment.text}")

    Using Whisper for local transcription:
        >>> transcriber = WhisperTranscriber(model_size="base")
        >>> async for segment in transcriber.transcribe_stream(audio_stream):
        ...     print(segment.text)

Requirements:
    - sounddevice: For audio capture
    - google-cloud-speech: For Google Cloud transcription (optional)
    - openai-whisper: For local Whisper transcription (optional)
"""
import asyncio
import wave
import numpy as np
from typing import Optional, AsyncGenerator, Callable
from dataclasses import dataclass
from datetime import datetime
import logging
import warnings

# Set up logger early for import error handling
logger = logging.getLogger(__name__)

# Audio libraries
try:
    import sounddevice as sd
except ImportError:
    sd = None

try:
    from google.cloud import speech_v1 as speech
    from google.cloud.speech_v1 import types as speech_types
except ImportError:
    speech = None

# Alternative: Whisper for local transcription
try:
    import whisper
except (ImportError, TypeError, OSError) as e:
    # TypeError can occur on Windows when whisper can't find libc
    # OSError can occur if library dependencies are missing
    whisper = None
    if not isinstance(e, ImportError):
        # Logger might not be configured yet, so use warnings as fallback
        warnings.warn(f"Whisper import failed: {e}. Whisper transcription will not be available.")

from meeting_assistant import TranscriptSegment


@dataclass
class AudioConfig:
    """Configuration for audio capture"""
    sample_rate: int = 16000  # Hz (required for Google STT)
    channels: int = 1  # Mono
    chunk_duration: float = 0.5  # seconds
    device: Optional[int] = None  # None = default device
    
    @property
    def chunk_size(self) -> int:
        return int(self.sample_rate * self.chunk_duration)


class AudioCaptureError(Exception):
    """Raised when audio capture fails"""
    pass


class AudioStreamCapture:
    """
    Captures audio from microphone or system audio
    Streams audio chunks for transcription
    """
    
    def __init__(self, config: Optional[AudioConfig] = None):
        """
        Initialize audio capture
        
        Args:
            config: Audio configuration settings
        """
        if sd is None:
            raise AudioCaptureError(
                "sounddevice not installed. Install: pip install sounddevice numpy"
            )
        
        self.config = config or AudioConfig()
        self.is_recording = False
        self.audio_queue: asyncio.Queue = asyncio.Queue()
        
        logger.info(
            f"Audio capture initialized: "
            f"{self.config.sample_rate}Hz, {self.config.channels} channel(s)"
        )

    def list_audio_devices(self) -> dict:
        """List available audio input devices"""
        devices = sd.query_devices()
        return {
            idx: {
                "name": device["name"],
                "channels": device["max_input_channels"],
                "sample_rate": device["default_samplerate"]
            }
            for idx, device in enumerate(devices)
            if device["max_input_channels"] > 0
        }

    def _audio_callback(self, indata, frames, time_info, status):
        """Callback for audio stream - called by sounddevice"""
        if status:
            logger.warning(f"Audio callback status: {status}")
        
        # Put audio data in queue (non-blocking)
        try:
            self.audio_queue.put_nowait(indata.copy())
        except asyncio.QueueFull:
            logger.warning("Audio queue full, dropping frame")

    async def start_capture(self) -> AsyncGenerator[bytes, None]:
        """
        Start capturing audio and yield chunks
        
        Yields:
            Audio chunks as bytes
        """
        self.is_recording = True
        
        # Start audio stream
        stream = sd.InputStream(
            samplerate=self.config.sample_rate,
            channels=self.config.channels,
            dtype=np.int16,
            blocksize=self.config.chunk_size,
            device=self.config.device,
            callback=self._audio_callback
        )
        
        try:
            with stream:
                logger.info("Audio capture started")
                
                while self.is_recording:
                    # Get audio chunk from queue
                    audio_data = await self.audio_queue.get()
                    
                    # Convert to bytes
                    audio_bytes = audio_data.tobytes()
                    
                    yield audio_bytes
                    
        except Exception as e:
            logger.error(f"Audio capture error: {e}")
            raise AudioCaptureError(f"Failed to capture audio: {e}")
        
        finally:
            logger.info("Audio capture stopped")

    def stop_capture(self):
        """Stop audio capture"""
        self.is_recording = False


class GoogleSpeechTranscriber:
    """
    Real-time speech-to-text using Google Cloud Speech-to-Text
    Supports streaming recognition
    """
    
    def __init__(
        self,
        language_code: str = "en-US",
        speaker_diarization: bool = True,
        model: str = "latest_long"  # or "latest_short" for low latency
    ):
        """
        Initialize Google Speech transcriber
        
        Args:
            language_code: Language for transcription
            speaker_diarization: Enable speaker identification
            model: Recognition model to use
        """
        if speech is None:
            raise ImportError(
                "Google Cloud Speech not installed. "
                "Install: pip install google-cloud-speech"
            )
        
        self.client = speech.SpeechClient()
        self.language_code = language_code
        self.speaker_diarization = speaker_diarization
        self.model = model
        
        logger.info(f"Google Speech transcriber initialized ({model})")

    def _create_streaming_config(
        self,
        sample_rate: int
    ) -> speech_types.StreamingRecognitionConfig:
        """Create streaming recognition config"""
        
        recognition_config = speech_types.RecognitionConfig(
            encoding=speech_types.RecognitionConfig.AudioEncoding.LINEAR16,
            sample_rate_hertz=sample_rate,
            language_code=self.language_code,
            model=self.model,
            enable_automatic_punctuation=True,
            use_enhanced=True,
        )
        
        # Enable speaker diarization if requested
        if self.speaker_diarization:
            diarization_config = speech_types.SpeakerDiarizationConfig(
                enable_speaker_diarization=True,
                min_speaker_count=2,
                max_speaker_count=6,
            )
            recognition_config.diarization_config = diarization_config
        
        streaming_config = speech_types.StreamingRecognitionConfig(
            config=recognition_config,
            interim_results=True,  # Get partial results
        )
        
        return streaming_config

    async def transcribe_stream(
        self,
        audio_stream: AsyncGenerator[bytes, None],
        sample_rate: int = 16000
    ) -> AsyncGenerator[TranscriptSegment, None]:
        """
        Transcribe audio stream in real-time
        
        Args:
            audio_stream: Stream of audio chunks
            sample_rate: Audio sample rate
            
        Yields:
            TranscriptSegment objects with transcriptions
        """
        config = self._create_streaming_config(sample_rate)
        
        # Generator for streaming requests
        async def request_generator():
            # First request with config
            yield speech_types.StreamingRecognizeRequest(
                streaming_config=config
            )
            
            # Then audio content
            async for audio_chunk in audio_stream:
                yield speech_types.StreamingRecognizeRequest(
                    audio_content=audio_chunk
                )
        
        try:
            # Stream audio and get responses
            responses = self.client.streaming_recognize(
                requests=request_generator()
            )
            
            for response in responses:
                if not response.results:
                    continue
                
                result = response.results[0]
                if not result.alternatives:
                    continue
                
                # Get best alternative
                alternative = result.alternatives[0]
                
                # Determine speaker (if diarization enabled)
                speaker = "Unknown"
                if (self.speaker_diarization and 
                    result.HasField('result_end_time')):
                    # Get speaker from words
                    if alternative.words:
                        # Use most common speaker in this segment
                        speakers = [
                            w.speaker_tag 
                            for w in alternative.words 
                            if w.speaker_tag
                        ]
                        if speakers:
                            speaker_tag = max(set(speakers), key=speakers.count)
                            speaker = f"Speaker {speaker_tag}"
                
                # Only yield final results (not interim)
                if result.is_final:
                    segment = TranscriptSegment(
                        speaker=speaker,
                        text=alternative.transcript,
                        timestamp=datetime.now(),
                        confidence=alternative.confidence
                    )
                    
                    logger.info(
                        f"Transcribed ({segment.confidence:.2f}): "
                        f"{segment.speaker} - {segment.text}"
                    )
                    
                    yield segment
                    
        except Exception as e:
            logger.error(f"Transcription error: {e}")
            raise


class WhisperTranscriber:
    """
    Local speech-to-text using OpenAI Whisper
    No API required, runs locally
    """
    
    def __init__(
        self,
        model_size: str = "base",  # tiny, base, small, medium, large
        device: str = "cpu"  # or "cuda" for GPU
    ):
        """
        Initialize Whisper transcriber
        
        Args:
            model_size: Whisper model size
            device: Device to run on (cpu/cuda)
        """
        if whisper is None:
            raise ImportError(
                "Whisper not installed. Install: pip install openai-whisper"
            )
        
        logger.info(f"Loading Whisper model ({model_size})...")
        self.model = whisper.load_model(model_size, device=device)
        self.device = device
        
        logger.info(f"Whisper transcriber initialized ({model_size} on {device})")

    async def transcribe_stream(
        self,
        audio_stream: AsyncGenerator[bytes, None],
        sample_rate: int = 16000,
        chunk_seconds: float = 5.0  # Process every N seconds
    ) -> AsyncGenerator[TranscriptSegment, None]:
        """
        Transcribe audio stream using Whisper
        
        Args:
            audio_stream: Stream of audio chunks
            sample_rate: Audio sample rate
            chunk_seconds: Buffer duration before transcription
            
        Yields:
            TranscriptSegment objects
        """
        buffer = bytearray()
        chunk_size = int(sample_rate * chunk_seconds * 2)  # 2 bytes per sample
        
        async for audio_chunk in audio_stream:
            buffer.extend(audio_chunk)
            
            # Process when buffer is full
            if len(buffer) >= chunk_size:
                # Convert bytes to numpy array
                audio_np = np.frombuffer(
                    bytes(buffer[:chunk_size]), 
                    dtype=np.int16
                )
                audio_float = audio_np.astype(np.float32) / 32768.0
                
                # Transcribe
                result = await asyncio.to_thread(
                    self.model.transcribe,
                    audio_float,
                    language="en"
                )
                
                text = result["text"].strip()
                if text:
                    segment = TranscriptSegment(
                        speaker="Speaker",  # Whisper doesn't do diarization
                        text=text,
                        timestamp=datetime.now(),
                        confidence=1.0
                    )
                    
                    logger.info(f"Transcribed: {segment.text}")
                    yield segment
                
                # Clear processed buffer
                buffer = buffer[chunk_size:]


# Example usage
async def test_audio_capture():
    """Test audio capture and transcription"""
    print("Available audio devices:")
    capture = AudioStreamCapture()
    devices = capture.list_audio_devices()
    for idx, info in devices.items():
        print(f"  [{idx}] {info['name']}")
    
    # Choose transcriber
    print("\nChoose transcriber:")
    print("1. Google Cloud Speech-to-Text (requires API key)")
    print("2. Whisper (local, no API required)")
    
    choice = input("Enter choice (1 or 2): ").strip()
    
    if choice == "1":
        transcriber = GoogleSpeechTranscriber()
    else:
        transcriber = WhisperTranscriber(model_size="base")
    
    print("\nStarting audio capture... Speak into your microphone.")
    print("Press Ctrl+C to stop.\n")
    
    try:
        audio_stream = capture.start_capture()
        transcript_stream = transcriber.transcribe_stream(audio_stream)
        
        async for segment in transcript_stream:
            print(f"[{segment.speaker}]: {segment.text}")
            print(f"  (confidence: {segment.confidence:.2f})\n")
            
    except KeyboardInterrupt:
        print("\nStopping...")
        capture.stop_capture()


if __name__ == "__main__":
    asyncio.run(test_audio_capture())