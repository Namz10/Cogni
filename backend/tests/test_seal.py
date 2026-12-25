from app.domain.seal import check_takeaway

QUOTE = "To act against one another, then, is contrary to nature"
HINDI_QUOTE = "पीली रेखा यह बताती है कि वाक्य महत्वपूर्ण था, यह नहीं बताती कि हम उसे समझे"


def test_short_takeaways_are_rejected_in_both_scripts():
    assert check_takeaway("People should work together", []).code == "takeaway_too_short"
    assert check_takeaway("हमें साथ काम करना चाहिए", []).code == "takeaway_too_short"  # five words with vowel signs


def test_six_hindi_words_are_enough():
    assert check_takeaway("हमें हमेशा साथ काम करना चाहिए", []).ok


def test_copied_quote_is_rejected():
    r = check_takeaway("To act against one another is contrary to nature.", [QUOTE])
    assert not r.ok and r.code == "takeaway_copied"
    assert check_takeaway(HINDI_QUOTE, [HINDI_QUOTE]).code == "takeaway_copied"


def test_own_words_pass():
    assert check_takeaway("Rude people can't hurt me unless I start fighting them back", [QUOTE]).ok


def test_other_script_is_passed_on_for_a_translation_check():
    r = check_takeaway("एक दूसरे के विरुद्ध काम करना प्रकृति के विपरीत है", [QUOTE, HINDI_QUOTE])
    assert r.ok and r.cross_script_quotes == [QUOTE]
