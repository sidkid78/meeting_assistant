"""
Load Meeting Context from Configuration File
Utility for quick context setup from JSON config
"""
import asyncio
import json
from pathlib import Path
from typing import Optional
from context_manager import ContextManager
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def load_context_from_config(config_path: str = "meeting_config.json") -> ContextManager:
    """
    Load context from JSON configuration file
    
    Args:
        config_path: Path to JSON config file
        
    Returns:
        Configured ContextManager
        
    Example config file:
    {
      "meeting_info": {
        "project_name": "My Project",
        "meeting_topic": "Sprint Planning",
        "participants": ["Chris", "Team"],
        "background": "Context about the project",
        "objectives": ["Goal 1", "Goal 2"]
      },
      "key_terms": {
        "SLA": "Service Level Agreement",
        "API": "Application Programming Interface"
      },
      "files": [
        {"path": "README.md", "title": "Documentation"}
      ],
      "folders": [
        {"path": "docs/", "patterns": ["*.md"]}
      ]
    }
    """
    config_path = Path(config_path)
    
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    # Load config
    with open(config_path) as f:
        config = json.load(f)
    
    # Create context manager
    ctx_mgr = ContextManager()
    
    # Set meeting info
    if "meeting_info" in config:
        info = config["meeting_info"]
        ctx_mgr.set_meeting_info(
            project_name=info.get("project_name"),
            meeting_topic=info.get("meeting_topic"),
            participants=info.get("participants", []),
            background=info.get("background"),
            objectives=info.get("objectives", [])
        )
        logger.info(f"Loaded meeting info: {info.get('project_name')}")
    
    # Add key terms
    if "key_terms" in config:
        ctx_mgr.add_key_terms(config["key_terms"])
        logger.info(f"Loaded {len(config['key_terms'])} key terms")
    
    # Add files
    if "files" in config:
        for file_config in config["files"]:
            try:
                path = Path(file_config["path"]).expanduser()
                await ctx_mgr.add_file(
                    path,
                    title=file_config.get("title"),
                    description=file_config.get("description")
                )
                logger.info(f"Added file: {path.name}")
            except FileNotFoundError:
                logger.warning(f"File not found: {file_config['path']}")
            except Exception as e:
                logger.error(f"Error adding file {file_config['path']}: {e}")
    
    # Add folders
    if "folders" in config:
        for folder_config in config["folders"]:
            try:
                path = Path(folder_config["path"]).expanduser()
                patterns = folder_config.get("patterns", ["*"])
                recursive = folder_config.get("recursive", False)
                
                added = await ctx_mgr.add_folder(
                    path,
                    file_patterns=patterns,
                    recursive=recursive
                )
                logger.info(f"Added {len(added)} files from {path}")
            except Exception as e:
                logger.error(f"Error adding folder {folder_config['path']}: {e}")
    
    # Show summary
    summary = ctx_mgr.get_summary()
    logger.info("Context loaded successfully:")
    logger.info(f"  Project: {summary['project_name']}")
    logger.info(f"  Files: {summary['num_files']}")
    logger.info(f"  Key terms: {summary['num_key_terms']}")
    logger.info(f"  Total size: {summary['total_file_size'] / 1024:.1f} KB")
    
    return ctx_mgr


async def demo_with_config():
    """Demo: Load config and show context"""
    print("=" * 80)
    print("LOAD CONTEXT FROM CONFIG FILE")
    print("=" * 80 + "\n")
    
    config_file = input("Config file path (default: meeting_config_template.json): ").strip()
    config_file = config_file or "meeting_config_template.json"
    
    try:
        ctx_mgr = await load_context_from_config(config_file)
        
        print("\n" + "=" * 80)
        print("LOADED CONTEXT")
        print("=" * 80)
        
        # Show the context prompt
        context_prompt = ctx_mgr.build_context_prompt()
        print(context_prompt)
        
        print("\n" + "=" * 80)
        print("✓ Context ready for meeting!")
        print("=" * 80)
        
        # Show how to use it
        print("\nTo use this context in your meeting:")
        print("```python")
        print("from load_context import load_context_from_config")
        print("from meeting_assistant import GeminiMeetingAssistant")
        print()
        print(f"ctx_mgr = await load_context_from_config('{config_file}')")
        print("assistant = GeminiMeetingAssistant(context_manager=ctx_mgr)")
        print("```")
        
    except FileNotFoundError as e:
        print(f"\n❌ Error: {e}")
        print("\nCreate a config file using meeting_config_template.json as a template:")
        print("  cp meeting_config_template.json my_meeting.json")
        print("  # Edit my_meeting.json with your project details")
        print(f"  python load_context.py my_meeting.json")
    except Exception as e:
        print(f"\n❌ Error loading config: {e}")


async def create_config_template():
    """Create a new config file from template"""
    print("=" * 80)
    print("CREATE NEW MEETING CONFIG")
    print("=" * 80 + "\n")
    
    output_file = input("Output file name (default: my_meeting.json): ").strip()
    output_file = output_file or "my_meeting.json"
    
    # Interactive config creation
    print("\n--- Meeting Information ---")
    project_name = input("Project name: ").strip()
    meeting_topic = input("Meeting topic: ").strip()
    participants_input = input("Participants (comma-separated): ").strip()
    participants = [p.strip() for p in participants_input.split(",") if p.strip()]
    background = input("Background (optional): ").strip()
    
    print("\n--- Objectives ---")
    print("Enter meeting objectives (press Enter when done):")
    objectives = []
    i = 1
    while True:
        obj = input(f"  Objective {i}: ").strip()
        if not obj:
            break
        objectives.append(obj)
        i += 1
    
    print("\n--- Key Terms ---")
    print("Add key terms (press Enter when done):")
    key_terms = {}
    while True:
        term = input("  Term: ").strip()
        if not term:
            break
        definition = input(f"  Definition of '{term}': ").strip()
        if definition:
            key_terms[term] = definition
    
    print("\n--- Files ---")
    print("Add files (press Enter when done):")
    files = []
    while True:
        file_path = input("  File path: ").strip()
        if not file_path:
            break
        title = input("  Title (optional): ").strip()
        description = input("  Description (optional): ").strip()
        
        file_entry = {"path": file_path}
        if title:
            file_entry["title"] = title
        if description:
            file_entry["description"] = description
        files.append(file_entry)
    
    # Build config
    config = {
        "meeting_info": {
            "project_name": project_name,
            "meeting_topic": meeting_topic,
            "participants": participants
        },
        "key_terms": key_terms,
        "files": files
    }
    
    if background:
        config["meeting_info"]["background"] = background
    if objectives:
        config["meeting_info"]["objectives"] = objectives
    
    # Save config
    with open(output_file, "w") as f:
        json.dump(config, f, indent=2)
    
    print(f"\n✓ Config saved to {output_file}")
    print(f"\nTo use: python load_context.py {output_file}")


async def main():
    """Main entry point"""
    print("\nContext Configuration Utility\n")
    print("1. Load context from existing config")
    print("2. Create new config file")
    print("3. View template")
    
    choice = input("\nEnter choice (1-3): ").strip()
    
    if choice == "1":
        await demo_with_config()
    elif choice == "2":
        await create_config_template()
    elif choice == "3":
        print("\nTemplate file: meeting_config_template.json")
        with open("meeting_config_template.json") as f:
            print(f.read())
    else:
        print("Invalid choice")


if __name__ == "__main__":
    asyncio.run(main())