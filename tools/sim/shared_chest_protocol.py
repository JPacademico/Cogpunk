"""Exercise the shared-chest reservation model with ordered, delayed messages.

Run with ``python -P tools/sim/shared_chest_protocol.py --runs 10000``.
This models item conservation and visible chest sync, independent of Terraria's UI and save files.
"""

import argparse
from collections import Counter, deque
from dataclasses import dataclass, field
from random import Random


SLOTS = range(4)
WHOLE, SOLO = len(SLOTS), len(SLOTS) + 1
CHESTS = range(2)


def reserved(scope):
    if scope is None:
        return set()
    return set(SLOTS) if scope in (WHOLE, SOLO) else {scope}


@dataclass
class Viewer:
    chest: int
    session: int
    scope: int | None = None
    pending: tuple[int, int] | None = None
    target: int | None = None
    dirty: set[int] = field(default_factory=set)
    hidden: set[int] = field(default_factory=set)


class Model:
    def __init__(self, count):
        self.chests = [[4, 5, 6, 7], [8, 9, 10, 11]]
        self.views = [None] * count
        self.local = [None] * count
        self.copy = [[[0] * len(SLOTS) for _ in CHESTS] for _ in range(count)]
        self.bags = [[3, 4] for _ in range(count)]
        self.inbox = [deque() for _ in range(count)]
        self.outbox = [deque() for _ in range(count)]
        self.session = self.sequence = 0
        self.initial = self.totals()

    def totals(self):
        result = Counter()
        for stacks in self.chests:
            for slot, amount in enumerate(stacks):
                result[slot % 2] += amount
        for bag in self.bags:
            result.update(dict(enumerate(bag)))
        return result

    def viewers(self, chest):
        return [(player, view) for player, view in enumerate(self.views) if view and view.chest == chest]

    def snapshot(self, player, chest, slots):
        for slot in slots:
            self.outbox[player].append(("slot", chest, slot, self.chests[chest][slot]))

    def flush(self, chest):
        members = self.viewers(chest)
        for writer, view in members:
            for reader, _ in members:
                if reader != writer:
                    self.snapshot(reader, chest, view.dirty)
            view.dirty.clear()

    def publish(self, chest):
        members = self.viewers(chest)
        for player, view in members:
            hidden = set()
            for _, other in members:
                if other is not view and other.scope != SOLO:
                    hidden.update(reserved(other.scope))
            if hidden != view.hidden:
                view.hidden = hidden
                self.outbox[player].append(("hidden", chest, view.session, hidden))

    def grant(self, chest):
        self.flush(chest)
        members = self.viewers(chest)
        occupied = set()
        for _, view in members:
            slots = reserved(view.scope)
            assert occupied.isdisjoint(slots), "overlapping reservations"
            occupied.update(slots)
        requests = sorted((view.pending, player, view) for player, view in members if view.pending)
        if len(members) == 1 and not occupied:
            player, view = members[0]
            requests = [((0, SOLO), player, view)]
        for (_, scope), player, view in requests:
            slots = reserved(scope)
            if occupied.isdisjoint(slots):
                occupied.update(slots)
                view.scope, view.pending = scope, None
                self.snapshot(player, chest, slots)
                self.outbox[player].append(("grant", chest, view.session, scope))
            if scope == WHOLE:
                break
        self.publish(chest)

    def open_chest(self, player, chest):
        old = self.views[player]
        if old:
            if old.chest == chest:
                return
            if old.scope is not None:
                old.target = chest
                self.outbox[player].append(("return", old.chest, old.session, old.scope))
                return
            self.close(player)
        self.flush(chest)
        members = self.viewers(chest)
        for other, view in members:
            if view.scope == SOLO:
                self.outbox[other].append(("return", chest, view.session, SOLO))
        self.session += 1
        view = self.views[player] = Viewer(chest, self.session, None if members else SOLO)
        self.snapshot(player, chest, SLOTS)
        self.outbox[player].append(("open", chest, view.session, view.scope))
        self.publish(chest)

    def close(self, player):
        if view := self.views[player]:
            self.flush(view.chest)
            self.views[player] = None
            self.grant(view.chest)

    def server_read(self, player):
        if not self.inbox[player]:
            return
        kind, chest, *args = self.inbox[player].popleft()
        if kind == "open":
            self.open_chest(player, chest)
            return
        view = self.views[player]
        if kind == "close":
            if view and view.chest == chest and view.session == args[0]:
                self.close(player)
            return
        if kind == "write":
            slot, amount = args
            assert view and view.chest == chest and slot in reserved(view.scope), "legitimate write rejected"
            self.chests[chest][slot] = amount
            view.dirty.add(slot)
            return
        session, scope = args
        if not view or view.chest != chest or view.session != session:
            return
        if kind == "request" and view.scope is None:
            if view.pending is None or view.pending[1] != scope:
                self.sequence += 1
                view.pending = (self.sequence, scope)
            self.grant(chest)
        elif kind == "release" and view.scope == scope:
            view.scope = None
            if view.target is not None:
                self.open_chest(player, view.target)
            else:
                self.grant(chest)

    def client_read(self, player):
        if not self.outbox[player]:
            return
        kind, chest, *args = self.outbox[player].popleft()
        if kind == "slot":
            slot, amount = args
            self.copy[player][chest][slot] = amount
            return
        session, scope = args
        view = self.local[player]
        if kind == "open":
            self.local[player] = Viewer(chest, session, scope)
        elif view and view.chest == chest and view.session == session:
            if kind == "grant":
                view.scope = scope
                view.hidden.difference_update(reserved(scope))
                if scope != SOLO and (view.pending is None or view.pending[1] != scope):
                    self.release(player)
                    if view.pending:
                        self.inbox[player].append(("request", chest, session, view.pending[1]))
                else:
                    view.pending = None
            elif kind == "return" and view.scope is not None and scope == view.scope:
                self.release(player)
            elif kind == "hidden":
                view.hidden = scope

    def release(self, player):
        if (view := self.local[player]) and view.scope is not None:
            self.inbox[player].append(("release", view.chest, view.session, view.scope))
            view.scope = None

    def edit(self, player, scope, amount):
        view = self.local[player]
        if not view or scope in view.hidden:
            return
        if view.scope not in (scope, WHOLE, SOLO):
            self.release(player)
            if not view.pending or view.pending[1] != scope:
                view.pending = (0, scope)
                self.inbox[player].append(("request", view.chest, view.session, scope))
            return
        slots = self.copy[player][view.chest]
        bag = self.bags[player]
        for slot in reserved(scope):
            resource = slot % 2
            moved = max(-bag[resource], min(amount, slots[slot]))
            if moved:
                bag[resource] += moved
                slots[slot] -= moved
                self.inbox[player].append(("write", view.chest, slot, slots[slot]))
        if view.scope != SOLO:
            self.release(player)

    def drain(self):
        for _ in range(100):
            if not any(self.inbox) and not any(self.outbox):
                break
            for player in range(len(self.views)):
                self.server_read(player)
                self.client_read(player)
            for chest in CHESTS:
                self.flush(chest)
        else:
            raise AssertionError("queues did not drain")

    def check(self):
        self.drain()
        assert self.totals() == self.initial, "item totals changed"
        for player, view in enumerate(self.local):
            server = self.views[player]
            if view:
                assert server and (view.chest, view.session) == (server.chest, server.session), "view out of sync"
                assert self.copy[player][view.chest] == self.chests[view.chest], "slots out of sync"
                assert view.hidden == server.hidden, "reservation display out of sync"
            else:
                assert server is None, "closed view kept a server session"


