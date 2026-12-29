from datetime import UTC, datetime, timedelta

import pytest

from app.domain import evidence as ev
from app.domain.planner import BookView, SessionView, plan_today
from app.domain.scheduler import DueIdea, Event, due_queue, recall_probability, replay

T0 = datetime(2026, 12, 1, 9, tzinfo=UTC)


def at(day, rating, **kw):
    return Event(id=kw.pop("id", f"e{day}-{rating}"), at=T0 + timedelta(days=day), rating=rating, **kw)


def test_replay_is_deterministic_and_order_independent():
    events = [at(0, ev.GOOD), at(3, ev.HARD), at(9, ev.AGAIN), at(10, ev.GOOD)]
    assert replay(events, T0) == replay(list(reversed(events)), T0)


def test_no_evidence_means_first_review_tomorrow():
    m = replay([at(0, None)], T0)
    assert m.due_at == T0 + timedelta(days=1) and m.ladder_step == 0


def test_better_recall_waits_longer():
    due = [replay([at(0, r)], T0).due_at for r in (ev.AGAIN, ev.HARD, ev.GOOD, ev.EASY)]
    assert due == sorted(due) and due[0] < due[3]


def test_ladder_climbs_holds_and_resets():
    def gap(*ratings):
        events = [at(i, r) for i, r in enumerate(ratings)]
        return (replay(events, T0, "ladder").due_at - events[-1].at).days

    assert [gap(*[ev.GOOD] * n) for n in range(1, 7)] == [1, 5, 14, 30, 30, 30]
    assert gap(ev.GOOD, ev.EASY, ev.HARD) == 5
    assert gap(ev.GOOD, ev.GOOD, ev.GOOD, ev.AGAIN) == 1


def test_switching_mode_keeps_the_same_history():
    events = [at(0, ev.GOOD), at(4, ev.GOOD)]
    f, ladder = replay(events, T0), replay(events, T0, "ladder")
    assert f.card == ladder.card and f.ladder_step == ladder.ladder_step == 2


def test_only_the_last_evidence_in_a_session_counts():
    events = [at(0, ev.AGAIN, id="a", session_id="s"), at(0.01, ev.HARD, id="b", session_id="s")]
    assert replay(events, T0).card == replay(events[1:], T0).card


def test_override_replaces_the_event_it_corrects():
    wrong = at(0, ev.AGAIN, id="a", session_id="s")
    fixed = at(5, ev.GOOD, id="b", previous_event_id="a")
    assert replay([wrong, fixed], T0).card == replay([fixed], T0).card


@pytest.mark.parametrize("label", ["absent", "unsure"])
def test_silence_and_doubt_give_no_rating(label):
    assert ev.rating(label) is None


def test_rating_table():
    assert ev.rating("recalled") == ev.GOOD
    assert ev.rating("recalled", gap_days=7, reasoned=True) == ev.EASY
    assert ev.rating("recalled", gap_days=6.9, reasoned=True) == ev.GOOD
    assert ev.rating("recalled_after_cue") == ev.rating("partial") == ev.HARD
    assert ev.rating("could_not_answer") == ev.rating("still_contradicted") == ev.rating("contradicted") == ev.AGAIN


def test_thresholds_turn_doubt_into_unsure():
    assert ev.judge({"recalled": 0.81, "absent": 0.19}).label == "recalled"
    assert ev.judge({"contradicted": 0.69, "absent": 0.31}).label == "unsure"


def test_torn_between_remembered_and_partly_still_gives_credit():
    assert ev.judge({"recalled": 0.17, "partial": 0.54, "contradicted": 0.04, "absent": 0.25}).label == "partial"
    assert ev.judge({"recalled": 0.13, "partial": 0.49, "contradicted": 0.03, "absent": 0.35}).label == "unsure"  # may well have been left out
    assert ev.judge({"recalled": 0.02, "partial": 0.22, "contradicted": 0.39, "absent": 0.37}).label == "unsure"


def test_told_in_your_own_words_is_not_half_of_it():
    assert ev.judge({"recalled": 0.46, "partial": 0.44, "contradicted": 0.03, "absent": 0.07}).label == "recalled"  # "every January he goes home to his country"
    assert ev.judge({"recalled": 0.30, "partial": 0.56, "contradicted": 0.04, "absent": 0.10}).label == "recalled"
    assert ev.judge({"recalled": 0.11, "partial": 0.81, "contradicted": 0.02, "absent": 0.06}).label == "partial"  # a cheetah, but not that it walks free


def test_backlog_keeps_minor_ideas_out_of_queue():
    assert ev.should_queue(3) and ev.should_queue(3, "absent")
    assert not ev.should_queue(2) and not ev.should_queue(1, "recalled")
    assert ev.should_queue(1, "partial") and ev.should_queue(2, "could_not_answer")


def idea(i, book="a", importance=3, age=10):
    m = replay([Event("x", T0 - timedelta(days=age), ev.GOOD)], T0)
    return DueIdea(i, book, importance, m.card, T0 - timedelta(hours=1))


def test_queue_order_cap_and_book_runs():
    assert due_queue([idea("minor", importance=1), idea("core")], T0, 8) == ["core", "minor"]
    assert due_queue([idea("fresh", age=4), idea("faded", age=60)], T0, 8) == ["faded", "fresh"]
    mixed = [idea(f"a{i}") for i in range(5)] + [idea("b0", "b", 1)]
    assert due_queue(mixed, T0, 8) == ["a0", "a1", "a2", "b0", "a3", "a4"]
    assert len(due_queue([idea(f"a{i}", f"b{i}") for i in range(20)], T0, 8)) == 8


def test_undue_ideas_wait():
    later = DueIdea("x", "a", 3, idea("x").card, T0 + timedelta(minutes=1))
    assert due_queue([later], T0, 8) == []


def test_recall_probability_falls_over_time():
    card = replay([at(0, ev.GOOD)], T0).card
    assert recall_probability(card, T0 + timedelta(days=1)) > recall_probability(card, T0 + timedelta(days=30))


def test_plan_picks_the_book_in_hand_and_old_actions():
    today = T0.date()

    def session(i, book, ago, action=None):
        when = T0 - timedelta(days=ago)
        return SessionView(i, book, when.date(), when, 5, action)

    books = [BookView("a", "reading", T0 - timedelta(days=30), 300, 52), BookView("b", "reading", T0 - timedelta(days=9), None, 20),
             BookView("c", "finished", T0, None)]
    sessions = [session("s1", "b", 8, "Call Asha"), session("s2", "a", 2, "Too soon"), session("s3", "b", 20, "Expired")]
    p = plan_today(today=today, now=T0, floor_pages=2, goal_pages=10, review_cap=8, books=books, sessions=sessions, ideas=[])
    assert (p.active_book_id, p.next_page, p.due_action_session_ids) == ("a", 53, ["s1"])
    assert plan_today(today=today, now=T0, floor_pages=2, goal_pages=10, review_cap=8, books=[], sessions=[], ideas=[]).active_book_id is None
