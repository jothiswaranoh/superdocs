from typing import List, Dict, Any

class Chunker:
    def __init__(self, target_size: int = 1000):
        self.target_size = target_size

    def chunk(self, blocks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Groups blocks together until target_size is reached, then yields a chunk.
        Preserves page_number and section from the first block in the group.
        """
        chunks = []
        current_chunk_text = ""
        current_page = None
        current_section = None
        chunk_index = 0
        
        for block in blocks:
            text = block["text"]
            if not text:
                continue
                
            if current_chunk_text == "":
                current_page = block["page_number"]
                current_section = block["section"]
                
            # If adding this block exceeds target size and we already have some text,
            # close the current chunk and start a new one.
            # But if the block itself is huge, we will split it afterwards or just let it be slightly larger.
            if len(current_chunk_text) + len(text) > self.target_size and current_chunk_text != "":
                chunks.append({
                    "chunk_index": chunk_index,
                    "content": current_chunk_text.strip(),
                    "page_number": current_page,
                    "section": current_section
                })
                chunk_index += 1
                current_chunk_text = text
                current_page = block["page_number"]
                current_section = block["section"]
            else:
                if current_chunk_text:
                    current_chunk_text += "\n" + text
                else:
                    current_chunk_text = text

        # Add the last chunk
        if current_chunk_text:
            chunks.append({
                "chunk_index": chunk_index,
                "content": current_chunk_text.strip(),
                "page_number": current_page,
                "section": current_section
            })
            
        return chunks

chunker = Chunker()