def directed():
    model = Model(3)
    for player in range(3):
        model.inbox[player].append(("open", 0))
    model.drain()
    model.edit(0, 0, 2)
    model.edit(1, 1, -2)
    model.edit(2, 0, 1)
    model.drain()
    assert [view.scope for view in model.views] == [0, 1, None]
    assert [view.hidden for view in model.local] == [{1}, {0}, {0, 1}]
    model.inbox[0].append(("open", 1))
    model.server_read(0)  # Switch reaches the server before the final old-chest edit.
    model.edit(0, 0, 2)
    model.edit(1, 1, -2)
    model.check()
    assert model.views[0].chest == 1 and model.views[2].scope == 0
    model.edit(1, WHOLE, 1)
    model.drain()
    assert model.views[1].scope is None
    model.edit(2, 0, 1)
    model.drain()
    assert model.views[1].scope == WHOLE
    assert model.local[2].hidden == set(SLOTS)
    model.edit(1, WHOLE, 1)
    model.check()
    model.edit(0, 3, -1)
    model.inbox[0].append(("close", 1, model.local[0].session))
    model.local[0] = None
    model.inbox[0].append(("open", 0))
    model.check()


def randomized(rng, count):
    model = Model(count)
    for player in range(count):
        model.inbox[player].append(("open", 0))
    model.drain()
    for _ in range(250):
        player = rng.randrange(count)
        action = rng.randrange(11)
        view = model.local[player]
        if action < 4:
            model.edit(player, rng.randrange(WHOLE + 1), rng.choice((-3, -1, 1, 4)))
        elif action == 4 and view and not any(msg[0] == "open" for msg in model.inbox[player]) and not any(
            msg[0] in ("open", "return") for msg in model.outbox[player]
        ):
            if model.views[player] and model.views[player].target is None:
                model.inbox[player].append(("close", view.chest, view.session))
                model.local[player] = None
        elif action == 5:
            model.inbox[player].append(("open", rng.choice(CHESTS)))
        elif action == 6 and view and view.scope != SOLO:
            model.release(player)
        elif action < 9:
            model.server_read(player)
        elif action == 9:
            model.client_read(player)
        else:
            model.flush(rng.choice(CHESTS))
    model.check()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--runs", type=int, default=10000)
    cli.add_argument("--seed", type=int, default=1)
    options = cli.parse_args()
    random = Random(options.seed)
    directed()
    for run in range(options.runs):
        try:
            randomized(random, 2 + run % 3)
        except AssertionError as exc:
            raise AssertionError(f"seed {options.seed}, run {run + 1}: {exc}") from exc
    print(f"Directed contention, bulk, and switch checks passed. {options.runs:,} randomized runs with 2–4 clients passed.")
