from docx import Document
from pathlib import Path
from typing import List, Dict, Any

class DOCXParser:
    def parse(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Parses a DOCX file block by block.
        Preserves headings as 'section'. page_number is null.
        """
        blocks = []
        try:
            doc = Document(str(file_path))
            current_section = None
            
            for para in doc.paragraphs:
                text = para.text.strip()
                if not text:
                    continue
                
                # Detect if it's a heading
                if para.style.name.startswith('Heading'):
                    current_section = text
                    # We can also add the heading itself as a block
                    blocks.append({
                        "page_number": None,
                        "section": current_section,
                        "text": text
                    })
                else:
                    blocks.append({
                        "page_number": None,
                        "section": current_section,
                        "text": text
                    })
                    
            # Parse tables
            for table in doc.tables:
                for row in table.rows:
                    row_data = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if row_data:
                        blocks.append({
                            "page_number": None,
                            "section": current_section,
                            "text": " | ".join(row_data)
                        })
                        
        except Exception as e:
            raise RuntimeError(f"Failed to parse DOCX: {str(e)}")
        
        return blocks
