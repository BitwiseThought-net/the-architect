from lib.utils import search_web
from crewai import (
    Agent as NativeAgent,
    Task as NativeTask,
    Crew as NativeCrew,
    Process as NativeProcess,
    LLM as NativeLLM
)
from crewai.tools import tool as native_tool, BaseTool # FIXED: Added BaseTool import

# Import only the stable core file interaction tools
from crewai_tools import (
    FileReadTool as NativeFileReadTool,
    FileWriterTool as NativeFileWriterTool
)

# Import explicit knowledge source classes utilized by your loaders/ directory
from crewai.knowledge.source.csv_knowledge_source import CSVKnowledgeSource
from crewai.knowledge.source.crew_docling_source import CrewDoclingSource
from crewai.knowledge.source.json_knowledge_source import JSONKnowledgeSource
from crewai.knowledge.source.excel_knowledge_source import ExcelKnowledgeSource
from crewai.knowledge.source.text_file_knowledge_source import TextFileKnowledgeSource

# --- CORE BINDINGS ---
Agent = NativeAgent
Task = NativeTask
Crew = NativeCrew
Process = NativeProcess
LLM = NativeLLM
tool = native_tool

# --- TOOL BINDINGS ---
FileReadTool = NativeFileReadTool
FileWriterTool = NativeFileWriterTool

# No unrestricted shell is offered to agents. Use tools/terminal_safe.py.

# --- WEB SEARCH (local SearXNG) ---
class NativeSearxngSearch(BaseTool):
    name: str = "duckduckgo_search"  # kept so existing team files and prompts still match
    description: str = "Search the web for real-time technical documentation, requirements, and standards."

    def _run(self, query: str) -> str:
        return search_web(query)

DuckDuckGoSearchTool = NativeSearxngSearch

# --- KNOWLEDGE LOADER MAPPINGS ---
class Knowledge:
    CSV = CSVKnowledgeSource
    Docling = CrewDoclingSource
    JSON = JSONKnowledgeSource
    Excel = ExcelKnowledgeSource
    TextFile = TextFileKnowledgeSource
    XML = CrewDoclingSource

