"""
Demo script to test the meeting assistant with simulated data
Tests core functionality without requiring audio capture or API keys
"""
import asyncio
from datetime import datetime
from meeting_assistant import (
    GeminiMeetingAssistant,
    AssistantMode,
    TranscriptSegment
)
import json


async def simulate_meeting():
    """
    Simulate a meeting with pre-recorded transcript segments
    Tests the Gemini analysis without audio capture
    """
    print("=" * 80)
    print("GEMINI MEETING ASSISTANT - DEMO MODE")
    print("=" * 80)
    print("\nSimulating a product planning meeting...")
    print("Watch as the assistant analyzes the conversation in real-time.\n")
    
    # Ask if user wants to add context
    use_context = input("Add project context for smarter responses? (y/n, default: n): ").strip().lower()
    
    context_mgr = None
    if use_context == 'y':
        from context_manager import ContextManager
        
        context_mgr = ContextManager()
        
        # Add demo context
        context_mgr.set_meeting_info(
            project_name="AI Agent Development",
            meeting_topic="Q4 Roadmap Planning",
            participants=["Sarah (PM)", "Mike (Engineering Lead)", "Chris", "Jennifer (Designer)"],
            background="""
            Building autonomous AI agents using Google's GenAI SDK.
            Focus on production-ready systems with multi-agent orchestration.
            Previous sprints delivered MCP server integration and context caching.
            """,
            objectives=[
                "Finalize Q4 feature priorities",
                "Review technical architecture decisions",
                "Identify blockers and dependencies",
                "Assign action items and deadlines"
            ]
        )
        
        context_mgr.add_key_terms({
            "MCP": "Model Context Protocol - custom server for tool integration",
            "Orchestrator": "Main agent that coordinates specialist sub-agents",
            "Context Caching": "Technique to avoid re-reading large files repeatedly",
            "Function Calling": "Automatic tool invocation by Gemini models",
            "Thinking Budget": "Token allocation for Gemini's reasoning process"
        })
        
        print("\n✓ Context loaded!")
        summary = context_mgr.get_summary()
        print(f"  Project: {summary['project_name']}")
        print(f"  Key terms: {summary['num_key_terms']}")
        print()
    
    print("=" * 80 + "\n")
    
    # Initialize assistant in ASSIST mode with context
    assistant = GeminiMeetingAssistant(
        mode=AssistantMode.ASSIST,
        user_name="Chris",
        context_manager=context_mgr
    )
    
    # Simulated meeting transcript
    meeting_transcript = [
        {
            "speaker": "Sarah (Product Manager)",
            "text": "Good morning everyone! Let's kick off our Q4 planning meeting. Today we need to finalize our roadmap priorities.",
            "delay": 1
        },
        {
            "speaker": "Mike (Engineering Lead)",
            "text": "Sounds good. I think we should focus on the AI agent project. It's generating a lot of interest from customers.",
            "delay": 2
        },
        {
            "speaker": "Sarah (Product Manager)",
            "text": "Agreed. Chris, can you give us a quick status update on the AI agent work? Where are we at with development?",
            "delay": 2
        },
        {
            "speaker": "Mike (Engineering Lead)",
            "text": "Yes, especially interested in timeline and any blockers you're seeing.",
            "delay": 1.5
        },
        {
            "speaker": "Sarah (Product Manager)",
            "text": "Chris, are you able to commit to a beta release by end of November? That would align with our customer demos.",
            "delay": 2
        },
        {
            "speaker": "Jennifer (Designer)",
            "text": "I should mention that I'm still waiting on the final UI mockups approval. We need those before we can finalize the frontend.",
            "delay": 2
        },
        {
            "speaker": "Mike (Engineering Lead)",
            "text": "That's a good point. Chris, do you have the API design doc ready? We need that for the frontend team.",
            "delay": 1.5
        },
        {
            "speaker": "Sarah (Product Manager)",
            "text": "Let's make sure we capture action items. Chris, can you summarize what you need from the team to unblock your work?",
            "delay": 2
        },
    ]
    
    # Process each segment
    for i, segment_data in enumerate(meeting_transcript, 1):
        print(f"\n{'─' * 80}")
        print(f"Segment {i}/{len(meeting_transcript)}")
        print('─' * 80)
        
        # Create transcript segment
        segment = TranscriptSegment(
            speaker=segment_data["speaker"],
            text=segment_data["text"],
            timestamp=datetime.now(),
            confidence=0.95
        )
        
        # Display transcript
        print(f"\n[{segment.speaker}]")
        print(f'"{segment.text}"')
        
        # Wait a bit for effect
        await asyncio.sleep(0.5)
        
        print("\n🤖 Assistant analyzing...")
        
        # Process with Gemini
        try:
            result = await assistant.process_transcript_segment(segment)
            
            # Display results
            print("\n" + "─" * 40)
            display_analysis(result)
            print("─" * 40)
            
            # Wait before next segment
            await asyncio.sleep(segment_data["delay"])
            
        except Exception as e:
            print(f"\n❌ Error: {e}")
            print("Note: This demo requires a valid GEMINI_API_KEY environment variable")
            return
    
    # Generate final summary
    print("\n\n" + "=" * 80)
    print("GENERATING MEETING SUMMARY")
    print("=" * 80 + "\n")
    
    summary = assistant.get_meeting_summary()
    display_summary(summary)
    
    print("\n" + "=" * 80)
    print("Demo completed successfully!")
    print("=" * 80)


