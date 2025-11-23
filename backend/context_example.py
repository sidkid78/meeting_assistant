"""
Context Manager Usage Examples
Demonstrates different ways to add context to your meeting assistant
"""
import asyncio
from pathlib import Path
from context_manager import ContextManager
from meeting_assistant import GeminiMeetingAssistant, AssistantMode


async def example_1_single_file():
    """Example 1: Add a single context file"""
    print("=" * 80)
    print("Example 1: Single File Context")
    print("=" * 80 + "\n")
    
    ctx_mgr = ContextManager()
    
    # Add a README file
    await ctx_mgr.add_file(
        "README.md",
        title="Project README",
        description="Main project documentation"
    )
    
    # Show context
    print(ctx_mgr.build_context_prompt())
    print("\n✓ Context ready for meeting!\n")


async def example_2_multiple_files():
    """Example 2: Add multiple files"""
    print("=" * 80)
    print("Example 2: Multiple Files Context")
    print("=" * 80 + "\n")
    
    ctx_mgr = ContextManager()
    
    # Add multiple files
    files = [
        ("docs/architecture.md", "System Architecture"),
        ("docs/api_spec.md", "API Specification"),
        ("CHANGELOG.md", "Recent Changes")
    ]
    
    for file_path, title in files:
        try:
            await ctx_mgr.add_file(file_path, title=title)
            print(f"✓ Added: {title}")
        except FileNotFoundError:
            print(f"⚠ File not found: {file_path}")
    
    summary = ctx_mgr.get_summary()
    print(f"\n📊 Total files: {summary['num_files']}")
    print(f"📏 Total size: {summary['total_file_size'] / 1024:.1f} KB\n")


async def example_3_folder():
    """Example 3: Add entire folder"""
    print("=" * 80)
    print("Example 3: Folder Context")
    print("=" * 80 + "\n")
    
    ctx_mgr = ContextManager()
    
    # Add all markdown files from docs folder
    try:
        added = await ctx_mgr.add_folder(
            "docs/",
            file_patterns=["*.md", "*.txt"]
        )
        print(f"✓ Added {len(added)} files from docs/")
        for file in added:
            print(f"  - {file.title}")
    except Exception as e:
        print(f"⚠ Could not add folder: {e}")
    
    print()


async def example_4_meeting_info():
    """Example 4: Complete meeting context"""
    print("=" * 80)
    print("Example 4: Complete Meeting Context")
    print("=" * 80 + "\n")
    
    ctx_mgr = ContextManager()
    
    # Set meeting information
    ctx_mgr.set_meeting_info(
        project_name="Autonomous AI Agents",
        meeting_topic="Sprint Planning - Q4 Features",
        participants=["Chris", "Sarah", "Mike", "Jennifer"],
        background="""
        We're building production-ready AI agent systems using Google's GenAI SDK.
        Current focus is on multi-agent orchestration and context management.
        Previous sprints delivered MCP server integration and thinking configurations.
        """,
        objectives=[
            "Review completed features from last sprint",
            "Prioritize Q4 feature set",
            "Identify technical dependencies",
            "Assign action items and deadlines"
        ]
    )
    
    # Add key terms
    ctx_mgr.add_key_terms({
        "MCP": "Model Context Protocol - custom server protocol for tool integration",
        "Orchestrator": "Main agent that coordinates specialist sub-agents",
        "Thinking Budget": "Token allocation for Gemini's reasoning process",
        "Context Caching": "Technique to avoid re-reading large files repeatedly",
        "Function Calling": "Automatic tool invocation by Gemini models"
    })
    
    # Show the complete context
    print(ctx_mgr.build_context_prompt())
    print("\n✓ Complete context ready!\n")


