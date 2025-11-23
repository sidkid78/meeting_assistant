from main import MeetingAssistantApp 
from meeting_assistant import AssistantMode 
import asyncio

app = MeetingAssistantApp(
    user_name="Chris",
    mode=AssistantMode.OBSERVE,
    use_google_stt=False,
    tts_provider=None,
    auto_respond=False 
)

asyncio.run(app.start())


# For production (with all features)
# from voice_synthesis import TTSProvider 

# app = MeetingAssistantApp(
#     user_name="Chris",
#     mode=AssistantMode.ASSIST,
#     use_google_stt=True,
#     tts_provider=TTSProvider.ELEVENLABS,
#     auto_response=False
# )