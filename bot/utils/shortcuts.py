import datetime
import html


def truncate_str(string: str, max_word_length: int) -> str:
    """Truncates a given string to a specified maximum number of words."""
    if max_word_length < 0:
        raise ValueError("`max_word_length` must be non-negative")

    words = string.split()
    if len(words) > max_word_length:
        return " ".join(words[:max_word_length]) + "..."
    return string


def get_dtm_str() -> str:
    """Generates a formatted string representing the current date and time."""
    return datetime.datetime.now().strftime("%Y-%m-%d, %I:%M%p")


def link(url: str, text: str, bold: bool = False) -> str:
    """Creates a link using url and text."""
    if bold:
        return f'<b><a href="{url}">{html.escape(text)}</a></b>'
    return f'<a href="{url}">{html.escape(text)}</a>'


def username_link(username: str, name: str) -> str:
    """Creates a Telegram link using username and name."""
    return link(f"https://t.me/{username}", name, True)
