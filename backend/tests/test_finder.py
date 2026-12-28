import pytest

from app.domain.titles import free_in_india, last_death, names
from app.services.finder import search


@pytest.mark.parametrize(("title", "author", "starts", "by"), [
    ("Pride and Prejudice", "Jane Austen", "Pride and Prejudice", "Jane Austen"),
    ("pride and prejudce", "jane austin", "Pride and Prejudice", "Jane Austen"),
    ("Crime and Punishment", "Dostoevsky", "Crime and Punishment", "Dostoyevsky"),
    ("Alice in Wonderland", "Lewis Carroll", "Alice's Adventures in Wonderland", "Lewis Carroll"),
    ("The Art of War", "Sun Tzu", "The Art of War", "Sunzi"),
    ("Frankenstein", None, "Frankenstein", "Shelley"),
    ("The Home and the World", "Tagore", "The Home and the World", "Tagore"),
    ("Moby Dick", "Melville", "Moby", "Melville"),
])
def test_finds_a_free_book_however_it_is_typed(title: str, author: str | None, starts: str, by: str) -> None:
    best = search(title, author, 2026)[0]
    assert best.title.replace("’", "'").startswith(starts) and by in best.author and best.free


@pytest.mark.parametrize(("title", "author"), [
    ("Atomic Habits", "James Clear"), ("Harry Potter and the Philosopher's Stone", "J.K. Rowling"), ("The Alchemist", "Paulo Coelho"),
    ("The God of Small Things", "Arundhati Roy"), ("Train to Pakistan", "Khushwant Singh"), ("Wings of Fire", "A P J Abdul Kalam"), ("?!", None),
])
def test_never_offers_another_book_instead(title: str, author: str | None) -> None:
    assert search(title, author, 2026) == []


def test_without_an_author_the_reader_can_see_whose_book_it_is() -> None:
    assert "Ben Jonson" in search("The Alchemist", None, 2026)[0].author


def test_free_in_america_is_not_enough() -> None:
    styles = search("The Mysterious Affair at Styles", "Agatha Christie", 2026)[0]
    assert not styles.free  # she died in 1976
    assert not free_in_india(1966, 2026) and free_in_india(1965, 2026)


def test_a_living_translator_keeps_a_book_protected() -> None:
    assert last_death("Kafka, Franz, 1883-1924; Wyllie, David (Translator) [Translator]") is None
    assert not free_in_india(None, 2026)
    assert last_death("Austen, Jane, 1775-1817; Someone, Living, 1970- [Illustrator]") == 1817
    assert last_death("Homer, 751? BCE-651? BCE; Butler, Samuel, 1835-1902 [Translator]") == 1902


def test_names_read_naturally() -> None:
    assert names("Fitzgerald, F. Scott (Francis Scott), 1896-1940") == "F. Scott Fitzgerald"
    assert names("Marcus Aurelius, Emperor of Rome, 121-180") == "Marcus Aurelius"
    assert names("Tolstoy, Leo, graf, 1828-1910; Maude, Aylmer, 1858-1938 [Translator]") == "Leo Tolstoy; Aylmer Maude"
