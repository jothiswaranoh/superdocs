import json
import re
from typing import Tuple
import httpx
from loguru import logger
from app.core.config import settings

VALID_CATEGORIES = [
    "Meetings",
    "Architecture",
    "Business",
    "Engineering",
    "Product",
    "Research",
    "Finance",
    "Testing",
    "Documentation",
    "Other",
]


class DocumentClassifierService:
    """Service to classify document content into predefined categories with confidence scores and AI reason."""

    async def classify_document(self, filename: str, content: str) -> Tuple[str, float, str]:
        """
        Classifies filename & content text into one of 10 categories.
        Returns (category, confidence, reason).
        """
        # If OpenAI API Key is present, try LLM API classification first
        if settings.OPENAI_API_KEY and settings.OPENAI_API_KEY.startswith("sk-") and len(settings.OPENAI_API_KEY) > 20:
            try:
                return await self._classify_via_openai(filename, content)
            except Exception as e:
                logger.warning(f"OpenAI API classification failed: {e}. Falling back to rule-based classifier.")

        # Fallback to smart heuristic keyword classifier
        return self._classify_via_heuristics(filename, content)

    async def _classify_via_openai(self, filename: str, content: str) -> Tuple[str, float, str]:
        """Classify via OpenAI chat completions REST endpoint using httpx."""
        system_prompt = (
            "You are an expert AI document classifier. Categorize the given document into EXACTLY one of these categories:\n"
            "Meetings, Architecture, Business, Engineering, Product, Research, Finance, Testing, Documentation, Other.\n"
            "Respond ONLY with a valid JSON object matching this schema:\n"
            '{"category": "<Category>", "confidence": <float between 0.50 and 0.99>, "reason": "<Concise sentence explaining why>"}'
        )

        user_content = f"Filename: {filename}\nText Content Excerpt:\n{content[:2000]}"

        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_content},
                    ],
                    "temperature": 0.1,
                    "response_format": {"type": "json_object"},
                },
            )
            response.raise_for_status()
            result_json = response.json()
            raw_text = result_json["choices"][0]["message"]["content"]
            parsed = json.loads(raw_text)

            cat = parsed.get("category", "Other")
            if cat not in VALID_CATEGORIES:
                cat = "Other"
            conf = round(float(parsed.get("confidence", 0.95)), 2)
            reason = parsed.get("reason", f"Document contains key themes matching {cat}.")
            return cat, conf, reason

    def _classify_via_heuristics(self, filename: str, content: str) -> Tuple[str, float, str]:
        """Smart rule-based heuristic text classifier for offline development."""
        text = f"{filename} {content}".lower()

        # Keyword mapping rules with human-readable reason templates
        rules = [
            (
                "Meetings",
                ["meeting", "standup", "minutes", "agenda", "attendees", "action items", "notes", "sync", "scrum"],
                0.96,
                "Document contains meeting minutes, agenda items, or team discussion notes.",
            ),
            (
                "Architecture",
                ["architecture", "whitepaper", "microservice", "infrastructure", "schema", "system design", "diagram", "mcp", "pipeline"],
                0.97,
                "Document describes system architecture design, infrastructure specifications, or component schemas.",
            ),
            (
                "Business",
                ["proposal", "business", "quarterly", "strategy", "revenue", "roi", "sales", "executive", "market", "agreement", "contract"],
                0.95,
                "Document contains business proposals, market strategy, executive summaries, or financial metrics.",
            ),
            (
                "Engineering",
                ["fastapi", "react", "deployment", "guide", "code", "git", "api", "docker", "endpoint", "backend", "frontend", "python", "typescript"],
                0.96,
                "Document covers software development, API endpoints, backend/frontend implementation, or technical guides.",
            ),
            (
                "Product",
                ["roadmap", "feature", "user story", "specs", "mockup", "ui/ux", "prd", "backlog", "client", "wireframe"],
                0.94,
                "Document outlines product feature roadmaps, PRD specifications, or user interface designs.",
            ),
            (
                "Research",
                ["research", "study", "paper", "dataset", "analysis", "benchmark", "experiment", "model", "vector", "embedding"],
                0.95,
                "Document presents technical research findings, empirical benchmarks, or dataset experimental results.",
            ),
            (
                "Finance",
                ["budget", "invoice", "financial", "expense", "tax", "payroll", "ledger", "cost", "accounting", "xlsx"],
                0.96,
                "Document includes financial spreadsheets, budget breakdowns, invoices, or accounting statements.",
            ),
            (
                "Testing",
                ["test", "unit test", "coverage", "qa", "bug", "cypress", "jest", "pytest", "benchmark test"],
                0.93,
                "Document specifies QA test suites, test coverage metrics, or bug reports.",
            ),
            (
                "Documentation",
                ["readme", "documentation", "guide", "manual", "tutorial", "setup", "install", "how-to", "spec"],
                0.94,
                "Document provides installation instructions, developer tutorials, or technical user manuals.",
            ),
        ]

        for category, keywords, base_conf, reason_text in rules:
            for kw in keywords:
                if re.search(r'\b' + re.escape(kw) + r'\b', text):
                    conf = min(0.99, round(base_conf + (len(kw) * 0.002), 2))
                    return category, conf, f"Categorized as {category}: {reason_text}"

        # Extension fallbacks
        ext = filename.split(".")[-1].lower() if "." in filename else ""
        if ext in ["md", "rst"]:
            return "Documentation", 0.88, "Markdown file format providing developer documentation."
        elif ext in ["py", "ts", "js", "json", "yml"]:
            return "Engineering", 0.90, "Source code or technical configuration file."
        elif ext in ["pdf"]:
            return "Research", 0.85, "PDF document format suitable for academic or technical reference."

        return "Other", 0.82, f"Document classified under general {filename} content matching."


classifier_service = DocumentClassifierService()
