from src.show_flags import convo_lines, sentences_with


def test_sentences_with_matches_whole_number_only():
    d = "Weight is 180 pounds. Started 18 mg daily.\nTake 18 tablets."
    assert sentences_with(d, "18") == ["Started 18 mg daily.", "Take 18 tablets."]


def test_convo_lines_finds_digit_and_word():
    dlg = "[doctor] take ten milligrams [patient] ok [doctor] 10 days"
    assert len(convo_lines(dlg, "10")) == 2


def test_hundreds_are_found_as_words():
    dlg = "[doctor] ibuprofen eight hundred milligrams [patient] ok"
    assert len(convo_lines(dlg, "800")) == 1
