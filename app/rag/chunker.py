"""
LESSON 8 - Document chunker

Purpose: Cuts each policy document into small pieces (chunks) by heading/paragraph, keeping the heading for citations.
You will learn: string processing, regex

TODO: fill this in during Lesson 8.
"""
import re

HEADING = re.compile(r"^#{1,6}\s")


def chunk_markdown(text: str, doc_id: str, max_chars: int = 900) -> list[dict]:
    """Split a Markdown document into small chunks for search.

    Header-aware: each chunk remembers the heading it came from (used for citations).
    Paragraph-preserving: paragraphs are never cut in half; they're grouped until
    the chunk would grow past max_chars.
    """
    # 1. Split into (heading, body) sections
    sections = []
    heading, lines = "", []
    for line in text.splitlines():
        if HEADING.match(line):
            if lines:
                sections.append((heading, "\n".join(lines).strip()))
            heading, lines = line.lstrip("# ").strip(), []
        else:
            lines.append(line)
    if lines:
        sections.append((heading, "\n".join(lines).strip()))

    # 2. Group each section's paragraphs into chunks of at most max_chars
    pieces = []
    for heading, body in sections:
        if not body:
            continue
        current = ""
        for paragraph in re.split(r"\n\s*\n", body):
            if current and len(current) + len(paragraph) + 2 > max_chars:
                pieces.append((heading, current))
                current = paragraph
            else:
                current = f"{current}\n\n{paragraph}" if current else paragraph
        if current:
            pieces.append((heading, current))

    # 3. Give every chunk a stable id and keep its source for citations
    return [{"chunk_uid": f"{doc_id}_chunk_{i}", "doc_id": doc_id, "heading": h, "text": t}
            for i, (h, t) in enumerate(pieces)]