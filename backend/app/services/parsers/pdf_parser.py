from pypdf import PdfReader
from pathlib import Path
from typing import List, Dict, Any

class PDFParser:
    def parse(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Parses a PDF file page by page.
        Returns a list of blocks, each with page_number, section (null), and text.
        """
        blocks = []
        try:
            reader = PdfReader(str(file_path))
            for i, page in enumerate(reader.pages):
                text = page.extract_text()
                if text and text.strip():
                    blocks.append({
                        "page_number": i + 1,
                        "section": None,
                        "text": text.strip()
                    })
        except Exception as e:
            raise RuntimeError(f"Failed to parse PDF: {str(e)}")
        
        return blocks
