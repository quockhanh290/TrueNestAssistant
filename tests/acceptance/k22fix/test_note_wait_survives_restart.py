"""K22FIX: the 'waiting for the note' state is stored in the DB, so a bot restart does not lose the note."""
from renter import renter_debrief as rd

WAIT = {"rid": "rq_abc", "home": "h1", "ask_id": 77, "until": 1000.0}


def test_the_stored_wait_is_read_back_in_the_shape_the_bot_keeps_in_memory(tmp_path):
    db = str(tmp_path / "w.sqlite")
    rd.set_note_wait(5, WAIT, path=db)
    assert rd.get_note_wait(5, 900.0, path=db) == WAIT
    assert rd.get_note_wait(6, 900.0, path=db) is None  # another renter has no wait


def test_a_wait_past_its_time_is_gone_and_removed(tmp_path):
    db = str(tmp_path / "w.sqlite")
    rd.set_note_wait(5, WAIT, path=db)
    assert rd.get_note_wait(5, 1001.0, path=db) is None
    assert rd.get_note_wait(5, 900.0, path=db) is None


def test_clearing_the_wait_removes_it_and_a_new_ask_replaces_the_old_one(tmp_path):
    db = str(tmp_path / "w.sqlite")
    rd.set_note_wait(5, WAIT, path=db)
    rd.set_note_wait(5, dict(WAIT, home="h2", ask_id=78), path=db)
    assert rd.get_note_wait(5, 900.0, path=db)["home"] == "h2"
    rd.clear_note_wait(5, path=db)
    assert rd.get_note_wait(5, 900.0, path=db) is None
