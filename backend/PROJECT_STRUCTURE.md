# Project Structure

```
gemini_meeting_assistant/
│
├── meeting_assistant.py          # Core Gemini assistant logic
│   ├── GeminiMeetingAssistant    # Main assistant class
│   ├── AssistantMode              # Operating modes (OBSERVE/ASSIST/ACTIVE)
│   ├── MeetingContext             # Meeting state management
│   └── TranscriptSegment          # Transcript data structure
│
├── audio_transcription.py         # Audio capture and STT
│   ├── AudioStreamCapture         # Microphone/system audio capture
│   ├── GoogleSpeechTranscriber    # Google Cloud Speech-to-Text
│   ├── WhisperTranscriber         # Local Whisper transcription
│   └── AudioConfig                # Audio configuration
│
├── voice_synthesis.py             # TTS and voice cloning
│   ├── VoiceAssistant             # Main voice synthesis interface
│   ├── GoogleTTS                  # Google Cloud TTS
│   ├── ElevenLabsTTS              # ElevenLabs with voice cloning
│   └── AudioPlayer                # Audio playback
│
├── main.py                        # Main application
│   └── MeetingAssistantApp        # Complete app integrating all components
│
├── config_template.py             # Configuration templates
│   ├── AssistantConfig            # Main config class
│   ├── OBSERVE_CONFIG             # Pre-configured for observe mode
│   ├── ASSIST_CONFIG              # Pre-configured for assist mode
│   ├── ACTIVE_CONFIG              # Pre-configured for active mode
│   ├── TECHNICAL_MEETING_CONFIG   # For engineering meetings
│   └── BUSINESS_MEETING_CONFIG    # For business meetings
│
├── demo.py                        # Demo/testing script
│   ├── simulate_meeting()         # Simulated meeting test
│   └── test_modes()               # Test different modes
│
├── requirements.txt               # Python dependencies
├── .env.template                  # Environment variables template
│
├── README.md                      # Complete documentation
├── QUICKSTART.md                  # Quick start guide
└── PROJECT_STRUCTURE.md           # This file
```

## Core Components

### 1. Meeting Assistant (`meeting_assistant.py`)

**Purpose**: Core AI logic using Gemini 2.5 for meeting analysis

**Key Classes**:

- `GeminiMeetingAssistant`: Main assistant with configurable operating modes
- `MeetingContext`: Tracks meeting state, participants, action items
- `TranscriptSegment`: Represents a piece of transcribed audio

**Key Features**:

- Real-time transcript analysis
- Context-aware response generation
- Three operating modes (OBSERVE/ASSIST/ACTIVE)
- Meeting summarization
- Action item tracking

**Usage**:

```python
from meeting_assistant import GeminiMeetingAssistant, AssistantMode

assistant = GeminiMeetingAssistant(
    mode=AssistantMode.ASSIST,
    user_name="Chris"
)

result = await assistant.process_transcript_segment(segment)
```

### 2. Audio Transcription (`audio_transcription.py`)

**Purpose**: Capture audio and convert to text in real-time

**Key Classes**:

- `AudioStreamCapture`: Captures microphone/system audio
- `GoogleSpeechTranscriber`: Google Cloud STT with speaker diarization
- `WhisperTranscriber`: Local transcription with OpenAI Whisper

**Key Features**:

- Real-time audio streaming
- Multiple audio source support
- Speaker identification (Google STT only)
- Configurable sample rates and channels

**Usage**:

```python
from audio_transcription import AudioStreamCapture, WhisperTranscriber

capture = AudioStreamCapture()
transcriber = WhisperTranscriber(model_size="base")

audio_stream = capture.start_capture()
transcript_stream = transcriber.transcribe_stream(audio_stream)

async for segment in transcript_stream:
    print(f"{segment.speaker}: {segment.text}")
```

### 3. Voice Synthesis (`voice_synthesis.py`)

**Purpose**: Convert text responses to speech with voice cloning

