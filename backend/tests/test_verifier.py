import pytest

from app.domain.leak import names_an_answer
from app.domain.verifier import verify_quote

EN = """We are made for co-operation, like feet, like hands, like eyelids. To act against one
another, then, is contrary to nature. He counted 640 repairs, and it is not enough to be busy.
The guess is not meant to be right. It is meant to be writ-
ten down with care every single day."""
HI = "भूलना असफलता नहीं है, वह केवल यह बताता है कि कहाँ लौटना है। दस पन्ने पढ़ने के बाद मैं दो मिनट रुकता हूँ। कुल ४२ लोग आए थे और सब चुप रहे।"


def ok(quote, page=EN):
    return verify_quote(quote, page)


def test_exact_match_returns_the_page_wording():
    r = ok("to act against ONE another, then, is contrary to nature")
    assert r.ok and r.score == 100
    assert r.matched == "To act against one another, then, is contrary to nature"


def test_curly_quotes_ellipsis_and_line_breaks_are_tolerated():
    assert ok("“It is meant to be written down with care…”").score == 100


def test_ocr_noise_is_tolerated():
    r = ok("To act against one another, then, is contrarv to nature")
    assert r.ok and 92 <= r.score < 100
    assert "contrary" in r.matched


def test_invented_quote_is_rejected():
    r = ok("Happiness depends upon the quality of your thoughts")
    assert not r.ok and r.reason == "quote not found on page"


@pytest.mark.parametrize("quote", ["The guess is meant to be right. It is meant to be", "it is enough to be busy. The guess is not meant"])
def test_flipped_english_negation_is_rejected(quote):
    assert not ok(quote).ok


def test_flipped_hindi_negation_is_rejected():
    # Long enough that dropping one word still scores above 92: only the negation check can catch it.
    true = "भूलना असफलता नहीं है, वह केवल यह बताता है कि कहाँ लौटना है। दस पन्ने पढ़ने के बाद मैं दो मिनट रुकता हूँ"
    assert ok(true, HI).ok
    r = ok(true.replace("नहीं ", ""), HI)
    assert not r.ok and r.score >= 92 and "negation" in r.reason


def test_flipped_negation_in_a_long_english_quote_reaches_the_negation_check():
    r = ok("To act against one another, then, is contrary to nature. He counted 640 repairs, and it is enough to be busy. The guess")
    assert not r.ok and r.score >= 92 and "negation" in r.reason


def test_changed_number_is_rejected():
    r = ok("He counted 540 repairs, and it is not enough to be busy")
    assert not r.ok and "number" in r.reason


def test_changed_indic_digit_is_rejected_but_script_is_not():
    assert ok("कुल 42 लोग आए थे और सब चुप रहे", HI).ok
    assert not ok("कुल ४३ लोग आए थे और सब चुप रहे", HI).ok


def test_quote_cut_inside_a_word_is_not_exact():
    # "not" cut out of "nothing" must not pass as an exact match.
    r = verify_quote("in the end there was not", "He said that in the end there was nothing left to say.")
    assert not r.ok


@pytest.mark.parametrize("quote", ["contrary to nature", " ".join(["word"] * 26), ""])
def test_length_limits(quote):
    assert "words" in ok(quote).reason


def test_hindi_words_are_counted_whole():
    assert not ok("वह केवल यह बताता", HI).ok  # four words, not more
    assert ok("वह केवल यह बताता है", HI).ok


def test_empty_page():
    assert not ok("To act against one another is wrong", "").ok


def test_leak_check_needs_every_word_of_a_term():
    assert names_an_answer("Why does Marcus mention co-operation between hands?", ["hands"])
    assert not names_an_answer("Why does that matter?", ["upper teeth", ""])
    assert not names_an_answer("What about the upper shelf?", ["upper teeth"])
    assert names_an_answer("क्या भूलना असफलता है?", ["असफलता"])
