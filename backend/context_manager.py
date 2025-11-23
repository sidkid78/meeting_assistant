"""
Context Management for Meeting Assistant

Provides intelligent context loading and management for meetings, enabling the assistant
to access relevant project files, documents, and background information.

Key Features:
- Load various file types (PDF, TXT, MD, DOCX, images, etc.)
- Upload files to Gemini for processing
- Build enriched system instructions with context
- Manage meeting metadata (participants, objectives, key terms)
- Support context caching for efficient API usage

Example Usage:
    ```python
    from context_manager import ContextManager
    
    # Initialize
    ctx_manager = ContextManager()
    
    # Set meeting information
    ctx_manager.set_meeting_info(
        project_name="AI Agent Development",
        meeting_topic="Q4 Roadmap Planning",
        participants=["Chris", "Sarah", "Mike"],
        background="Building autonomous AI agents...",
        objectives=["Finalize priorities", "Review architecture"]
    )
    
    # Add reference documents
    await ctx_manager.add_file("docs/architecture.pdf")
    await ctx_manager.add_folder("docs/", file_patterns=["*.md"])
    
    # Add key terms
    ctx_manager.add_key_terms({
        "MCP": "Model Context Protocol for tool integration",
        "Orchestrator": "Main agent coordinating sub-agents"
    })
    
    # Build enriched system instruction
    enriched_instruction = ctx_manager.build_enriched_system_instruction(
        base_instruction="You are a helpful meeting assistant..."
    )
    
    # Get context for Gemini API
    context_messages = ctx_manager.create_initial_context_message()
    ```

The ContextManager integrates seamlessly with the MeetingAssistant to provide
contextually-aware responses during meetings.
"""
import asyncio
from pathlib import Path
from typing import Optional, List, Union, Dict, Any
from dataclasses import dataclass, field
from datetime import datetime
import logging
import json

from google import genai
from google.genai import types

logger = logging.getLogger(__name__)


@dataclass
class ContextFile:
    """Represents a context file with metadata"""
    path: Path
    file_type: str  # pdf, txt, md, docx, etc.
    title: Optional[str] = None
    description: Optional[str] = None
    uploaded_file: Optional[Any] = None  # Gemini file object
    content_preview: Optional[str] = None
    file_size: int = 0
    uploaded_at: Optional[datetime] = None
    
    def __post_init__(self):
        if not self.title:
            self.title = self.path.stem
        if self.path.exists():
            self.file_size = self.path.stat().st_size


@dataclass
class MeetingContextInfo:
    """Meeting context information"""
    project_name: Optional[str] = None
    meeting_topic: Optional[str] = None
    participants: List[str] = field(default_factory=list)
    context_files: List[ContextFile] = field(default_factory=list)
    key_terms: Dict[str, str] = field(default_factory=dict)
    background: Optional[str] = None
    objectives: List[str] = field(default_factory=list)


