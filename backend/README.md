# Gemini Meeting Assistant 🎤🤖

An AI-powered meeting assistant that listens to meetings in real-time, provides intelligent insights, and can respond on your behalf using your cloned voice.

## Features

- **Real-time Audio Capture**: Captures meeting audio from your microphone or system audio
- **Speech-to-Text**: Transcribes speech in real-time with speaker diarization
- **AI Analysis**: Uses Gemini 2.5 to understand context and provide insights
- **Context Loading**: Load project files (docs, code, specs) to give assistant full background
- **Smart Responses**: Generates contextually appropriate responses
- **Voice Synthesis**: Can speak responses using your cloned voice
- **Three Operating Modes**:
  - **OBSERVE**: Silent monitoring with insights
  - **ASSIST**: Suggests responses (you control when to speak)
  - **ACTIVE**: Automatically responds on your behalf

## Architecture

```
┌─────────────────┐
│  Audio Capture  │
│  (Microphone)   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Speech-to-Text  │
│ (Google/Whisper)│
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Gemini 2.5     │
│  Analysis &     │
│  Insights       │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Text-to-Speech  │
│ (Voice Clone)   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Audio Output   │
│  (Speakers)     │
└─────────────────┘
```

## Installation

### 1. Clone the repository

```bash
cd gemini_meeting_assistant
```

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 3. Set up API keys

Create a `.env` file:

```bash
# Required: Gemini API key
GEMINI_API_KEY=your_gemini_api_key

# Optional: For Google Cloud services (STT/TTS)
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json

# Optional: For ElevenLabs voice cloning
ELEVENLABS_API_KEY=your_elevenlabs_api_key
```

### 4. Choose your components

The assistant supports multiple providers for each component:

#### Speech-to-Text Options:

1. **Google Cloud Speech-to-Text** (Recommended)
   - Best accuracy and speaker diarization
   - Requires Google Cloud account
   - [Setup guide](https://cloud.google.com/speech-to-text/docs/quickstart)

2. **Whisper** (Local, no API required)
   - Runs locally on your machine
   - Good accuracy but no speaker diarization
   - `pip install openai-whisper`

#### Text-to-Speech Options:

1. **ElevenLabs** (Best quality)
   - Excellent voice cloning
   - Most natural sounding
   - [Get API key](https://elevenlabs.io/)

2. **Google Cloud TTS**
   - Good quality, many voices
   - Requires Google Cloud account
   - [Setup guide](https://cloud.google.com/text-to-speech/docs/quickstart)

## Quick Start

### Interactive Mode

Run the assistant in interactive mode:

```bash
python main.py
```

You'll be prompted to configure:
- Your name
- Operating mode (OBSERVE/ASSIST/ACTIVE)
- Transcription method (Google/Whisper)
- Voice synthesis provider
- Auto-respond settings

### Example Configuration

**For testing (no API keys required):**
```python
from main import MeetingAssistantApp
from meeting_assistant import AssistantMode

app = MeetingAssistantApp(
    user_name="Chris",
    mode=AssistantMode.OBSERVE,
    use_google_stt=False,  # Use Whisper locally
    tts_provider=None,      # No voice synthesis
    auto_respond=False
)

await app.start()
```

**For production (with all features):**
```python
from main import MeetingAssistantApp
from meeting_assistant import AssistantMode
from voice_synthesis import TTSProvider

app = MeetingAssistantApp(
    user_name="Chris",
    mode=AssistantMode.ASSIST,
    use_google_stt=True,    # Google Cloud STT
    tts_provider=TTSProvider.ELEVENLABS,  # ElevenLabs TTS
    auto_respond=False      # Manual control
)

await app.start()
```

## Usage Examples

### 1. Silent Observer Mode

Monitor meetings and get insights without speaking:

```python
from meeting_assistant import GeminiMeetingAssistant, AssistantMode

assistant = GeminiMeetingAssistant(
    mode=AssistantMode.OBSERVE,
    user_name="Chris"
)

# Process transcript segments
async for insight in assistant.stream_insights(transcript_stream):
    if insight.get("key_points"):
        print("📌 Key Points:")
        for point in insight["key_points"]:
            print(f"  • {point}")
```

### 2. Response Assistant Mode

Get response suggestions and decide when to use them:

```python
from meeting_assistant import AssistantMode

assistant = GeminiMeetingAssistant(
    mode=AssistantMode.ASSIST,
    user_name="Chris"
)

result = await assistant.process_transcript_segment(segment)

if result.get("type") == "response_needed":
    print(f"Priority: {result['priority']}")
    print(f"Suggested: {result['suggested_response']}")
    
    # Decide whether to speak it
    if user_approves:
        await voice_assistant.speak(result['suggested_response'])
```

### 3. Active Response Mode

Automatically respond to questions:

```python
from main import MeetingAssistantApp
from meeting_assistant import AssistantMode
from voice_synthesis import TTSProvider

app = MeetingAssistantApp(
    user_name="Chris",
    mode=AssistantMode.ACTIVE,
    use_google_stt=True,
    tts_provider=TTSProvider.ELEVENLABS,
    auto_respond=True  # Automatically speak responses
)

await app.start()
```

### 4. Voice Cloning

Clone your voice for more natural responses:

```python
from voice_synthesis import ElevenLabsTTS

tts = ElevenLabsTTS(api_key="your_key")

# Record 5-10 audio samples of your voice (1-2 minutes each)
audio_files = [
    "voice_sample_1.mp3",
    "voice_sample_2.mp3",
    "voice_sample_3.mp3",
]

# Clone your voice
voice_id = await tts.clone_voice(
    name="Chris Meeting Assistant",
    audio_files=audio_files,
    description="Professional meeting voice"
)

print(f"Voice cloned! ID: {voice_id}")

# Use cloned voice
tts = ElevenLabsTTS(api_key="your_key", voice_id=voice_id)
```

### 5. Context Management 📚

**NEW!** Give your assistant context about your project:

```python
from context_manager import ContextManager
from meeting_assistant import GeminiMeetingAssistant, AssistantMode

# Create context manager
ctx_mgr = ContextManager()

# Add meeting info
ctx_mgr.set_meeting_info(
    project_name="AI Agent Development",
    meeting_topic="Q4 Sprint Planning",
    participants=["Chris", "Sarah", "Mike"],
    background="Building autonomous AI systems with GenAI SDK",
    objectives=[
        "Review Q3 accomplishments",
        "Prioritize Q4 features"
    ]
)

# Add key terms your team uses
ctx_mgr.add_key_terms({
    "MCP": "Model Context Protocol for tool integration",
    "Orchestrator": "Main agent coordinating sub-agents"
})

# Add reference files
await ctx_mgr.add_file("README.md", title="Project Docs")
await ctx_mgr.add_file("docs/architecture.pdf")
await ctx_mgr.add_folder("docs/", file_patterns=["*.md"])

# Create assistant with context
assistant = GeminiMeetingAssistant(
    mode=AssistantMode.ASSIST,
    user_name="Chris",
    context_manager=ctx_mgr  # Pass context here!
)

# Now the assistant knows about your project!
```

**Supported Files**: .txt, .md, .pdf, .docx, .py, .js, .json, images

See `context_examples.py` for more detailed usage patterns.

## Operating Modes Explained

### OBSERVE Mode
- **Silent monitoring**: Assistant never speaks
- **Provides insights**: Key points, action items, questions
- **Best for**: Taking notes, learning from meetings

### ASSIST Mode
- **Suggests responses**: When someone asks you a question
- **Manual control**: You decide when to speak
- **Best for**: Active participation with AI backup

### ACTIVE Mode
- **Automatic responses**: Speaks on your behalf
- **Context-aware**: Only responds when appropriate
- **Best for**: Multitasking, semi-automated participation

⚠️ **Note**: ACTIVE mode should be used carefully and with disclosure to meeting participants.

## Meeting Summary

After each meeting, get an automatic summary:

```python
summary = assistant.get_meeting_summary()

# Contains:
# - Main topics discussed
# - Key decisions made
# - Action items with owners
# - Open questions
# - Next steps
```

Transcripts are automatically saved to JSON files with timestamps.

## Configuration Options

### Audio Configuration

```python
from audio_transcription import AudioConfig

config = AudioConfig(
    sample_rate=16000,    # Hz
    channels=1,           # Mono
    chunk_duration=0.5,   # seconds
    device=None           # None = default device
)
```

### Voice Configuration

```python
from voice_synthesis import VoiceConfig, TTSProvider

config = VoiceConfig(
    provider=TTSProvider.ELEVENLABS,
    voice_id="your_cloned_voice_id",
    speed=1.0,      # 0.5 - 2.0
    pitch=0.0,      # -20 to 20
    volume_db=0.0   # Volume adjustment
)
```

### Gemini Configuration

```python
from google.genai import types

config = types.GenerateContentConfig(
    temperature=0.7,
    thinking_config=types.ThinkingConfig(
        thinking_budget=1024  # Enable thinking
    )
)
```

## System Requirements

- **Python**: 3.10+
- **RAM**: 4GB minimum (8GB recommended with Whisper)
- **Audio**: Microphone and speakers
- **Internet**: Required for cloud services (optional for local Whisper)

## Privacy & Ethics

⚠️ **Important Considerations**:

1. **Consent**: Always inform meeting participants about the assistant
2. **Recording Laws**: Check local laws about recording conversations
3. **Data Privacy**: Transcripts and audio are processed by cloud services
4. **Disclosure**: Make it clear when AI is responding on your behalf
5. **Context**: Use ACTIVE mode only in appropriate settings

## Troubleshooting

### Audio not capturing

```bash
# List available audio devices
python -c "from audio_transcription import AudioStreamCapture; \
           print(AudioStreamCapture().list_audio_devices())"
```

### Google Cloud authentication

```bash
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/service-account.json"
```

### Whisper running slow

- Use smaller model: `model_size="tiny"` or `model_size="base"`
- Or use GPU: Install with `pip install openai-whisper[cuda]`

### No voice output

Check audio player:
```bash
python -c "import sounddevice as sd; print(sd.query_devices())"
```

## Advanced Usage

### Custom System Instructions

```python
assistant = GeminiMeetingAssistant(
    mode=AssistantMode.ASSIST,
    user_name="Chris"
)

# Override system instruction
assistant.chat = client.chats.create(
    model='gemini-2.5-flash',
    config=types.GenerateContentConfig(
        system_instruction="""
        You are a technical meeting assistant for a software engineer.
        Focus on: architecture decisions, code reviews, sprint planning.
        Be concise and technical.
        """
    )
)
```

### Integrate with Meeting Platforms

For Zoom/Teams/Meet integration, capture system audio:

**macOS:**
- Use [BlackHole](https://github.com/ExistentialAudio/BlackHole) for system audio routing

**Windows:**
- Use [VB-Audio Virtual Cable](https://vb-audio.com/Cable/)

**Linux:**
- Use PulseAudio loopback

## Roadmap

- [ ] GUI interface with live transcript display
- [ ] Meeting platform integrations (Zoom SDK, Teams)
- [ ] Multi-language support
- [ ] Emotion detection and sentiment analysis
- [ ] Meeting recording and playback
- [ ] Calendar integration for automatic meeting detection
- [ ] Custom wake words for assistant activation
- [ ] Export summaries to Notion/Docs

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Submit a pull request

## License

MIT License - see LICENSE file for details

## Credits

Built with:
- [Google Gemini 2.5](https://ai.google.dev/) - AI analysis
- [Google Cloud Speech-to-Text](https://cloud.google.com/speech-to-text) - Transcription
- [OpenAI Whisper](https://openai.com/research/whisper) - Local STT
- [ElevenLabs](https://elevenlabs.io/) - Voice cloning
- [sounddevice](https://python-sounddevice.readthedocs.io/) - Audio I/O

## Support

For issues and questions:
- Open an issue on GitHub
- Check existing issues for solutions
- Review troubleshooting section above

---

**Made with ❤️ for better meetings**