async def example_5_with_assistant():
    """Example 5: Use context with assistant"""
    print("=" * 80)
    print("Example 5: Context + Meeting Assistant")
    print("=" * 80 + "\n")
    
    # Set up context
    ctx_mgr = ContextManager()
    
    ctx_mgr.set_meeting_info(
        project_name="AI Agent Development",
        meeting_topic="Technical Architecture Review",
        participants=["Chris", "Tech Lead", "Product Manager"]
    )
    
    ctx_mgr.add_key_terms({
        "Gemini 2.5": "Latest Google AI model with thinking capabilities",
        "Context Window": "Maximum tokens the model can process at once",
        "Structured Outputs": "Pydantic schemas for reliable JSON responses"
    })
    
    print("Context configured:")
    print(f"  Project: {ctx_mgr.meeting_info.project_name}")
    print(f"  Topic: {ctx_mgr.meeting_info.meeting_topic}")
    print(f"  Key terms: {len(ctx_mgr.meeting_info.key_terms)}")
    
    # Create assistant with context
    print("\nInitializing assistant with context...")
    assistant = GeminiMeetingAssistant(
        mode=AssistantMode.ASSIST,
        user_name="Chris",
        context_manager=ctx_mgr
    )
    
    print("✓ Assistant ready with full context!\n")
    print("The assistant now knows about:")
    print("  - Project background")
    print("  - Meeting participants")
    print("  - Technical terminology")
    print("  - Reference documents")
    print()


async def example_6_programmatic():
    """Example 6: Programmatic usage (no interactive prompts)"""
    print("=" * 80)
    print("Example 6: Programmatic Usage")
    print("=" * 80 + "\n")
    
    # This is how you'd use it in a script or API
    ctx_mgr = ContextManager()
    
    # Load config from file
    config = {
        "project_name": "Meeting Assistant",
        "meeting_topic": "Feature Demo",
        "participants": ["Chris", "Demo Attendee"],
        "key_terms": {
            "Gemini": "Google's AI model family",
            "Context Manager": "System for loading project files"
        },
        "files": [
            {"path": "README.md", "title": "Project Documentation"}
        ]
    }
    
    # Apply config
    ctx_mgr.set_meeting_info(
        project_name=config["project_name"],
        meeting_topic=config["meeting_topic"],
        participants=config["participants"]
    )
    
    ctx_mgr.add_key_terms(config["key_terms"])
    
    # Add files
    for file_config in config["files"]:
        try:
            await ctx_mgr.add_file(
                file_config["path"],
                title=file_config.get("title")
            )
        except FileNotFoundError:
            print(f"⚠ Skipping missing file: {file_config['path']}")
    
    print("✓ Context loaded from configuration")
    print(f"  Files: {ctx_mgr.get_summary()['num_files']}")
    print(f"  Terms: {ctx_mgr.get_summary()['num_key_terms']}")
    print()


async def example_7_cleanup():
    """Example 7: Cleanup uploaded files"""
    print("=" * 80)
    print("Example 7: Cleanup")
    print("=" * 80 + "\n")
    
    ctx_mgr = ContextManager()
    
    print("After your meeting, clean up uploaded files:")
    print("```python")
    print("await context_manager.cleanup()")
    print("```")
    print("\nThis removes files from Gemini's storage.\n")


async def main():
    """Run all examples"""
    examples = [
        example_1_single_file,
        example_2_multiple_files,
        example_3_folder,
        example_4_meeting_info,
        example_5_with_assistant,
        example_6_programmatic,
        example_7_cleanup
    ]
    
    print("\n" + "=" * 80)
    print("CONTEXT MANAGER EXAMPLES")
    print("=" * 80)
    print("\nChoose an example to run:")
    
    for i, example in enumerate(examples, 1):
        # Get function docstring first line
        doc = example.__doc__.split('\n')[0]
        print(f"{i}. {doc}")
    
    print("0. Run all examples")
    
    choice = input("\nEnter choice (0-7): ").strip()
    
    print("\n")
    
    if choice == "0":
        for example in examples:
            await example()
            await asyncio.sleep(1)
    elif choice.isdigit() and 1 <= int(choice) <= len(examples):
        await examples[int(choice) - 1]()
    else:
        print("Invalid choice")


if __name__ == "__main__":
    asyncio.run(main())