def display_analysis(result: dict):
    """Display analysis results in a formatted way"""
    result_type = result.get("type", "unknown")
    
    if result_type == "raw":
        print("\n📄 Raw Response:")
        print(f"  {result.get('content', '')}")
        return
    
    if result_type == "insight":
        if result.get("key_points"):
            print("\n💡 Key Points:")
            for point in result["key_points"]:
                print(f"   • {point}")
        
        if result.get("action_items"):
            print("\n✓ Action Items:")
            for item in result["action_items"]:
                print(f"   • {item}")
        
        if result.get("questions"):
            print("\n❓ Questions Raised:")
            for question in result["questions"]:
                print(f"   • {question}")
        
        if result.get("insights"):
            print("\n🔍 Insights:")
            for insight in result["insights"]:
                print(f"   • {insight}")
    
    elif result_type == "response_needed":
        priority = result.get("priority", "medium")
        priority_emoji = {
            "low": "🔵",
            "medium": "🟡", 
            "high": "🔴"
        }.get(priority, "⚪")
        
        print(f"\n{priority_emoji} RESPONSE NEEDED ({priority.upper()} priority)")
        
        if result.get("key_points"):
            print("\n📌 Context:")
            for point in result["key_points"]:
                print(f"   • {point}")
        
        if result.get("suggested_response"):
            print("\n💬 Suggested Response:")
            response = result["suggested_response"]
            # Wrap long responses
            if len(response) > 70:
                words = response.split()
                lines = []
                current_line = ""
                for word in words:
                    if len(current_line) + len(word) + 1 <= 70:
                        current_line += word + " "
                    else:
                        lines.append(current_line.strip())
                        current_line = word + " "
                lines.append(current_line.strip())
                for line in lines:
                    print(f"   {line}")
            else:
                print(f'   "{response}"')
        
        if result.get("context_notes"):
            print(f"\n📝 Context Notes:")
            print(f"   {result['context_notes']}")


def display_summary(summary: dict):
    """Display meeting summary"""
    if "error" in summary:
        print(f"❌ Error generating summary: {summary['error']}")
        return
    
    # Display each section
    sections = [
        ("main_topics", "📋 Main Topics Discussed"),
        ("key_decisions", "✅ Key Decisions Made"),
        ("action_items", "📌 Action Items"),
        ("open_questions", "❓ Open Questions"),
        ("next_steps", "➡️  Next Steps")
    ]
    
    for key, title in sections:
        if key in summary:
            print(f"\n{title}:")
            items = summary[key]
            if isinstance(items, list):
                for item in items:
                    print(f"  • {item}")
            else:
                print(f"  {items}")


async def test_modes():
    """Test different assistant modes"""
    print("=" * 80)
    print("TESTING DIFFERENT MODES")
    print("=" * 80 + "\n")
    
    test_segment = TranscriptSegment(
        speaker="Sarah",
        text="Chris, what's your opinion on using microservices for this project?",
        timestamp=datetime.now(),
        confidence=0.95
    )
    
    modes = [
        (AssistantMode.OBSERVE, "OBSERVE Mode - Just provides insights"),
        (AssistantMode.ASSIST, "ASSIST Mode - Suggests responses"),
        (AssistantMode.ACTIVE, "ACTIVE Mode - Would auto-respond"),
    ]
    
    for mode, description in modes:
        print(f"\n{'─' * 80}")
        print(f"{description}")
        print('─' * 80)
        
        assistant = GeminiMeetingAssistant(
            mode=mode,
            user_name="Chris"
        )
        
        print(f'\n[Sarah] "{test_segment.text}"')
        print("\n🤖 Assistant analyzing...\n")
        
        try:
            result = await assistant.process_transcript_segment(test_segment)
            display_analysis(result)
        except Exception as e:
            print(f"❌ Error: {e}")
            return
        
        await asyncio.sleep(1)


async def main():
    """Main entry point for demo"""
    print("\nChoose demo mode:")
    print("1. Simulate full meeting (recommended)")
    print("2. Test different operating modes")
    print("3. Both")
    
    choice = input("\nEnter choice (1-3, default: 1): ").strip() or "1"
    
    print()
    
    if choice in ["1", "3"]:
        await simulate_meeting()
    
    if choice in ["2", "3"]:
        if choice == "3":
            print("\n\n")
        await test_modes()
    
    print("\n\n💡 Next Steps:")
    print("  1. Set up your GEMINI_API_KEY environment variable")
    print("  2. Run 'python main.py' for the full interactive experience")
    print("  3. Optionally set up voice cloning with ElevenLabs")
    print("\nSee README.md for detailed setup instructions.\n")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\nDemo interrupted.")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nMake sure you have:")
        print("  1. Installed dependencies: pip install -r requirements.txt")
        print("  2. Set GEMINI_API_KEY environment variable")