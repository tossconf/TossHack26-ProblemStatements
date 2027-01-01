import unicodedata
from src.normalize import normalize_tamil_text
from src.chunker import chunk_verses


def test_nfc_normalization():
    # Decomposed Tamil syllable vs precomposed NFC
    nfd_sample = unicodedata.normalize("NFD", "கொன்றை")
    cleaned = normalize_tamil_text(f"  {nfd_sample}\u200b  ")
    assert unicodedata.is_normalized("NFC", cleaned)
    assert cleaned == unicodedata.normalize("NFC", "கொன்றை")


def test_structure_aware_chunking():
    sample = """
    # uyir varukkam
    1. அறம் செய விரும்பு
    2. ஆறுவது சினம்
    """
    records = chunk_verses(
        raw_text=sample,
        work="Aathichoodi",
        source="Project Madurai",
        licence="Public Domain",
    )
    assert len(records) == 2
    assert records[0].id == "aathichoodi_0001"
    assert records[0].section == "uyir varukkam"
    assert records[0].text == "அறம் செய விரும்பு"
    assert records[1].verse == 2