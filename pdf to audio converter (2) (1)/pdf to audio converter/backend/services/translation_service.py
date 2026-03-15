"""
Translation service.
Priority order:
  1. deep-translator (free, no API key needed)
  2. googletrans (free, unofficial)
  3. Google Cloud Translation API (if GOOGLE_TRANSLATE_API_KEY is set)
"""

# Maximum characters per chunk (Google Translate limit is ~5000)
CHUNK_SIZE = 4500


def translate_text(text: str, target_language: str, source_language: str = "auto") -> str:
    """
    Translate text to the target language.
    Automatically chunks large texts.
    """
    if not text.strip():
        return text

    chunks = _split_into_chunks(text, CHUNK_SIZE)
    translated_chunks = []

    for chunk in chunks:
        translated_chunks.append(_translate_chunk(chunk, target_language, source_language))

    return "\n".join(translated_chunks)


def _split_into_chunks(text: str, size: int):
    """Split text by paragraphs, keeping chunks under `size` characters."""
    paragraphs = text.split("\n")
    chunks = []
    current = []
    current_len = 0

    for para in paragraphs:
        if current_len + len(para) + 1 > size and current:
            chunks.append("\n".join(current))
            current = [para]
            current_len = len(para)
        else:
            current.append(para)
            current_len += len(para) + 1

    if current:
        chunks.append("\n".join(current))

    return chunks


def _translate_chunk(text: str, target_language: str, source_language: str) -> str:
    # Try deep-translator first
    try:
        return _deep_translator(text, target_language, source_language)
    except Exception:
        pass

    # Try googletrans
    try:
        return _googletrans(text, target_language)
    except Exception:
        pass

    # Try Google Cloud API
    try:
        return _google_cloud_translate(text, target_language)
    except Exception:
        pass

    # Return original text if all translators fail
    return text


def _deep_translator(text: str, target: str, source: str) -> str:
    from deep_translator import GoogleTranslator
    src = "auto" if source == "auto" else source
    translator = GoogleTranslator(source=src, target=target)
    return translator.translate(text)


def _googletrans(text: str, target: str) -> str:
    from googletrans import Translator
    translator = Translator()
    result = translator.translate(text, dest=target)
    return result.text


def _google_cloud_translate(text: str, target: str) -> str:
    import os, requests
    api_key = os.environ.get("GOOGLE_TRANSLATE_API_KEY", "")
    if not api_key:
        raise RuntimeError("No Google Cloud API key configured")

    url = "https://translation.googleapis.com/language/translate/v2"
    resp = requests.post(url, params={"key": api_key}, json={
        "q": text, "target": target, "format": "text"
    })
    resp.raise_for_status()
    return resp.json()["data"]["translations"][0]["translatedText"]
