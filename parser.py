import pymupdf


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """
    Extract text from a PDF file.

    Args:
        pdf_bytes: PDF file contents as bytes.

    Returns:
        Extracted text as a string.

    Raises:
        ValueError: If the PDF is empty or contains no extractable text.
        Exception: If the PDF cannot be opened or parsed.
    """

    if not pdf_bytes:
        raise ValueError("The PDF file is empty.")

    try:
        # Open PDF directly from memory
        document = pymupdf.open(
            stream=pdf_bytes,
            filetype="pdf"
        )

        text_parts = []

        # Extract text from every page
        for page_number, page in enumerate(document, start=1):

            page_text = page.get_text("text")

            if page_text:
                text_parts.append(page_text)

        document.close()

        # Combine all pages
        text = "\n\n".join(text_parts)

        # Clean up unnecessary whitespace
        text = text.strip()

        if not text:
            raise ValueError(
                "No text could be extracted from the PDF. "
                "The PDF may be scanned or image-based."
            )

        return text

    except ValueError:
        raise

    except Exception as e:
        raise Exception(
            f"Failed to parse PDF: {str(e)}"
        )


def get_pdf_page_count(pdf_bytes: bytes) -> int:
    """
    Return the number of pages in a PDF.
    """

    if not pdf_bytes:
        raise ValueError("The PDF file is empty.")

    try:
        document = pymupdf.open(
            stream=pdf_bytes,
            filetype="pdf"
        )

        page_count = len(document)

        document.close()

        return page_count

    except Exception as e:
        raise Exception(
            f"Could not read PDF page count: {str(e)}"
        )


def clean_resume_text(text: str) -> str:
    """
    Clean extracted resume text before sending it to the AI.
    """

    if not text:
        return ""

    # Normalize line endings
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # Remove excessive spaces
    lines = []

    for line in text.split("\n"):
        line = " ".join(line.split())

        if line:
            lines.append(line)

    # Rebuild text
    cleaned_text = "\n".join(lines)

    return cleaned_text.strip()


def parse_resume(pdf_bytes: bytes) -> dict:
    """
    Complete resume parsing function.

    Returns:
        {
            "text": "...",
            "page_count": 2,
            "character_count": 5000
        }
    """

    text = extract_text_from_pdf(pdf_bytes)

    cleaned_text = clean_resume_text(text)

    page_count = get_pdf_page_count(pdf_bytes)

    return {
        "text": cleaned_text,
        "page_count": page_count,
        "character_count": len(cleaned_text)
    }