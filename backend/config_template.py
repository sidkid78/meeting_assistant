"""
Configuration file for Gemini Meeting Assistant
Copy this to config.py and customize for your setup
"""
from dataclasses import dataclass
from typing import Optional
from meeting_assistant import AssistantMode
from voice_synthesis import TTSProvider


@dataclass
class AssistantConfig:
    """Main configuration for the meeting assistant"""
    
    # User settings
    user_name: str = "Chris"
    
    # Operating mode
    mode: AssistantMode = AssistantMode.ASSIST
    auto_respond: bool = False  # Only works in ACTIVE mode
    
    # Speech-to-Text
    use_google_stt: bool = False  # False = use Whisper (local)
    stt_language: str = "en-US"
    enable_speaker_diarization: bool = True
    
    # Text-to-Speech
    tts_provider: Optional[TTSProvider] = TTSProvider.GOOGLE
    tts_voice_id: Optional[str] = None  # Your cloned voice ID
    tts_speed: float = 1.0
    tts_pitch: float = 0.0
    
    # Audio settings
    audio_sample_rate: int = 16000
    audio_channels: int = 1
    audio_device: Optional[int] = None  # None = default device
    
    # Gemini settings
    gemini_model: str = "gemini-2.5-flash"
    gemini_temperature: float = 0.7
    thinking_budget: int = 1024  # 0 to disable thinking
    
    # Meeting settings
    save_transcripts: bool = True
    transcript_dir: str = "./transcripts"
    
    # Advanced settings
    max_transcript_buffer: int = 50  # Keep last N segments
    response_confidence_threshold: float = 0.8
    
    # Custom system instruction (optional)
    custom_system_instruction: Optional[str] = None


# Example configurations for different use cases

OBSERVE_CONFIG = AssistantConfig(
    user_name="Chris",
    mode=AssistantMode.OBSERVE,
    use_google_stt=False,  # Use local Whisper
    tts_provider=None,  # No voice needed in observe mode
    save_transcripts=True
)

ASSIST_CONFIG = AssistantConfig(
    user_name="Chris",
    mode=AssistantMode.ASSIST,
    use_google_stt=True,  # Better accuracy with Google
    tts_provider=TTSProvider.ELEVENLABS,
    auto_respond=False,  # Manual control
    save_transcripts=True
)

ACTIVE_CONFIG = AssistantConfig(
    user_name="Chris",
    mode=AssistantMode.ACTIVE,
    use_google_stt=True,
    tts_provider=TTSProvider.ELEVENLABS,
    auto_respond=True,  # Automatically speak responses
    save_transcripts=True
)

# Technical meeting configuration
TECHNICAL_MEETING_CONFIG = AssistantConfig(
    user_name="Chris",
    mode=AssistantMode.ASSIST,
    use_google_stt=True,
    tts_provider=TTSProvider.ELEVENLABS,
    custom_system_instruction="""
    You are a technical meeting assistant for a software engineer.
    
    Focus on:
    - Architecture and design decisions
    - Technical implementation details
    - Code review and best practices
    - Sprint planning and estimation
    - Technical blockers and dependencies
    
    Keep responses:
    - Technical and precise
    - Concise but comprehensive
    - Action-oriented
    
    Avoid:
    - Marketing or sales language
    - Over-simplification
    - Speculation without data
    """
)

# Sales/Business meeting configuration
BUSINESS_MEETING_CONFIG = AssistantConfig(
    user_name="Chris",
    mode=AssistantMode.ASSIST,
    use_google_stt=True,
    tts_provider=TTSProvider.ELEVENLABS,
    custom_system_instruction="""
    You are a business meeting assistant for a technical founder.
    
    Focus on:
    - Customer requirements and pain points
    - Business value and ROI
    - Timeline and resource commitments
    - Risk assessment
    - Strategic alignment
    
    Keep responses:
    - Business-focused with technical credibility
    - Clear about capabilities and limitations
    - Focused on value delivery
    
    Translate between:
    - Technical implementation → Business value
    - Business requirements → Technical feasibility
    """
)


# Load configuration
def load_config(config_name: str = "default") -> AssistantConfig:
    """
    Load a configuration by name
    
    Args:
        config_name: Configuration name (default, observe, assist, active, technical, business)
        
    Returns:
        AssistantConfig instance
    """
    configs = {
        "default": ASSIST_CONFIG,
        "observe": OBSERVE_CONFIG,
        "assist": ASSIST_CONFIG,
        "active": ACTIVE_CONFIG,
        "technical": TECHNICAL_MEETING_CONFIG,
        "business": BUSINESS_MEETING_CONFIG,
    }
    
    return configs.get(config_name, ASSIST_CONFIG)


# Quick start configurations
if __name__ == "__main__":
    print("Available configurations:\n")
    
    configs = {
        "observe": ("OBSERVE Mode", "Silent monitoring with insights"),
        "assist": ("ASSIST Mode", "Suggest responses, manual control"),
        "active": ("ACTIVE Mode", "Auto-respond on your behalf"),
        "technical": ("Technical Meetings", "Engineering/architecture focus"),
        "business": ("Business Meetings", "Customer/business focus"),
    }
    
    for name, (title, desc) in configs.items():
        print(f"  {name:12} - {title:20} - {desc}")
    
    print("\nUsage:")
    print("  from config import load_config")
    print('  config = load_config("technical")')