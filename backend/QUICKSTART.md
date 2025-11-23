# Quick Start Guide

Get your Gemini Meeting Assistant running in 10 minutes!

## Step 1: Install Dependencies (2 minutes)

```bash
# Basic installation (Whisper for local transcription)
pip install google-genai sounddevice soundfile numpy openai-whisper

# Or install everything with requirements.txt
pip install -r requirements.txt
```

## Step 2: Set Up API Keys (3 minutes)

### Gemini API Key (Required)

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Create a new API key
3. Set environment variable:

```bash
export GEMINI_API_KEY="your_key_here"

# Or add to ~/.bashrc or ~/.zshrc:
echo 'export GEMINI_API_KEY="your_key_here"' >> ~/.bashrc
source ~/.bashrc
```

### Optional: Google Cloud (for better STT/TTS)

1. Create a project at [Google Cloud Console](https://console.cloud.google.com/)
2. Enable Speech-to-Text and Text-to-Speech APIs
3. Create a service account and download JSON key
4. Set credentials:

```bash
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/service-account.json"
```

### Optional: ElevenLabs (for voice cloning)

1. Sign up at [ElevenLabs](https://elevenlabs.io/)
2. Get your API key from settings
3. Set environment variable:

```bash
export ELEVENLABS_API_KEY="your_key_here"
```

## Step 3: Test Basic Functionality (2 minutes)

Run the demo to verify everything works:

```bash
python demo.py
```

Choose option 1 to simulate a full meeting. This tests Gemini integration without requiring audio.

## Step 4: Test Audio Capture (3 minutes)

Test your microphone:

```bash
python audio_transcription.py
```

This will:
1. List available audio devices
2. Let you choose Whisper (local) or Google STT
3. Capture and transcribe your speech

Speak into your microphone and verify the transcription appears.

## Step 5: Run Full Assistant

Now you're ready for the real thing!

```bash
python main.py
```

Follow the interactive prompts to configure:
- Your name
- **Context files (NEW!)** - Add project docs for smarter responses
- Operating mode
- Transcription method
- Voice synthesis

### Adding Context (Optional but Recommended)

When prompted, add context to make your assistant smarter:

```
CONTEXT SETUP (Optional)

Would you like to add context files? (y/n): y

--- Project Information ---
Project name: AI Agent Development
Meeting topic: Q4 Planning

--- Key Terms ---
Term: MCP
Definition: Model Context Protocol

--- Context Files ---
File path: README.md
✓ Added README.md
```

With context, the assistant will understand your project-specific terminology and can reference your documentation!

## Testing Different Scenarios

### Test 1: Silent Observer (No APIs needed)

```bash
# Uses Whisper (local) and no voice
python main.py
```
- Name: Chris
- Mode: 1 (OBSERVE)
- Transcription: 2 (Whisper)
- Voice: 3 (None)

Just observe and take notes!

### Test 2: Response Assistant (Gemini + Whisper)

```bash
python main.py
```
- Name: Chris
- Mode: 2 (ASSIST)
- Transcription: 2 (Whisper)
- Voice: 1 (Google TTS)

Get response suggestions when someone asks you a question!

### Test 3: Active Mode (Full features)

```bash
python main.py
```
- Name: Chris
- Mode: 3 (ACTIVE)
- Transcription: 1 (Google Cloud STT)
- Voice: 2 (ElevenLabs)
- Auto-respond: y

Automatically respond with your cloned voice!

## Voice Cloning Setup (Optional)

To use your own voice:

1. Record 5-10 audio samples (1-2 minutes each)
   - Clear audio quality
   - Various emotions/tones
   - Different topics

2. Run the voice cloning script:

```python
from voice_synthesis import ElevenLabsTTS

tts = ElevenLabsTTS(api_key="your_key")

voice_id = await tts.clone_voice(
    name="Chris Meeting Voice",
    audio_files=[
        "sample1.mp3",
        "sample2.mp3",
        "sample3.mp3",
    ]
)

print(f"Voice ID: {voice_id}")
# Save this ID for future use
```

3. Use your voice ID in config:

```python
from config_template import AssistantConfig
from voice_synthesis import TTSProvider

config = AssistantConfig(
    tts_provider=TTSProvider.ELEVENLABS,
    tts_voice_id="your_voice_id_here"
)
```

## Troubleshooting

### "No module named 'google.genai'"
```bash
pip install google-genai
```

### "Audio device not found"
```bash
# List devices
python -c "import sounddevice; print(sounddevice.query_devices())"

# Then specify device in config
```

### "Google Cloud authentication failed"
```bash
# Make sure credentials are set
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/key.json"

# Or use gcloud
gcloud auth application-default login
```

### "Whisper is slow"
```bash
# Use smaller model
# In audio_transcription.py, change:
# WhisperTranscriber(model_size="tiny")  # instead of "base"
```

### "Permission denied for microphone"
- macOS: System Preferences → Security & Privacy → Microphone
- Windows: Settings → Privacy → Microphone
- Linux: Check PulseAudio permissions

## Usage Tips

### Getting the Best Results

1. **Good Audio Quality**
   - Use a good microphone
   - Minimize background noise
   - Speak clearly

2. **Meeting Context**
   - Let the assistant know the meeting topic
   - Include key participants' names
   - Mention important context upfront

3. **Response Control**
   - Use OBSERVE mode for important meetings where you need full control
   - Use ASSIST mode for support with manual approval
   - Use ACTIVE mode carefully and with disclosure

### Meeting Best Practices

1. **Start of Meeting**
   - Brief the assistant on meeting purpose
   - Introduce participants
   - Set expectations for when to respond

2. **During Meeting**
   - Monitor the insights displayed
   - Review suggested responses before speaking
   - Adjust mode if needed (switch to OBSERVE if too active)

3. **End of Meeting**
   - Review the generated summary
   - Export important action items
   - Save transcript for records

## Next Steps

Once comfortable with basics:

1. **Customize System Instructions**
   - Edit `config_template.py`
   - Create templates for different meeting types
   - Add company-specific context

2. **Integrate with Tools**
   - Export summaries to Notion
   - Send action items to Slack
   - Update calendar with follow-ups

3. **Advanced Features**
   - Set up wake words for activation
   - Add custom function calling for domain-specific tasks
   - Integrate with meeting platforms (Zoom SDK)

## Example Workflow

Here's a typical workflow:

```bash
# Morning standup (quick sync)
python main.py
# Mode: OBSERVE (just take notes)

# Client call (need backup)
python main.py
# Mode: ASSIST (suggest responses)

# Late night European call (autopilot)
python main.py
# Mode: ACTIVE (auto-respond)
```

## Getting Help

If you run into issues:

1. Check the main README.md
2. Run `python demo.py` to verify basic setup
3. Check logs in `meeting_assistant.log`
4. Review error messages carefully

## What's Covered

After completing this guide, you should be able to:
- ✅ Capture audio from your microphone
- ✅ Transcribe speech in real-time
- ✅ Analyze conversations with Gemini
- ✅ Generate intelligent responses
- ✅ Synthesize speech (optional)
- ✅ Get meeting summaries and action items

You're all set! 🚀

---

**Pro Tip**: Start with OBSERVE mode for your first few meetings to get comfortable with how the assistant works, then gradually move to ASSIST and ACTIVE modes as you gain confidence.