"""Text normalization for answers and phrases."""
import re
import unicodedata

_QUOTES = str.maketrans({
    "‘": "'", "’": "'", "‚": "'", "‛": "'",
    "“": '"', "”": '"', "„": '"', "‟": '"',
    "–": "-", "—": "-",
})
_THOUSANDS = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")
_SPACE = re.compile(r"\s+")


def normalize(text):
    """Return the normalized form of text (NFKC, lower case, plain quotes and dashes)."""
    s = unicodedata.normalize("NFKC", text).lower().translate(_QUOTES)
    s = _THOUSANDS.sub("", s)
    return _SPACE.sub(" ", s).strip()
