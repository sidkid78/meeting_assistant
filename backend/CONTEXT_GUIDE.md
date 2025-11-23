# Context Management Guide 📚

Give your meeting assistant full project context so it can respond intelligently about your work.

## Why Context Matters

**Without Context:**
```
Person: "What's the status of the MCP server?"
Assistant: "I'm not familiar with that. Could you provide details?"
```

**With Context:**
```
Person: "What's the status of the MCP server?"
Assistant: "Based on the architecture doc, the MCP server is in active 
development. Main challenges are async function calls and error recovery."
```

## Quick Start

### Option 1: Interactive Setup

```bash
python main.py
# Choose 'y' when prompted for context
# Follow prompts to add files and information
```

### Option 2: Programmatic

```python
from context_manager import ContextManager

ctx_mgr = ContextManager()

# Meeting info
ctx_mgr.set_meeting_info(
    project_name="Your Project",
    meeting_topic="Sprint Planning",
    participants=["Chris", "Team"],
    objectives=["Goal 1", "Goal 2"]
)

# Key terms
ctx_mgr.add_key_terms({
    "MCP": "Model Context Protocol",
    "SLA": "Service Level Agreement"
})

# Files
await ctx_mgr.add_file("README.md")
await ctx_mgr.add_folder("docs/")

# Use with assistant
from meeting_assistant import GeminiMeetingAssistant
assistant = GeminiMeetingAssistant(context_manager=ctx_mgr)
```

## What to Add

### 1. Meeting Information
- Project name
- Meeting topic  
- Participants
- Background
- Objectives

### 2. Key Terms
- Acronyms (SLA, ROI, MCP)
- Technical terms
- Company-specific terminology

### 3. Files
- Documentation (.md, .txt, .pdf)
- Code (.py, .js, .ts)
- Specs and designs
- Previous meeting notes

## Examples

See `context_examples.py` for detailed usage patterns:

```bash
python context_examples.py
```

## File Types Supported

- **Text**: .txt, .md, .json
- **Code**: .py, .js, .ts, .java
- **Docs**: .pdf, .docx
- **Images**: .jpg, .png (for diagrams)

## Best Practices

1. **Keep it relevant**: Only add files for the current meeting topic
2. **Define acronyms**: Explain company-specific terms
3. **Update regularly**: Refresh context for each meeting type
4. **Clean up**: Run `await ctx_mgr.cleanup()` after meetings

## Benefits

✅ **Smarter responses** - Assistant understands your project  
✅ **Accurate terminology** - Uses correct terms and acronyms  
✅ **Better insights** - References specific docs and decisions  
✅ **Saves time** - No need to explain context repeatedly  
✅ **Stays focused** - Remembers meeting objectives  

## Full Documentation

See examples in `context_examples.py` and integration in `main.py`.