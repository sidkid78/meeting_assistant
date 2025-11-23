"""
Real-time Gemini Meeting Assistant

This module provides an intelligent meeting assistant that uses Google's Gemini API
to listen to meetings, provide real-time insights, and optionally respond on behalf
of the user.

Features:
    - Real-time transcript processing and analysis
    - Context-aware insights and suggestions
    - Multiple operating modes (observe, assist, active)
    - Meeting summary generation
    - Action item tracking
    - Integration with ContextManager for enhanced context

Classes:
    AssistantMode: Enum defining operating modes for the assistant
    MeetingContext: Dataclass maintaining current meeting state
    TranscriptSegment: Dataclass representing a segment of transcribed audio
    GeminiMeetingAssistant: Main assistant class for meeting intelligence

Example:
    Basic usage with default settings:
    
        assistant = GeminiMeetingAssistant(
            mode=AssistantMode.ASSIST,
            user_name="Chris"
        )
        
        segment = TranscriptSegment(
            speaker="Sarah",
            text="Chris, what's the status on the project?",
            timestamp=datetime.now()
        )
        
        result = await assistant.process_transcript_segment(segment)
        print(result['suggested_response'])
    
    Advanced usage with context manager:
    
        context_mgr = ContextManager()
        context_mgr.add_file("project_docs.pdf")
        
        assistant = GeminiMeetingAssistant(
            mode=AssistantMode.ACTIVE,
            user_name="Chris",
            context_manager=context_mgr
        )
        
        # Process transcript stream
        async for insight in assistant.stream_insights(transcript_stream):
            if insight['type'] == 'response_needed':
                print(f"Suggested: {insight['suggested_response']}")

Dependencies:
    - google-genai: For Gemini API access
    - context_manager: For enhanced context management (optional)

Author: Assistant
Version: 1.0.0
"""
import asyncio
import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field
from enum import Enum
import logging

from google import genai
from google.genai import types
from context_manager import ContextManager, MeetingContextInfo

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AssistantMode(Enum):
    """Operating modes for the assistant"""
    OBSERVE = "observe"  # Just listen and provide insights
    ASSIST = "assist"    # Suggest responses
    ACTIVE = "active"    # Can respond on your behalf


@dataclass
class MeetingContext:
    """Maintains context about the current meeting"""
    participants: List[str] = field(default_factory=list)
    topic: Optional[str] = None
    key_points: List[str] = field(default_factory=list)
    action_items: List[str] = field(default_factory=list)
    questions_asked: List[str] = field(default_factory=list)
    started_at: datetime = field(default_factory=datetime.now)


@dataclass
class TranscriptSegment:
    """A segment of transcribed audio"""
    speaker: str
    text: str
    timestamp: datetime
    confidence: float = 1.0


