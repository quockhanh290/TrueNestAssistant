"""Rule D (owner 47, 53): a price is never reported to the admin. The label itself: test_kr_d_label.py."""
import pytest

from khorule_harness import A, B, M, copy, world  # noqa: F401


@pytest.mark.parametrize("how", ["rented", "deleted", "banned", "hidden"])
def test_d_a_copy_that_left_is_not_part_of_the_gap(world, how):
    high, low = world.home(copy(A, 12 * M, complete=True), copy(B, 6 * M, complete=True))
    world.leave(low, B, how)
    if how == "rented":
        world.age(low, 30)                                   # outside the conflict window, so the home is not held
    world.report()
    assert world.one()["id"] == high
    assert not any(str(6 * M) in text or "6tr" in text for text, _button, _url in world.sent)