**Key Classes**:

- `VoiceAssistant`: High-level interface for TTS
- `GoogleTTS`: Google Cloud Text-to-Speech
- `ElevenLabsTTS`: ElevenLabs with voice cloning support
- `AudioPlayer`: Audio playback utilities

**Key Features**:

- Multiple TTS providers
- Voice cloning (ElevenLabs)
- Speed/pitch control
- Audio playback and saving

**Usage**:

```python
from voice_synthesis import VoiceAssistant, TTSProvider

assistant = VoiceAssistant(
    provider=TTSProvider.ELEVENLABS,
    voice_id="your_cloned_voice_id"
)

await assistant.speak("This is my response", play=True)
```

### 4. Main Application (`main.py`)

**Purpose**: Integrate all components into a complete system

**Key Class**:

- `MeetingAssistantApp`: Orchestrates audio capture, transcription, analysis, and synthesis

**Key Features**:

- Interactive setup
- Real-time processing pipeline
- Automatic transcript logging
- Meeting summaries
- Graceful shutdown

**Usage**:

```python
from main import MeetingAssistantApp
from meeting_assistant import AssistantMode

app = MeetingAssistantApp(
    user_name="Chris",
    mode=AssistantMode.ASSIST,
    use_google_stt=True,
    auto_respond=False
)

await app.start()
```

### 5. Configuration (`config_template.py`)

**Purpose**: Pre-configured templates for different use cases

**Key Configs**:

- `OBSERVE_CONFIG`: Silent monitoring
- `ASSIST_CONFIG`: Response suggestions
- `ACTIVE_CONFIG`: Auto-respond
- `TECHNICAL_MEETING_CONFIG`: Engineering meetings
- `BUSINESS_MEETING_CONFIG`: Business meetings

**Usage**:

```python
from config_template import load_config

config = load_config("technical")
# Use config to initialize app
```

## Data Flow

```
Microphone
    ↓
Audio Capture (sounddevice)
    ↓
Audio Chunks
    ↓
Speech-to-Text (Google/Whisper)
    ↓
Transcript Segments
    ↓
Gemini Analysis
    ↓
Insights + Responses
    ↓
Text-to-Speech (Google/ElevenLabs)
    ↓
Audio Output
    ↓
Speakers
```

## State Management

### Meeting Context

- Participants list
- Meeting topic
- Key points
- Action items
- Questions asked
- Start time

### Transcript Buffer

- Last N segments (default: 50)
- Speaker information
- Timestamps
- Confidence scores

### Chat History

- Maintained by Gemini chat session
- Includes all analysis and responses
- Enables context-aware follow-ups

## Operating Modes

### OBSERVE Mode

```
Audio → Transcription → Analysis → Insights Display
                                     (No response generation)
```

### ASSIST Mode

```
Audio → Transcription → Analysis → Response Suggestion → Manual Approval → TTS
                                     └─ Insights Display
```

### ACTIVE Mode

```
Audio → Transcription → Analysis → Auto Response → TTS → Audio Output
                                     └─ Insights Display
```

## Extension Points

### Custom System Instructions

Override the default system instruction to customize assistant behavior:

```python
assistant.chat = client.chats.create(
    model='gemini-2.5-flash',
    config=types.GenerateContentConfig(
        system_instruction="Your custom instructions here"
    )
)
```

### Custom Analysis Prompts

Modify `_build_analysis_prompt()` in `meeting_assistant.py` to change how transcripts are analyzed.

### Custom Response Logic

Modify `_should_respond()` to customize when the assistant generates responses.

### Additional Tools

Add function calling tools to enable custom capabilities:

```python
def get_calendar_info(date: str) -> str:
    """Get calendar information"""
    return "Your schedule for that date"

config = types.GenerateContentConfig(
    tools=[get_calendar_info]
)
```

## Testing Strategy

1. **Unit Tests**: Test individual components

   ```bash
   python -m pytest tests/
   ```