class GeminiMeetingAssistant:
    """
    Real-time meeting assistant using Gemini
    
    Listens to meeting audio, provides insights, and can respond
    """
    
    SYSTEM_INSTRUCTION = """You are an intelligent meeting assistant. Your role is to:

1. **Listen Actively**: Follow the conversation closely and understand context
2. **Provide Insights**: Identify key points, decisions, and action items
3. **Ask Clarifying Questions**: When something is unclear or needs follow-up
4. **Suggest Responses**: Propose helpful responses when the user might need assistance
5. **Track Context**: Remember important details, names, and topics

**Response Format**:
- Keep insights concise and actionable
- Mark urgency levels (low/medium/high) for follow-ups
- Distinguish between observations and suggestions
- Be professional but conversational

**When to Respond**:
- Someone asks a direct question to the user
- Critical information is requested
- An important decision point is reached
- User explicitly asks for help

**When to Stay Silent**:
- Casual conversation
- User is actively engaged
- Topic is outside your knowledge
- Speculation would be unhelpful

Always be helpful, never interrupt unnecessarily, and maintain context throughout the meeting.
"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        mode: AssistantMode = AssistantMode.OBSERVE,
        user_name: str = "You",
        context_manager: Optional[ContextManager] = None
    ):
        """
        Initialize the meeting assistant
        
        Args:
            api_key: Gemini API key (uses env var if not provided)
            mode: Operating mode for the assistant
            user_name: Your name for the assistant to use
            context_manager: Optional context manager with pre-loaded files
        """
        self.client = genai.Client(api_key=api_key)
        self.mode = mode
        self.user_name = user_name
        self.meeting_context = MeetingContext()
        self.transcript_buffer: List[TranscriptSegment] = []
        self.chat: Optional[Any] = None
        self.context_manager = context_manager
        
        # Update meeting context from context manager if provided
        if context_manager and context_manager.meeting_info:
            info = context_manager.meeting_info
            if info.participants:
                self.meeting_context.participants = info.participants
            if info.meeting_topic:
                self.meeting_context.topic = info.meeting_topic
        
        # Create chat session with system instructions
        self._initialize_chat()
        
        logger.info(f"Meeting assistant initialized in {mode.value} mode")
        if context_manager:
            summary = context_manager.get_summary()
            logger.info(f"Context loaded: {summary['num_files']} files, {summary['num_key_terms']} key terms")

    def _initialize_chat(self):
        """Initialize the Gemini chat session with context"""
        # Build system instruction with context if available
        system_instruction = self.SYSTEM_INSTRUCTION
        if self.context_manager:
            system_instruction = self.context_manager.build_enriched_system_instruction(
                self.SYSTEM_INSTRUCTION
            )
            logger.info("Using enriched system instruction with context")
        
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.7,
            thinking_config=types.ThinkingConfig(
                thinking_budget=1024  # Enable thinking for better reasoning
            )
        )
        
        self.chat = self.client.chats.create(
            model='gemini-2.5-flash',
            config=config
        )
        
        # Send initial context messages if available
        if self.context_manager:
            initial_messages = self.context_manager.create_initial_context_message()
            if initial_messages:
                logger.info(f"Loading {len(initial_messages)} context messages")
                # Note: These are already added to chat history via create
        
        logger.info("Chat session initialized")

    async def process_transcript_segment(
        self,
        segment: TranscriptSegment
    ) -> Dict[str, Any]:
        """
        Process a new transcript segment and get insights
        
        Args:
            segment: New transcript segment from speech-to-text
            
        Returns:
            Dictionary with insights, suggestions, and potential responses
        """
        # Add to buffer
        self.transcript_buffer.append(segment)
        
        # Keep last 50 segments to manage context
        if len(self.transcript_buffer) > 50:
            self.transcript_buffer = self.transcript_buffer[-50:]
        
        # Build context for Gemini
        context = self._build_context()
        
        # Determine if we need to respond
        needs_response = self._should_respond(segment)
        
        # Build prompt based on mode and context
        prompt = self._build_analysis_prompt(segment, context, needs_response)
        
        try:
            # Get response from Gemini
            response = self.chat.send_message(prompt)
            
            # Parse response
            result = self._parse_gemini_response(response.text)
            
            logger.info(f"Processed segment: {result.get('type', 'unknown')}")
            return result
            
        except Exception as e:
            logger.error(f"Error processing segment: {e}")
            return {"error": str(e)}

    def _build_context(self) -> str:
        """Build context string from recent transcript"""
        if not self.transcript_buffer:
            return "Meeting just started."
        
        context_parts = []
        
        # Add meeting metadata
        if self.meeting_context.topic:
            context_parts.append(f"Topic: {self.meeting_context.topic}")
        
        if self.meeting_context.participants:
            context_parts.append(
                f"Participants: {', '.join(self.meeting_context.participants)}"
            )
        
        # Add recent transcript (last 10 segments)
        recent_segments = self.transcript_buffer[-10:]
        transcript = "\n".join([
            f"{seg.speaker}: {seg.text}"
            for seg in recent_segments
        ])
        context_parts.append(f"\nRecent conversation:\n{transcript}")
        
        return "\n\n".join(context_parts)

    def _should_respond(self, segment: TranscriptSegment) -> bool:
        """Determine if assistant should generate a response"""
        text_lower = segment.text.lower()
        
        # Check if user is being addressed
        user_addressed = (
            self.user_name.lower() in text_lower or
            "you" in text_lower or
            "?" in segment.text  # Questions often directed at user
        )
        
        # In ACTIVE mode, more aggressive about responding
        if self.mode == AssistantMode.ACTIVE:
            return user_addressed
        
        # In ASSIST mode, only suggest when clearly needed
        if self.mode == AssistantMode.ASSIST:
            return user_addressed and "?" in segment.text
        
        # OBSERVE mode never generates responses
        return False

    def _build_analysis_prompt(
        self,
        segment: TranscriptSegment,
        context: str,
        needs_response: bool
    ) -> str:
        """Build the prompt for Gemini analysis"""
        base_prompt = f"""
{context}

New statement from {segment.speaker}:
"{segment.text}"

Please analyze this and provide:
"""
        
        if needs_response:
            base_prompt += """
