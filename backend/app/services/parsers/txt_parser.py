from pathlib import Path
from typing import List, Dict, Any

class TXTParser:
    def parse(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Parses a TXT file line by line or by paragraph blocks.
        """
        blocks = []
        try:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
            # Split by double newline to get paragraphs
            paragraphs = content.split('\n\n')
            
            for i, para in enumerate(paragraphs):
                text = para.strip()
                if text:
                    blocks.append({
                        "page_number": None,
                        "section": None,
                        "text": text
                    })
        except Exception as e:
            raise RuntimeError(f"Failed to parse TXT: {str(e)}")
            
        return blocks
