"""Chain of Responsibility: each tray hands out what it can and passes the rest to the next tray."""

from __future__ import annotations


class AtmError(Exception):
    pass


class InsufficientFundsError(AtmError):
    """The ATM holds less money than requested."""


class CannotDispenseError(AtmError):
    """There is enough money, but the amount cannot be made from the notes left."""


class Tray:
    """One handler of the chain: notes of a single denomination."""

    def __init__(self, denomination: int, count: int):
        if denomination <= 0 or count < 0:
            raise ValueError("denomination must be positive and count non-negative")
        self.denomination = denomination
        self.count = count
        self.next: Tray | None = None

    def set_next(self, tray: Tray) -> Tray:
        """Link the next handler and return it (so that a.set_next(b).set_next(c) works)."""
        self.next = tray
        return tray

    def plan(self, amount: int) -> dict[int, int]:
        """Return {denomination: notes} for ``amount`` without touching the counts.

        Take what you can from this tray and pass the rest to ``self.next``.
        Raise CannotDispenseError if the chain cannot make the amount.

        Greedy first (as many own notes as possible), then backtracking: if the rest of the chain
        cannot make the remainder, try again with one note fewer from this tray.
        """
        if amount < 0:
            raise ValueError("amount must not be negative")
        if amount == 0:
            return {}
        for notes in range(min(self.count, amount // self.denomination), -1, -1):
            rest = amount - notes * self.denomination
            own = {self.denomination: notes} if notes else {}
            if rest == 0:
                return own
            if self.next is None:
                continue
            try:
                return own | self.next.plan(rest)
            except CannotDispenseError:
                continue
        raise CannotDispenseError(f"cannot make {amount} from the notes left")


class ATM:
    """Builds the chain of trays, largest denomination first.

    withdraw() is all or nothing: on any error no note leaves the ATM.
    """

    def __init__(self, cash: dict[int, int]):
        if not cash:
            raise ValueError("an ATM needs at least one tray")
        self._trays = [Tray(denomination, count) for denomination, count in sorted(cash.items(), reverse=True)]
        self._head = self._trays[0]
        current = self._head
        for tray in self._trays[1:]:
            current = current.set_next(tray)

    @property
    def balance(self) -> int:
        return sum(tray.denomination * tray.count for tray in self._trays)

    def notes(self) -> dict[int, int]:
        return {tray.denomination: tray.count for tray in self._trays}

    def withdraw(self, amount: int) -> dict[int, int]:
        if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
            raise ValueError("amount must be a positive integer")
        if amount > self.balance:
            raise InsufficientFundsError(f"the ATM holds {self.balance}, requested {amount}")
        plan = self._head.plan(amount)  # raises CannotDispenseError; nothing has been taken yet
        for tray in self._trays:
            tray.count -= plan.get(tray.denomination, 0)
        return plan
