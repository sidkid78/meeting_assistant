"""
Complete Meeting Assistant Application

This module provides the main application for the Gemini Meeting Assistant,
integrating all components into a cohesive system:

- Audio capture from microphone
- Real-time speech-to-text transcription (Google Cloud or Whisper)
- Gemini AI analysis and response generation
- Text-to-speech voice synthesis
- Context management for project-aware assistance
- Interactive CLI setup and configuration

The application supports three operating modes:
- OBSERVE: Silent monitoring with insights
- ASSIST: Suggest responses with manual control
- ACTIVE: Automatic responses on your behalf

Usage:
    python main.py

    The script will guide you through an interactive setup process to configure:
    - Your name and operating mode
    - Context files for project awareness
    - Transcription method (Google STT or Whisper)
    - Voice synthesis provider (Google TTS, ElevenLabs, or none)
    - Auto-response settings

Example:
    # Run with default settings
    python main.py
    
    # Or use programmatically
    from main import MeetingAssistantApp
    
    app = MeetingAssistantApp(
        user_name="Chris",
        mode=AssistantMode.ASSIST,
        use_google_stt=True,
        tts_provider=TTSProvider.GOOGLE
    )
    await app.start()

Requirements:
    - Google Cloud credentials for STT/TTS (optional)
    - ElevenLabs API key for voice cloning (optional)
    - Microphone access for audio capture
    - Internet connection for cloud services

The application saves transcripts and generates meeting summaries automatically.
Press Ctrl+C to stop the assistant gracefully.
"""
import asyncio
import signal
import sys
from typing import Optional
from datetime import datetime
from pathlib import Path
import json
import logging

