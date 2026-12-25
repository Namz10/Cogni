import pytest

from app.domain.pages import count_pages, idea_caps, merge, size


def test_merge_and_size():
    assert merge([(5, 9), (1, 3), (4, 4), (20, 21)]) == [(1, 9), (20, 21)]
    assert size([(1, 10), (5, 12)]) == 12


def test_first_log_counts_every_page():
    c = count_pages((41, 52), [], [])
    assert (c.pages_counted, c.is_reread) == (12, False)


def test_double_submit_counts_once():
    assert count_pages((41, 52), [(41, 52)], []).pages_counted == 0


def test_overlap_counts_only_new_pages():
    assert count_pages((50, 60), [(41, 52)], []).pages_counted == 8


def test_reread_counts_for_the_habit():
    c = count_pages((41, 45), [], [(30, 60)])
    assert (c.pages_counted, c.is_reread) == (5, True)


def test_partly_new_range_is_not_a_reread():
    assert not count_pages((55, 65), [], [(30, 60)]).is_reread


@pytest.mark.parametrize(("snapped", "caps"), [(0, (0, 0)), (1, (3, 2)), (2, (6, 4)), (3, (9, 5)), (4, (12, 5)), (6, (12, 5))])
def test_idea_caps_scale_with_snapped_pages(snapped, caps):
    assert idea_caps(snapped) == caps
