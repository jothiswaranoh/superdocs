from pathlib import Path
from typing import List, Dict, Any

from app.services.parsers.pdf_parser import PDFParser
from app.services.parsers.docx_parser import DOCXParser
from app.services.parsers.txt_parser import TXTParser

class DocumentParser:
    def __init__(self):
        self.parsers = {
            'pdf': PDFParser(),
            'docx': DOCXParser(),
            'txt': TXTParser(),
            'md': TXTParser(),
            'json': TXTParser(),
            'csv': TXTParser(),
            'html': TXTParser(),
            'py': TXTParser(),
            'log': TXTParser(),
        }

    def parse(self, file_path: Path, ext: str) -> List[Dict[str, Any]]:
        ext = ext.lower().strip('.')
        parser = self.parsers.get(ext)
        if not parser:
            # Fallback to TXT parser if we don't know it, but it might fail
            parser = self.parsers['txt']
            
        return parser.parse(file_path)

document_parser = DocumentParser()
