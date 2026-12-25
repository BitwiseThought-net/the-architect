import os
from pathlib import Path
from ai_layer.orchestrator import Knowledge

def get_source(file_path):
    """
    Initializes and returns a framework-agnostic HTML Knowledge Source.
    Uses the underlying framework's mapped Docling processor from the orchestrator.
    """
    if not os.path.exists(file_path):
        return None

    file_name = os.path.basename(file_path)

    if Knowledge and hasattr(Knowledge, "Docling"):
        return Knowledge.Docling(
            file_paths=[Path(file_path)],
            metadata={"source": file_name, "type": "html"}
        )

    return None
