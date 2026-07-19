from search_providers.budgets import BudgetLedger, ProviderBudget
from search_providers.cascade import run_search_cascade
from search_providers.config import reset_search_ledger
from search_providers.base import ProviderEntry
from search_providers.types import ProviderAttempt, ProviderTier, SearchHit


class FakeProvider:
    def __init__(
        self,
        name: str,
        *,
        tier: ProviderTier,
        hits: list[SearchHit] | None = None,
        blocked: bool = False,
        configured: bool = True,
    ) -> None:
        self.name = name
        self.tier = tier
        self.budget = ProviderBudget(block_cooldown_sec=60)
        self._hits = hits or []
        self._blocked = blocked
        self._configured = configured
        self.calls = 0

    def is_configured(self) -> bool:
        return self._configured

    def search(self, query: str, *, limit: int) -> ProviderAttempt:
        self.calls += 1
        if self._blocked:
            return ProviderAttempt(provider=self.name, blocked=True)
        return ProviderAttempt(provider=self.name, hits=self._hits[:limit])


def _entry(fake: FakeProvider) -> ProviderEntry:
    return ProviderEntry(
        name=fake.name,
        tier=fake.tier,
        budget=fake.budget,
        search_fn=fake,
    )


def test_paid_skipped_while_free_has_budget():
    reset_search_ledger()
    ledger = BudgetLedger()
    free = FakeProvider("free_a", tier="free", hits=[])
    paid = FakeProvider(
        "paid_a",
        tier="paid",
        hits=[SearchHit(url="https://shop.example/item", title="Product")],
    )

    outcome = run_search_cascade(
        "smeg kettle",
        providers=[_entry(free), _entry(paid)],
        ledger=ledger,
        limit=8,
    )

    assert free.calls == 1
    assert paid.calls == 0
    assert outcome.status == "empty"


def test_paid_runs_when_free_blocked():
    reset_search_ledger()
    ledger = BudgetLedger()
    ledger.mark_blocked("free_a", 120)
    free = FakeProvider("free_a", tier="free", hits=[])
    paid = FakeProvider(
        "paid_a",
        tier="paid",
        hits=[SearchHit(url="https://shop.example/item", title="Smeg Kettle")],
    )

    outcome = run_search_cascade(
        "smeg kettle",
        providers=[_entry(free), _entry(paid)],
        ledger=ledger,
        limit=8,
    )

    assert free.calls == 0
    assert paid.calls == 1
    assert outcome.status == "ok"
    assert outcome.hits[0].title == "Smeg Kettle"


def test_monthly_budget_blocks_provider():
    reset_search_ledger()
    ledger = BudgetLedger()
    budget = ProviderBudget(max_per_month=2, block_cooldown_sec=0)
    provider = FakeProvider("free_a", tier="free", hits=[])
    provider.budget = budget
    entry = _entry(provider)

    run_search_cascade("one", providers=[entry], ledger=ledger)
    run_search_cascade("two", providers=[entry], ledger=ledger)
    outcome = run_search_cascade("three", providers=[entry], ledger=ledger)

    assert provider.calls == 2
    assert outcome.status == "rate_limited"


def test_second_free_runs_when_first_free_blocked():
    reset_search_ledger()
    ledger = BudgetLedger()
    ledger.mark_blocked("free_a", 120)
    free_a = FakeProvider("free_a", tier="free", hits=[], blocked=True)
    free_b = FakeProvider(
        "free_b",
        tier="free",
        hits=[SearchHit(url="https://shop.example/kettle", title="Smeg Kettle")],
    )
    paid = FakeProvider(
        "paid_a",
        tier="paid",
        hits=[SearchHit(url="https://other.example/kettle", title="Other")],
    )

    outcome = run_search_cascade(
        "smeg kettle",
        providers=[_entry(free_a), _entry(free_b), _entry(paid)],
        ledger=ledger,
        limit=8,
    )

    assert free_a.calls == 0
    assert free_b.calls == 1
    assert paid.calls == 0
    assert outcome.status == "ok"
    assert outcome.hits[0].title == "Smeg Kettle"


def test_cascade_empty_without_retry_when_paid_configured():
    reset_search_ledger()
    ledger = BudgetLedger()
    free = FakeProvider("free_a", tier="free", hits=[], blocked=True)
    paid = FakeProvider("paid_a", tier="paid", hits=[])

    outcome = run_search_cascade(
        "smeg kettle",
        providers=[_entry(free), _entry(paid)],
        ledger=ledger,
        limit=8,
    )

    assert free.calls == 1
    assert paid.calls == 1
    assert outcome.status == "empty"
    assert outcome.retry_after_seconds == 0
