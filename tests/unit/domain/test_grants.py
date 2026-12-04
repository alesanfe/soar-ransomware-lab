"""HEX-F1 — domain rules on PermissionGrant: expiry + environment scoping."""

import time
from types import SimpleNamespace

from soar_lab.domain.grants import PermissionGrant, live_grants


class TestGrantLiveness:
    def test_future_expiry_is_live(self):
        g = PermissionGrant(permission="p", granted_at=0, expires_at=time.time() + 60)
        assert g.is_live() is True

    def test_past_expiry_is_dead(self):
        g = PermissionGrant(permission="p", granted_at=0, expires_at=time.time() - 1)
        assert g.is_live() is False

    def test_boundary_expiry_is_dead(self):
        # expires_at == now means dead — the grant cannot authorize
        # at its own expiry instant.
        g = PermissionGrant(permission="p", granted_at=0, expires_at=1000.0)
        assert g.is_live(now=1000.0) is False
        assert g.is_live(now=999.9) is True


class TestEnvironmentScoping:
    def test_universal_grant_covers_any_environment(self):
        g = PermissionGrant(permission="p", granted_at=0, expires_at=1, environment=None)
        assert g.covers_environment("prod") is True
        assert g.covers_environment("staging") is True
        assert g.covers_environment(None) is True

    def test_scoped_grant_requires_exact_match(self):
        g = PermissionGrant(permission="p", granted_at=0, expires_at=1, environment="prod")
        assert g.covers_environment("prod") is True
        assert g.covers_environment("staging") is False
        assert g.covers_environment(None) is False


class TestLiveGrants:
    def test_prunes_only_expired(self):
        dead = PermissionGrant("p", 0, time.time() - 5)
        live = PermissionGrant("p", 0, time.time() + 60)
        assert live_grants([dead, live]) == [live]

    def test_uses_injected_now_not_wallclock(self):
        # Mutation-hunter: an injected ``now`` far in the future must
        # kill a grant that is still alive by wall clock — mutants that
        # fall back to ``time.time()`` report it live.
        future = time.time() * 2
        g = PermissionGrant("p", 0, time.time() + 3600)
        assert live_grants([g], now=future) == []

    def test_resolves_now_once_and_passes_it_to_every_grant(self, monkeypatch):
        # Mutation-hunter: mutants that hand ``None`` down to is_live()
        # let every grant re-read the wall clock. A ``time`` source that
        # advances on each call distinguishes "resolved once" from
        # "resolved per grant": g1 expires between the two reads, so
        # only per-grant resolution drops it.
        ticks = iter([100.0, 110.0])
        monkeypatch.setattr(
            "soar_lab.domain.grants.time", SimpleNamespace(time=lambda: next(ticks))
        )
        g1 = PermissionGrant("a", 0, 200.0)  # live at every tick
        g2 = PermissionGrant("b", 0, 105.0)  # live at t=100, dead at t=110
        assert live_grants([g1, g2]) == [g1, g2]
