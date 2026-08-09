import csv
from pathlib import Path
from loguru import logger


class TextExtractor:
    """Utility service to extract text from PDF, DOCX, XLSX, Markdown, TXT, and CSV files."""

    @staticmethod
    def extract_text(file_path: Path) -> str:
        """Extract text from file based on file extension."""
        if not file_path.exists():
            logger.warning(f"File does not exist: {file_path}")
            return ""

        ext = file_path.suffix.lower()

        try:
            if ext == ".pdf":
                return TextExtractor._extract_pdf(file_path)
            elif ext == ".docx":
                return TextExtractor._extract_docx(file_path)
            elif ext in [".xlsx", ".xls"]:
                return TextExtractor._extract_xlsx(file_path)
            elif ext in [".csv", ".tsv"]:
                return TextExtractor._extract_csv(file_path)
            else:
                # Markdown, TXT, code files, or fallback plain text
                return file_path.read_text(encoding="utf-8", errors="ignore")
        except Exception as e:
            logger.error(f"Error extracting text from {file_path.name} ({ext}): {e}")
            return f"Filename: {file_path.name}. Extraction fallback."

    @staticmethod
    def _extract_pdf(file_path: Path) -> str:
        try:
            import pypdf
            reader = pypdf.PdfReader(file_path)
            text_parts = []
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    text_parts.append(extracted)
            return "\n".join(text_parts)
        except Exception as e:
            logger.warning(f"pypdf extraction error for {file_path.name}: {e}")
            return file_path.name

    @staticmethod
    def _extract_docx(file_path: Path) -> str:
        try:
            import docx
            doc = docx.Document(file_path)
            full_text = [para.text for para in doc.paragraphs if para.text.strip()]
            return "\n".join(full_text)
        except Exception as e:
            logger.warning(f"python-docx extraction error for {file_path.name}: {e}")
            return file_path.name

    @staticmethod
    def _extract_xlsx(file_path: Path) -> str:
        try:
            import openpyxl
            wb = openpyxl.load_workbook(file_path, data_only=True)
            lines = []
            for sheet in wb.worksheets:
                lines.append(f"Sheet: {sheet.title}")
                for row in sheet.iter_rows(values_only=True):
                    row_values = [str(cell) for cell in row if cell is not None]
                    if row_values:
                        lines.append(" | ".join(row_values))
            return "\n".join(lines[:100])  # limit lines
        except Exception as e:
            logger.warning(f"openpyxl extraction error for {file_path.name}: {e}")
            return file_path.name

    @staticmethod
    def _extract_csv(file_path: Path) -> str:
        try:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
            lines = content.splitlines()[:50]
            return "\n".join(lines)
        except Exception as e:
            logger.warning(f"CSV extraction error for {file_path.name}: {e}")
            return file_path.name


text_extractor = TextExtractor()