from meeting_assistant import (
    GeminiMeetingAssistant,
    AssistantMode,
    TranscriptSegment
)
from audio_transcription import (
    AudioStreamCapture,
    GoogleSpeechTranscriber,
    WhisperTranscriber,
    AudioConfig
)
from voice_synthesis import (
    VoiceAssistant,
    TTSProvider,
    VoiceConfig
)
from context_manager import ContextManager

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('meeting_assistant.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class MeetingAssistantApp:
    """
    Complete meeting assistant application
    
    Orchestrates the full pipeline: audio capture → transcription → 
    Gemini analysis → voice synthesis. Handles real-time meeting processing
    with configurable operating modes and context awareness.
    
    Attributes:
        user_name: Name of the user for personalized responses
        mode: Operating mode (OBSERVE, ASSIST, or ACTIVE)
        auto_respond: Whether to automatically speak responses (ACTIVE mode)
        save_transcript: Whether to save meeting transcripts to disk
        is_running: Flag indicating if the assistant is currently active
        context_manager: Optional context manager with project knowledge
        assistant: Gemini meeting assistant instance
        audio_capture: Audio stream capture component
        transcriber: Speech-to-text transcriber (Google or Whisper)
        voice_assistant: Text-to-speech voice synthesis component
        transcript_log: List of all transcript segments for saving
    
    Example:
        >>> app = MeetingAssistantApp(
        ...     user_name="Chris",
        ...     mode=AssistantMode.ASSIST,
        ...     use_google_stt=True
        ... )
        >>> await app.start()
    """
    
    def __init__(
        self,
        user_name: str = "Chris",
        mode: AssistantMode = AssistantMode.OBSERVE,
        use_google_stt: bool = True,
        tts_provider: TTSProvider = TTSProvider.GOOGLE,
        auto_respond: bool = False,
        save_transcript: bool = True,
        context_manager: Optional[ContextManager] = None
    ):
        """
        Initialize the meeting assistant app
        
        Sets up all components: Gemini assistant, audio capture, transcription,
        and voice synthesis. Configures the assistant with the specified mode
        and optional context for project-aware responses.
        
        Args:
            user_name: Your name for personalized assistant responses
            mode: Operating mode (OBSERVE/ASSIST/ACTIVE)
            use_google_stt: If True, use Google Cloud STT; else use Whisper
            tts_provider: Text-to-speech provider (GOOGLE/ELEVENLABS/None)
            auto_respond: Automatically speak responses (only in ACTIVE mode)
            save_transcript: Save meeting transcript to JSON file
            context_manager: Optional context manager with pre-loaded files
                           for project-aware assistance
        
        Raises:
            Exception: If required API keys are missing or components fail to initialize
        """
        self.user_name = user_name
        self.mode = mode
        self.auto_respond = auto_respond
        self.save_transcript = save_transcript
        self.is_running = False
        self.context_manager = context_manager
        
        # Initialize components
        logger.info("Initializing meeting assistant...")
        
        # Gemini assistant with context
        self.assistant = GeminiMeetingAssistant(
            mode=mode,
            user_name=user_name,
            context_manager=context_manager
        )
        
        # Audio capture
        self.audio_capture = AudioStreamCapture()
        
        # Speech transcriber
        if use_google_stt:
            logger.info("Using Google Cloud Speech-to-Text")
            self.transcriber = GoogleSpeechTranscriber()
        else:
            logger.info("Using Whisper (local)")
            self.transcriber = WhisperTranscriber(model_size="base")
        
        # Voice synthesis
        try:
            self.voice_assistant = VoiceAssistant(
                provider=tts_provider
            )
        except Exception as e:
            logger.warning(f"Voice synthesis not available: {e}")
            self.voice_assistant = None
        
        # Transcript storage
        self.transcript_log = []
        
        logger.info(f"Meeting assistant ready in {mode.value} mode")

    async def start(self):
        """
        Start the meeting assistant
        
        Begins audio capture, transcription, and Gemini analysis. Runs until
        stopped by user interrupt (Ctrl+C) or programmatic stop() call.
        Automatically generates a meeting summary on shutdown.
        
        The assistant will:
        1. Capture audio from the default microphone
        2. Transcribe speech in real-time
        3. Analyze conversation with Gemini
        4. Display insights and suggested responses
        5. Optionally speak responses (in ACTIVE mode)
        
        Raises:
            Exception: If audio capture or transcription fails
        """
        self.is_running = True
        
        logger.info("=" * 80)
        logger.info("Meeting Assistant Started")
        logger.info(f"Mode: {self.mode.value}")
        logger.info(f"User: {self.user_name}")
        logger.info(f"Auto-respond: {self.auto_respond}")
        logger.info("=" * 80)
        
        # Set up signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        try:
            # Start audio capture
            audio_stream = self.audio_capture.start_capture()
            
            # Start transcription
            transcript_stream = self.transcriber.transcribe_stream(audio_stream)
            
            # Process transcripts with Gemini
            await self._process_meeting(transcript_stream)
            
        except Exception as e:
            logger.error(f"Error during meeting: {e}", exc_info=True)
        finally:
            await self.stop()

    async def _process_meeting(self, transcript_stream):
        """
        Process meeting transcript stream
        
        Continuously processes incoming transcript segments, logs them,
        analyzes with Gemini, and handles responses based on operating mode.
        
        Args:
            transcript_stream: Async stream of TranscriptSegment objects
                             from the speech transcriber
        """
        async for segment in transcript_stream:
            if not self.is_running:
                break
            
            # Log transcript
            self._log_transcript(segment)
            
            # Display transcript
            self._display_transcript(segment)
            
            # Process with Gemini
            try:
                result = await self.assistant.process_transcript_segment(segment)
                
                # Display insights
                self._display_insights(result)
                
                # Handle response if needed
                if result.get("type") == "response_needed":
                    await self._handle_response(result)
                
            except Exception as e:
                logger.error(f"Error processing segment: {e}")

    def _log_transcript(self, segment: TranscriptSegment):
        """
        Log transcript segment to memory
        
        Stores transcript segments for later saving to disk. Each segment
        includes timestamp, speaker, text, and confidence score.
        
        Args:
            segment: TranscriptSegment to log
        """
        self.transcript_log.append({
            "timestamp": segment.timestamp.isoformat(),
            "speaker": segment.speaker,
            "text": segment.text,
            "confidence": segment.confidence
        })

    def _display_transcript(self, segment: TranscriptSegment):
        """
        Display transcript segment in console
        
        Formats and prints the transcript with timestamp, speaker name,
        and confidence score (if less than 100%).
        
        Args:
            segment: TranscriptSegment to display
        """
        timestamp = segment.timestamp.strftime("%H:%M:%S")
        confidence = f"({segment.confidence:.2f})" if segment.confidence < 1.0 else ""
        
        print(f"\n[{timestamp}] {segment.speaker} {confidence}")
        print(f"  {segment.text}")

    def _display_insights(self, result: dict):
        """
        Display Gemini insights in console
        
        Formats and prints analysis results from Gemini, including:
        - Key points from the conversation
        - Action items identified
        - Questions raised
        - Suggested responses (with priority indicators)
        
        Args:
            result: Analysis result dictionary from Gemini assistant
        """
        result_type = result.get("type", "unknown")
        
        if result_type == "insight":
            # Display insights
            if result.get("key_points"):
                print("\n  💡 Key Points:")
                for point in result["key_points"]:
                    print(f"     • {point}")
            
            if result.get("action_items"):
                print("\n  ✓ Action Items:")
                for item in result["action_items"]:
                    print(f"     • {item}")
            
            if result.get("questions"):
                print("\n  ❓ Questions:")
                for question in result["questions"]:
                    print(f"     • {question}")
        
        elif result_type == "response_needed":
            # Display suggested response
            priority = result.get("priority", "medium")
            priority_emoji = {
                "low": "🔵",
                "medium": "🟡",
                "high": "🔴"
            }.get(priority, "⚪")
            
            print(f"\n  {priority_emoji} Response Suggested ({priority} priority)")
            
            if result.get("key_points"):
                print("  📌 Context:")
                for point in result["key_points"]:
                    print(f"     • {point}")
            
            if result.get("suggested_response"):
                print("\n  💬 Suggested Response:")
                print(f"     \"{result['suggested_response']}\"")

    async def _handle_response(self, result: dict):
        """
        Handle response generation and optionally speak it
        
        Behavior depends on operating mode:
        - ACTIVE mode with auto_respond: Automatically speaks the response
        - ASSIST mode: Displays response and waits for user confirmation
        - OBSERVE mode: No action (responses not generated in this mode)
        
        Args:
            result: Result dictionary from Gemini containing suggested_response
        """
        suggested_response = result.get("suggested_response", "")
        if not suggested_response:
            return
        
        # In ACTIVE mode with auto_respond, speak the response
        if self.mode == AssistantMode.ACTIVE and self.auto_respond:
            if self.voice_assistant:
                print("\n  🎤 Speaking response...")
                try:
                    await self.voice_assistant.speak(
                        suggested_response,
                        play=True
                    )
                except Exception as e:
                    logger.error(f"Error speaking response: {e}")
            else:
                print("\n  ⚠️  Voice synthesis not available")
        
        # In ASSIST mode, wait for user confirmation
        elif self.mode == AssistantMode.ASSIST:
            print("\n  ⏸️  Press Enter to speak this response, or 's' to skip...")
            # Note: In production, this would be a GUI button
            # For CLI demo, we skip this to avoid blocking

    async def stop(self):
        """
        Stop the meeting assistant gracefully
        
        Performs cleanup operations:
        1. Stops audio capture
        2. Saves transcript to disk (if enabled)
        3. Generates and displays meeting summary
        4. Logs shutdown completion
        """
        logger.info("Stopping meeting assistant...")
        self.is_running = False
        
        # Stop audio capture
        self.audio_capture.stop_capture()
        
        # Save transcript if requested
        if self.save_transcript and self.transcript_log:
            self._save_transcript()
        
        # Generate meeting summary
        logger.info("Generating meeting summary...")
        summary = self.assistant.get_meeting_summary()
        self._display_summary(summary)
        
        logger.info("Meeting assistant stopped")

    def _save_transcript(self):
        """
        Save transcript to JSON file
        
        Creates a timestamped JSON file containing:
        - Meeting metadata (user, mode, timestamps)
        - Complete transcript with all segments
        
        The file is saved in the current directory with format:
        meeting_transcript_YYYYMMDD_HHMMSS.json
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"meeting_transcript_{timestamp}.json"
        
        with open(filename, "w") as f:
            json.dump(
                {
                    "meeting_info": {
                        "user": self.user_name,
                        "mode": self.mode.value,
                        "started_at": self.assistant.meeting_context.started_at.isoformat(),
                        "ended_at": datetime.now().isoformat()
                    },
                    "transcript": self.transcript_log
                },
                f,
                indent=2
            )
        
        logger.info(f"Transcript saved to {filename}")

    def _display_summary(self, summary: dict):
        """
        Display meeting summary in console
        
        Formats and prints the Gemini-generated meeting summary,
        including key points, decisions, action items, and next steps.
        
        Args:
            summary: Summary dictionary from Gemini assistant
        """
        print("\n" + "=" * 80)
        print("MEETING SUMMARY")
        print("=" * 80)
        
        if "error" in summary:
            print(f"Error generating summary: {summary['error']}")
            return
        
        # Display summary sections
        for key, value in summary.items():
            if key == "type":
                continue
            
            print(f"\n{key.replace('_', ' ').title()}:")
            if isinstance(value, list):
                for item in value:
                    print(f"  • {item}")
            else:
                print(f"  {value}")
        
        print("\n" + "=" * 80)

    def _signal_handler(self, signum, frame):
        """
        Handle interrupt signals (Ctrl+C, SIGTERM)
        
        Sets the is_running flag to False, triggering graceful shutdown.
        
        Args:
            signum: Signal number
            frame: Current stack frame
        """
        logger.info("Interrupt received, stopping...")
        self.is_running = False


async def interactive_setup():
    """
    Interactive setup wizard for the meeting assistant
    
    Guides the user through configuration options:
    1. User name
    2. Context files (optional)
    3. Operating mode (OBSERVE/ASSIST/ACTIVE)
    4. Transcription method (Google STT or Whisper)
    5. Voice synthesis provider
    6. Auto-response settings
    
    After configuration, starts the meeting assistant and runs until
    interrupted by the user.
    
    Raises:
        Exception: If configuration fails or assistant cannot start
    """
    print("=" * 80)
    print("GEMINI MEETING ASSISTANT")
    print("=" * 80)
    
    # Get user name
    user_name = input("\nYour name (default: Chris): ").strip() or "Chris"
    
    # Set up context (NEW!)
    print("\n" + "=" * 80)
    print("CONTEXT SETUP (Optional)")
    print("=" * 80)
    print("\nProvide context files to help the assistant understand your project.")
    print("Examples: README.md, architecture docs, API specs, meeting notes")
    
    setup_context = input("\nWould you like to add context files? (y/n, default: n): ").strip().lower()
    
    context_manager = None
    if setup_context == 'y':
        context_manager = await setup_meeting_context()
    
    # Choose mode
    print("\n" + "=" * 80)
    print("OPERATING MODE")
    print("=" * 80)
    print("\nChoose operating mode:")
    print("1. OBSERVE - Just listen and provide insights (silent)")
    print("2. ASSIST - Suggest responses (you decide when to speak)")
    print("3. ACTIVE - Automatically respond on your behalf")
    
    mode_choice = input("Enter choice (1-3, default: 1): ").strip() or "1"
    mode_map = {
        "1": AssistantMode.OBSERVE,
        "2": AssistantMode.ASSIST,
        "3": AssistantMode.ACTIVE
    }
    mode = mode_map.get(mode_choice, AssistantMode.OBSERVE)
    
    # Choose transcription
    print("\n" + "=" * 80)
    print("TRANSCRIPTION")
    print("=" * 80)
    print("\nChoose transcription method:")
    print("1. Google Cloud Speech-to-Text (requires API key)")
    print("2. Whisper (local, no API required)")
    
    stt_choice = input("Enter choice (1-2, default: 2): ").strip() or "2"
    use_google_stt = (stt_choice == "1")
    
    # Choose TTS provider
    print("\n" + "=" * 80)
    print("VOICE SYNTHESIS")
    print("=" * 80)
    print("\nChoose voice synthesis:")
    print("1. Google Cloud TTS")
    print("2. ElevenLabs (best quality)")
    print("3. None (no voice)")
    
    tts_choice = input("Enter choice (1-3, default: 1): ").strip() or "1"
    tts_map = {
        "1": TTSProvider.GOOGLE,
        "2": TTSProvider.ELEVENLABS,
        "3": None
    }
    tts_provider = tts_map.get(tts_choice, TTSProvider.GOOGLE)
    
    # Auto-respond in ACTIVE mode
    auto_respond = False
    if mode == AssistantMode.ACTIVE and tts_provider:
        auto_respond_input = input(
            "\nAutomatically speak responses? (y/n, default: n): "
        ).strip().lower()
        auto_respond = (auto_respond_input == "y")
    
    # Create and start app
    print("\n" + "=" * 80)
    print("Starting meeting assistant...")
    if context_manager:
        summary = context_manager.get_summary()
        print(f"Context loaded: {summary['num_files']} files, {summary['num_key_terms']} key terms")
    print("Press Ctrl+C to stop")
    print("=" * 80 + "\n")
    
    try:
        app = MeetingAssistantApp(
            user_name=user_name,
            mode=mode,
            use_google_stt=use_google_stt,
            tts_provider=tts_provider,
            auto_respond=auto_respond,
            context_manager=context_manager
        )
        
        await app.start()
        
    except Exception as e:
        logger.error(f"Application error: {e}", exc_info=True)
        print(f"\n❌ Error: {e}")


async def setup_meeting_context() -> ContextManager:
    """
    Interactive context setup wizard
    
    Guides the user through adding context to the meeting assistant:
    1. Project information (name, topic, participants)
    2. Key terms and definitions
    3. Context files (documents, code, etc.)
    
    The context helps the assistant provide more relevant and accurate
    responses based on project-specific knowledge.
    
    Returns:
        ContextManager: Configured context manager with all added context
    
    Example:
        >>> context_mgr = await setup_meeting_context()
        >>> # User adds files and terms interactively
        >>> summary = context_mgr.get_summary()
        >>> print(f"Added {summary['num_files']} files")
    """
    context_mgr = ContextManager()
    
    # Project info
    print("\n--- Project Information ---")
    project_name = input("Project name (optional): ").strip()
    meeting_topic = input("Meeting topic (optional): ").strip()
    
    if project_name or meeting_topic:
        participants_input = input("Participants (comma-separated, optional): ").strip()
        participants = [p.strip() for p in participants_input.split(",")] if participants_input else []
        
        background = input("Background/context (optional): ").strip()
        
        context_mgr.set_meeting_info(
            project_name=project_name or None,
            meeting_topic=meeting_topic or None,
            participants=participants,
            background=background or None
        )
    
    # Key terms
    print("\n--- Key Terms & Definitions ---")
    print("Add important terms that will be discussed (press Enter to skip)")
    
    while True:
        term = input("Term (or press Enter to continue): ").strip()
        if not term:
            break
        definition = input(f"Definition of '{term}': ").strip()
        if definition:
            context_mgr.add_key_terms({term: definition})
    
    # Files
    print("\n--- Context Files ---")
    print("Add files to give the assistant background knowledge")
    print("Supported: .txt, .md, .pdf, .docx, .py, .js, .json, etc.")
    
    while True:
        file_path = input("\nFile path (or press Enter to continue): ").strip()
        if not file_path:
            break
        
        try:
            # Expand ~ for home directory
            file_path = Path(file_path).expanduser()
            
            if file_path.is_dir():
                print(f"'{file_path}' is a directory. Add all files? (y/n)")
                if input().strip().lower() == 'y':
                    patterns_input = input("File patterns (e.g., *.md,*.txt) or Enter for all: ").strip()
                    patterns = [p.strip() for p in patterns_input.split(",")] if patterns_input else None
                    added = await context_mgr.add_folder(file_path, file_patterns=patterns)
                    print(f"✓ Added {len(added)} files from {file_path}")
            else:
                title = input(f"Optional title (default: {file_path.name}): ").strip()
                description = input("Optional description: ").strip()
                
                await context_mgr.add_file(
                    file_path,
                    title=title or None,
                    description=description or None
                )
                print(f"✓ Added {file_path.name}")
        
        except Exception as e:
            print(f"❌ Error adding file: {e}")
    
    # Summary
    summary = context_mgr.get_summary()
    print("\n--- Context Summary ---")
    print(f"Project: {summary['project_name'] or 'Not set'}")
    print(f"Topic: {summary['meeting_topic'] or 'Not set'}")
    print(f"Files: {summary['num_files']}")
    print(f"Key terms: {summary['num_key_terms']}")
    print(f"Total size: {summary['total_file_size'] / 1024:.1f} KB")
    
    return context_mgr


def main():
    """
    Main entry point for the meeting assistant application
    
    Runs the interactive setup wizard and starts the meeting assistant.
    Handles keyboard interrupts gracefully for clean shutdown.
    """
    try:
        asyncio.run(interactive_setup())
    except KeyboardInterrupt:
        print("\n\nShutting down...")


if __name__ == "__main__":
    main()