class ContextManager:
    """
    Manages context files and background information for meetings
    
    Handles:
    - Loading various file types (PDF, TXT, MD, DOCX, etc.)
    - Uploading files to Gemini
    - Building enriched system instructions
    - Managing context caching
    """
    
    SUPPORTED_TEXT_FORMATS = {'.txt', '.md', '.markdown', '.json', '.py', '.js', '.ts'}
    SUPPORTED_DOC_FORMATS = {'.pdf', '.docx', '.doc'}
    SUPPORTED_MEDIA_FORMATS = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}
    
    def __init__(self, client: Optional[genai.Client] = None):
        """
        Initialize context manager
        
        Args:
            client: Gemini client for file uploads
        """
        self.client = client or genai.Client()
        self.context_files: List[ContextFile] = []
        self.meeting_info = MeetingContextInfo()
        
        logger.info("Context manager initialized")

    async def add_file(
        self,
        file_path: Union[str, Path],
        title: Optional[str] = None,
        description: Optional[str] = None
    ) -> ContextFile:
        """
        Add a context file
        
        Args:
            file_path: Path to the file
            title: Optional title for the file
            description: Optional description
            
        Returns:
            ContextFile object
        """
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        
        # Determine file type
        file_type = path.suffix.lower()
        
        # Create context file
        context_file = ContextFile(
            path=path,
            file_type=file_type,
            title=title,
            description=description
        )
        
        # Load and preview content
        try:
            if file_type in self.SUPPORTED_TEXT_FORMATS:
                content_preview = await self._load_text_file(path)
                context_file.content_preview = content_preview[:500] + "..."
            
            # Upload to Gemini for large files or non-text formats
            if path.stat().st_size > 100_000 or file_type in self.SUPPORTED_DOC_FORMATS:
                logger.info(f"Uploading file to Gemini: {path.name}")
                uploaded = await asyncio.to_thread(
                    self.client.files.upload,
                    file=str(path)
                )
                context_file.uploaded_file = uploaded
                context_file.uploaded_at = datetime.now()
                logger.info(f"File uploaded: {uploaded.name}")
        
        except Exception as e:
            logger.error(f"Error processing file {path}: {e}")
            raise
        
        self.context_files.append(context_file)
        logger.info(f"Added context file: {path.name} ({file_type})")
        
        return context_file

    async def _load_text_file(self, path: Path) -> str:
        """Load text file content"""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return f.read()
        except UnicodeDecodeError:
            # Try different encodings
            for encoding in ['latin-1', 'cp1252']:
                try:
                    with open(path, 'r', encoding=encoding) as f:
                        return f.read()
                except:
                    continue
            raise

    async def add_folder(
        self,
        folder_path: Union[str, Path],
        recursive: bool = False,
        file_patterns: Optional[List[str]] = None
    ) -> List[ContextFile]:
        """
        Add all files from a folder
        
        Args:
            folder_path: Path to folder
            recursive: Include subfolders
            file_patterns: List of glob patterns (e.g., ['*.md', '*.py'])
            
        Returns:
            List of added ContextFile objects
        """
        path = Path(folder_path)
        
        if not path.is_dir():
            raise NotADirectoryError(f"Not a directory: {path}")
        
        added_files = []
        
        # Default patterns if none provided
        if file_patterns is None:
            file_patterns = ['*.md', '*.txt', '*.pdf', '*.docx']
        
        for pattern in file_patterns:
            if recursive:
                files = path.rglob(pattern)
            else:
                files = path.glob(pattern)
            
            for file in files:
                try:
                    context_file = await self.add_file(file)
                    added_files.append(context_file)
                except Exception as e:
                    logger.warning(f"Skipping {file}: {e}")
        
        logger.info(f"Added {len(added_files)} files from {folder_path}")
        return added_files

    def set_meeting_info(
        self,
        project_name: Optional[str] = None,
        meeting_topic: Optional[str] = None,
        participants: Optional[List[str]] = None,
        background: Optional[str] = None,
        objectives: Optional[List[str]] = None
    ):
        """
        Set meeting information
        
        Args:
            project_name: Name of the project
            meeting_topic: Topic of the meeting
            participants: List of participant names
            background: Background information
            objectives: Meeting objectives
        """
        if project_name:
            self.meeting_info.project_name = project_name
        if meeting_topic:
            self.meeting_info.meeting_topic = meeting_topic
        if participants:
            self.meeting_info.participants = participants
        if background:
            self.meeting_info.background = background
        if objectives:
            self.meeting_info.objectives = objectives
        
        logger.info(f"Meeting info updated: {project_name} - {meeting_topic}")

    def add_key_terms(self, terms: Dict[str, str]):
        """
        Add key terms and definitions
        
        Args:
            terms: Dictionary of term -> definition
        """
        self.meeting_info.key_terms.update(terms)
        logger.info(f"Added {len(terms)} key terms")

    def build_context_prompt(self) -> str:
        """
        Build a comprehensive context prompt from all sources
        
        Returns:
            Context prompt string
        """
        sections = []
        
        # Meeting information
        if self.meeting_info.project_name or self.meeting_info.meeting_topic:
            section = "## Meeting Context\n\n"
            
            if self.meeting_info.project_name:
                section += f"**Project**: {self.meeting_info.project_name}\n"
            
            if self.meeting_info.meeting_topic:
                section += f"**Topic**: {self.meeting_info.meeting_topic}\n"
            
            if self.meeting_info.participants:
                section += f"**Participants**: {', '.join(self.meeting_info.participants)}\n"
            
            if self.meeting_info.objectives:
                section += "\n**Meeting Objectives**:\n"
                for obj in self.meeting_info.objectives:
                    section += f"- {obj}\n"
            
            sections.append(section)
        
        # Background information
        if self.meeting_info.background:
            sections.append(f"## Background\n\n{self.meeting_info.background}")
        
        # Key terms and definitions
        if self.meeting_info.key_terms:
            section = "## Key Terms & Definitions\n\n"
            for term, definition in self.meeting_info.key_terms.items():
                section += f"**{term}**: {definition}\n"
            sections.append(section)
        
        # Context files summary
        if self.context_files:
            section = "## Reference Documents\n\n"
            section += f"You have access to {len(self.context_files)} reference document(s):\n\n"
            
            for i, ctx_file in enumerate(self.context_files, 1):
                section += f"{i}. **{ctx_file.title}** ({ctx_file.file_type})"
                if ctx_file.description:
                    section += f"\n   {ctx_file.description}"
                if ctx_file.content_preview:
                    section += f"\n   Preview: {ctx_file.content_preview[:100]}..."
                section += "\n\n"
            
            section += "Use these documents to inform your responses and provide accurate, contextual information.\n"
            sections.append(section)
        
        return "\n\n".join(sections)

    def build_enriched_system_instruction(
        self,
        base_instruction: str
    ) -> str:
        """
        Build enriched system instruction with context
        
        Args:
            base_instruction: Base system instruction
            
        Returns:
            Enriched system instruction
        """
        context_prompt = self.build_context_prompt()
        
        if not context_prompt:
            return base_instruction
        
        enriched = f"{base_instruction}\n\n"
        enriched += "=" * 80 + "\n"
        enriched += "MEETING CONTEXT & REFERENCE MATERIALS\n"
        enriched += "=" * 80 + "\n\n"
        enriched += context_prompt
        enriched += "\n\n" + "=" * 80 + "\n"
        enriched += "Use the above context to provide informed, accurate responses during the meeting.\n"
        enriched += "=" * 80
        
        return enriched

    def get_context_files_for_gemini(self) -> List[Any]:
        """
        Get context files formatted for Gemini API
        
        Returns:
            List of file objects or URIs for Gemini
        """
        files = []
        
        for ctx_file in self.context_files:
            if ctx_file.uploaded_file:
                # Use uploaded file
                files.append(ctx_file.uploaded_file)
            elif ctx_file.file_type in self.SUPPORTED_TEXT_FORMATS:
                # Include text content directly
                if ctx_file.content_preview:
                    # For small text files, include content
                    try:
                        with open(ctx_file.path, 'r') as f:
                            content = f.read()
                            if len(content) < 50000:  # ~50KB limit for direct inclusion
                                files.append({
                                    'name': ctx_file.title,
                                    'content': content,
                                    'type': 'text'
                                })
                    except Exception as e:
                        logger.warning(f"Could not read {ctx_file.path}: {e}")
        
        return files

    def create_initial_context_message(self) -> List[types.Content]:
        """
        Create initial context message for chat initialization
        
        Returns:
            List of Content objects with context
        """
        messages = []
        
        # Add text context
        context_prompt = self.build_context_prompt()
        if context_prompt:
            messages.append(
                types.Content(
                    role='user',
                    parts=[types.Part.from_text(
                        text=f"Please review this meeting context:\n\n{context_prompt}"
                    )]
                )
            )
        
        # Add file references
        for ctx_file in self.context_files:
            if ctx_file.uploaded_file:
                messages.append(
                    types.Content(
                        role='user',
                        parts=[
                            types.Part.from_text(
                                text=f"Reference document: {ctx_file.title}"
                            ),
                            ctx_file.uploaded_file
                        ]
                    )
                )
        
        # Add acknowledgment
        if messages:
            messages.append(
                types.Content(
                    role='model',
                    parts=[types.Part.from_text(
                        text="I've reviewed all the context and reference materials. I'm ready to assist with this meeting."
                    )]
                )
            )
        
        return messages

    def get_summary(self) -> Dict[str, Any]:
        """
        Get summary of loaded context
        
        Returns:
            Dictionary with context summary
        """
        return {
            'project_name': self.meeting_info.project_name,
            'meeting_topic': self.meeting_info.meeting_topic,
            'num_participants': len(self.meeting_info.participants),
            'num_files': len(self.context_files),
            'total_file_size': sum(f.file_size for f in self.context_files),
            'file_types': list(set(f.file_type for f in self.context_files)),
            'num_key_terms': len(self.meeting_info.key_terms),
            'has_background': bool(self.meeting_info.background),
            'num_objectives': len(self.meeting_info.objectives)
        }

    async def cleanup(self):
        """Clean up uploaded files from Gemini"""
        for ctx_file in self.context_files:
            if ctx_file.uploaded_file:
                try:
                    await asyncio.to_thread(
                        self.client.files.delete,
                        name=ctx_file.uploaded_file.name
                    )
                    logger.info(f"Deleted uploaded file: {ctx_file.uploaded_file.name}")
                except Exception as e:
                    logger.warning(f"Could not delete file: {e}")


