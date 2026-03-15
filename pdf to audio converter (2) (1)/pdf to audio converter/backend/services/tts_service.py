"""
Text-to-Speech service.
Priority order:
  1. gTTS  (Google TTS, free, requires internet)
  2. pyttsx3  (offline, local voices)
"""

# Characters per second at ~150 wpm average reading speed
_CHARS_PER_SECOND = 14


def text_to_speech(text: str, output_path: str, language: str = "en") -> float:
    """
    Convert text to speech and save as MP3.

    Returns:
        Estimated duration in seconds.
    """
    # Normalize language code to BCP-47 (e.g. 'zh' → 'zh-CN')
    lang_code = _normalize_lang(language)

    try:
        return _gtts(text, output_path, lang_code)
    except Exception:
        pass

    try:
        return _pyttsx3(text, output_path)
    except Exception:
        pass

    raise RuntimeError(
        "No TTS library available. Install gTTS:   pip install gTTS\n"
        "or pyttsx3:                                pip install pyttsx3"
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _normalize_lang(lang: str) -> str:
    mapping = {
        "zh": "zh-CN",
        "pt": "pt-BR",
    }
    return mapping.get(lang, lang)


def _gtts(text: str, output_path: str, lang: str) -> float:
    from gtts import gTTS
    tts = gTTS(text=text, lang=lang, slow=False)
    tts.save(output_path)
    duration = len(text) / _CHARS_PER_SECOND
    return round(duration, 2)


def _pyttsx3(text: str, output_path: str) -> float:
    import pyttsx3
    engine = pyttsx3.init()
    engine.setProperty("rate", 150)
    engine.setProperty("volume", 1.0)
    engine.save_to_file(text, output_path)
    engine.runAndWait()
    duration = len(text) / _CHARS_PER_SECOND
    return round(duration, 2)