2. **Demo Mode**: Test with simulated data

   ```bash
   python demo.py
   ```

3. **Audio Tests**: Test audio capture and transcription

   ```bash
   python audio_transcription.py
   ```

4. **Integration Tests**: Test full pipeline

   ```bash
   python main.py
   ```

## Performance Considerations

### Latency

- Audio chunk size: 0.5s (configurable)
- Transcription: ~1-2s delay
- Gemini analysis: ~1-3s
- TTS: ~1-2s
- **Total latency**: ~3-7 seconds

### Optimization Tips

1. Use Gemini 2.5 Flash (faster than Pro)
2. Enable thinking only when needed
3. Reduce thinking_budget for lower latency
4. Use local Whisper for offline operation
5. Pre-load models at startup

### Resource Usage

- **Memory**: 2-4GB (with Whisper)
- **CPU**: Moderate (audio processing)
- **GPU**: Optional (speeds up Whisper)
- **Network**: Moderate (cloud services)

## Security & Privacy

### Data Handling

- Audio: Processed in memory, not saved by default
- Transcripts: Saved locally (optional)
- API Keys: Stored in environment variables
- Meeting Context: Kept in memory only

### Best Practices

1. Use environment variables for API keys
2. Enable transcript saving only when needed
3. Clear transcripts regularly
4. Use local Whisper for sensitive meetings
5. Always disclose assistant usage to participants

## Future Enhancements

### Planned Features

- [ ] GUI with live transcript display
- [ ] Meeting platform integrations (Zoom SDK)
- [ ] Multi-language support
- [ ] Emotion detection
- [ ] Meeting recording
- [ ] Calendar integration
- [ ] Export to Notion/Docs
- [ ] Wake word activation
- [ ] Mobile app

### Extension Ideas

- Custom domain knowledge bases
- Company-specific jargon learning
- Automated follow-up emails
- Action item tracking in project management tools
- Meeting quality metrics
- Speaker time analysis

## Troubleshooting Guide

### Common Issues

1. **"Module not found"**

   ```bash
   pip install -r requirements.txt
   ```

2. **"API authentication failed"**

   ```bash
   export GEMINI_API_KEY="your_key"
   ```

3. **"Audio device not found"**

   ```python
   from audio_transcription import AudioStreamCapture
   print(AudioStreamCapture().list_audio_devices())
   ```

4. **"Whisper too slow"**
   - Use smaller model: `model_size="tiny"`
   - Use GPU: Install CUDA support

5. **"No audio output"**
   - Check system audio settings
   - Verify sounddevice installation
   - Test with: `python -c "import sounddevice; sounddevice.play([0.1]*8000)"`

## Development Workflow

### Adding a New Feature

1. **Design**: Define the feature requirements
2. **Implement**: Add code to appropriate module
3. **Test**: Create tests in demo.py
4. **Document**: Update README and this file
5. **Review**: Test with real meetings

### Code Style

- Follow PEP 8
- Use type hints
- Add docstrings for all public methods
- Keep functions focused and small
- Use meaningful variable names

### Git Workflow

```bash
git checkout -b feature/your-feature
# Make changes
git commit -m "Add your feature"
git push origin feature/your-feature
# Create pull request
```

## Resources

### Documentation

- [Gemini API Docs](https://ai.google.dev/gemini-api/docs)
- [Google Cloud Speech-to-Text](https://cloud.google.com/speech-to-text/docs)
- [OpenAI Whisper](https://github.com/openai/whisper)
- [ElevenLabs Docs](https://elevenlabs.io/docs)

### Dependencies

- `google-genai`: Gemini API client
- `sounddevice`: Audio I/O
- `google-cloud-speech`: Google STT
- `openai-whisper`: Local transcription
- `elevenlabs`: Voice synthesis

### Community

- Issues: GitHub Issues
- Discussions: GitHub Discussions
- Updates: Follow project releases

---

**Last Updated**: 2025
**Version**: 1.0.0
**Maintainer**: Chris