1. **Key Points**: What are the main points or questions?
2. **Suggested Response**: A response {user_name} could give
3. **Priority**: How urgent is this? (low/medium/high)
4. **Context**: Any important context to remember

Format as JSON:
{{
    "type": "response_needed",
    "key_points": ["point 1", "point 2"],
    "suggested_response": "your suggested response here",
    "priority": "medium",
    "context_notes": "important context"
}}
"""
        else:
            base_prompt += """
1. **Key Points**: Main takeaways from this statement
2. **Action Items**: Any action items mentioned?
3. **Questions**: Any questions that came up?
4. **Insights**: Notable observations or patterns

Format as JSON:
{{
    "type": "insight",
    "key_points": ["point 1", "point 2"],
    "action_items": ["action 1"],
    "questions": ["question 1"],
    "insights": ["insight 1"]
}}
"""
        
        return base_prompt.replace("{user_name}", self.user_name)

    def _parse_gemini_response(self, response_text: str) -> Dict[str, Any]:
        """Parse Gemini's response into structured data"""
        try:
            # Try to extract JSON from response
            # Gemini might wrap it in markdown code blocks
            if "```json" in response_text:
                json_str = response_text.split("```json")[1].split("```")[0]
            elif "```" in response_text:
                json_str = response_text.split("```")[1].split("```")[0]
            else:
                json_str = response_text
            
            result = json.loads(json_str.strip())
            
            # Update meeting context based on result
            self._update_meeting_context(result)
            
            return result
            
        except json.JSONDecodeError:
            logger.warning("Could not parse JSON response")
            return {
                "type": "raw",
                "content": response_text
            }

    def _update_meeting_context(self, result: Dict[str, Any]):
        """Update meeting context based on insights"""
        if "key_points" in result:
            self.meeting_context.key_points.extend(result["key_points"])
        
        if "action_items" in result:
            self.meeting_context.action_items.extend(result["action_items"])
        
        if "questions" in result:
            self.meeting_context.questions_asked.extend(result["questions"])

    async def stream_insights(self, transcript_stream) -> None:
        """
        Continuously process transcript stream and yield insights
        
        Args:
            transcript_stream: Async generator of TranscriptSegment objects
        """
        async for segment in transcript_stream:
            insight = await self.process_transcript_segment(segment)
            yield insight

    def get_meeting_summary(self) -> Dict[str, Any]:
        """Generate a summary of the meeting so far"""
        summary_prompt = f"""
Based on our conversation so far, provide a meeting summary:

Meeting Context:
- Started: {self.meeting_context.started_at}
- Duration: {(datetime.now() - self.meeting_context.started_at).seconds // 60} minutes
- Key Points Captured: {len(self.meeting_context.key_points)}
- Action Items: {len(self.meeting_context.action_items)}

Recent Transcript:
{self._build_context()}

Please summarize:
1. Main topics discussed
2. Key decisions made
3. Action items with owners
4. Open questions
5. Next steps

Format as JSON with these sections.
"""
        
        try:
            response = self.chat.send_message(summary_prompt)
            return self._parse_gemini_response(response.text)
        except Exception as e:
            logger.error(f"Error generating summary: {e}")
            return {"error": str(e)}

    def switch_mode(self, new_mode: AssistantMode):
        """Switch the assistant's operating mode"""
        self.mode = new_mode
        logger.info(f"Switched to {new_mode.value} mode")


# Example usage and testing
async def demo():
    """Demo the meeting assistant with simulated transcript"""
    assistant = GeminiMeetingAssistant(
        mode=AssistantMode.ASSIST,
        user_name="Chris"
    )
    
    # Simulate transcript segments
    test_segments = [
        TranscriptSegment(
            speaker="Sarah",
            text="Hi everyone, thanks for joining. Today we're discussing the Q4 roadmap.",
            timestamp=datetime.now()
        ),
        TranscriptSegment(
            speaker="Mike",
            text="Great! Chris, can you give us an update on the AI agent project?",
            timestamp=datetime.now()
        ),
        TranscriptSegment(
            speaker="Sarah",
            text="Yes, specifically interested in the timeline and any blockers.",
            timestamp=datetime.now()
        ),
    ]
    
    for segment in test_segments:
        print(f"\n[{segment.speaker}]: {segment.text}")
        result = await assistant.process_transcript_segment(segment)
        print(f"\nAssistant Analysis:")
        print(json.dumps(result, indent=2))
        print("-" * 80)


if __name__ == "__main__":
    asyncio.run(demo())