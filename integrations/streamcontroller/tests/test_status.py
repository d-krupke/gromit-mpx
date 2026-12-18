# SPDX-License-Identifier: GPL-3.0-or-later
# test_status.py — the shared StatusPoller (com_dkrupke_GromitMPX/_status.py).
#
# Why: every key on the page calls poll() each second, so the poller must ask Gromit at
# most once per interval, never run two asks at once, still honour a forced ask that
# arrives mid-poll (the state right after a key press), and tell keys only about changes.

from com_dkrupke_GromitMPX._logic import Status
from com_dkrupke_GromitMPX._status import StatusPoller
from tests.harness import Clock

DRAW, OFF = Status(mode="draw"), Status(mode="off")


class Gromit:
    """A fetch whose runs can be held open, to see what happens while a poll is in flight."""

    def __init__(self):
        self.state, self.asked, self.pending = OFF, 0, []

    def fetch(self) -> Status:
        self.asked += 1
        return self.state

    def run_async(self, func, on_done=None) -> None:
        self.pending.append((func, on_done))

    def finish(self) -> None:
        func, on_done = self.pending.pop(0)
        on_done(func(), None)


class Key:
    def __init__(self):
        self.seen = []

    def _on_status(self, status) -> None:
        self.seen.append(status)


def make():
    clock, gromit = Clock(), Gromit()
    return clock, gromit, StatusPoller(gromit.fetch, gromit.run_async, clock=clock.monotonic, interval=1.0)


def test_many_ticks_in_one_interval_ask_once():
    clock, gromit, poller = make()
    for _ in range(20):  # every key on the page ticks
        poller.poll()
    gromit.finish()
    poller.poll()
    assert gromit.asked == 1 and not gromit.pending
    clock.now += 1.0
    poller.poll()
    assert len(gromit.pending) == 1


def test_never_two_asks_at_once_but_a_forced_one_follows():
    _, gromit, poller = make()
    poller.poll()
    poller.poll(force=True)  # a key press while the tick's poll still runs
    assert len(gromit.pending) == 1
    gromit.state = DRAW
    gromit.finish()  # answers with the state from before the press ...
    assert len(gromit.pending) == 1  # ... so it asks again at once
    gromit.finish()
    assert poller.current == DRAW


def test_subscribers_hear_changes_only():
    _, gromit, poller = make()
    key = Key()
    poller.subscribe(key)
    for state in (OFF, OFF, DRAW):
        gromit.state = state
        poller.poll(force=True)
        gromit.finish()
    assert key.seen == [OFF, DRAW]


def test_a_failed_ask_means_unknown():
    _, gromit, poller = make()
    poller.poll()
    gromit.finish()
    poller.poll(force=True)
    _func, on_done = gromit.pending.pop()
    on_done(None, RuntimeError("boom"))
    assert poller.current == Status()


def test_dropped_keys_are_forgotten():
    # StreamController replaces key objects on page reloads; the old ones must not be kept.
    poller = make()[2]
    poller.subscribe(Key())
    assert len(poller._subscribers) == 0