# Example usage and testing
async def demo_context_manager():
    """Demo the context manager"""
    print("=" * 80)
    print("CONTEXT MANAGER DEMO")
    print("=" * 80 + "\n")
    
    # Initialize
    ctx_manager = ContextManager()
    
    # Set meeting info
    ctx_manager.set_meeting_info(
        project_name="AI Agent Development",
        meeting_topic="Q4 Roadmap Planning",
        participants=["Chris", "Sarah", "Mike", "Jennifer"],
        background="We're building autonomous AI agents using Google's GenAI SDK. Focus is on production-ready systems with sophisticated orchestration.",
        objectives=[
            "Finalize Q4 feature priorities",
            "Review technical architecture",
            "Assign action items and deadlines"
        ]
    )
    
    # Add key terms
    ctx_manager.add_key_terms({
        "MCP": "Model Context Protocol - our custom server protocol for tool integration",
        "Orchestrator": "Main agent that coordinates specialist sub-agents",
        "Context Caching": "Technique to avoid re-reading large files by caching context",
        "Function Calling": "Gemini feature for automatic tool invocation"
    })
    
    # Simulate adding files
    print("Context files would be added from:")
    print("  - Project README.md")
    print("  - Architecture doc (architecture.pdf)")
    print("  - API documentation")
    print("  - Recent sprint notes\n")
    
    # Build context prompt
    context_prompt = ctx_manager.build_context_prompt()
    print("Generated Context Prompt:")
    print("-" * 80)
    print(context_prompt)
    print("-" * 80 + "\n")
    
    # Show summary
    summary = ctx_manager.get_summary()
    print("Context Summary:")
    for key, value in summary.items():
        print(f"  {key}: {value}")
    
    print("\n" + "=" * 80)
    print("Context manager is ready for meeting!")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(demo_context_manager())