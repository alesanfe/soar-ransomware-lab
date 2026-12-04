#!/usr/bin/env python3
"""Coverage for small adapters: permissions catalog, RedisJobStore,
AsyncioProcessSpawner, and the composition/lifecycle back-compat shims."""




class TestPermissionsCatalog:
    def test_catalog_shape(self):
        from soar_lab.security.permissions import FinePermission, permission_matrix_report

        assert len(FinePermission) > 100
        rep = permission_matrix_report()
        assert rep["catalog_size"] == len(FinePermission)
        assert "alerts" in rep["resources"]
        assert set(rep["roles"]) >= {"admin", "operator", "analyst", "viewer"}
        assert len(rep["roles"]["admin"]) == len(FinePermission)

    def test_role_matrix_least_privilege(self):
        from soar_lab.security.permissions import ROLE_MATRIX, FinePermission

        viewer = ROLE_MATRIX["viewer"]
        assert FinePermission.ALERTS_READ in viewer
        assert FinePermission.ALERTS_CREATE not in viewer
        assert FinePermission.TELEMETRY_CREATE in viewer
        assert ROLE_MATRIX["admin"] == frozenset(FinePermission)

    def test_env_grant_scoping_and_expiry(self):
        from soar_lab.security.permissions import (
            EnvironmentGrant,
            FinePermission,
            effective_permissions,
        )

        g = EnvironmentGrant(
            permission=FinePermission.ALERTS_DELETE,
            environment="prod",
            expires_at=200.0,
            granted_by="admin",
        )
        assert g.active("prod", now=100.0)
        assert not g.active("prod", now=300.0)  # expired
        assert not g.active("staging", now=100.0)  # wrong env

        perms = effective_permissions("viewer", [g], "prod", now=100.0)
        assert FinePermission.ALERTS_DELETE in perms
        perms = effective_permissions("viewer", [g], "staging", now=100.0)
        assert FinePermission.ALERTS_DELETE not in perms
        perms = effective_permissions("nonexistent-role", [], "prod", now=0.0)
        assert perms == frozenset()


class _AsyncRedis:
    def __init__(self):
        self.hashes = {}
        self.lists = {}
        self.expires = {}

    async def hset(self, key, field, value):
        self.hashes.setdefault(key, {})[field] = value

    async def hgetall(self, key):
        return dict(self.hashes.get(key, {}))

    async def lpush(self, key, value):
        self.lists.setdefault(key, []).insert(0, value)

    async def ltrim(self, key, start, stop):
        self.lists[key] = self.lists.get(key, [])[start : stop + 1]

    async def expire(self, key, ttl):
        self.expires[key] = ttl


class TestRedisJobStore:
    async def test_save_and_load_all(self):
        from soar_lab.infrastructure.messaging.redis_job_store import RedisJobStore

        r = _AsyncRedis()
        store = RedisJobStore(r)
        await store.save("j1", '{"a":1}')
        await store.save("j2", b'{"b":2}'.decode())
        rows = await store.load_all()
        assert {x["a"] for x in rows if "a" in x} == {1}
        assert r.lists["soar:testjobs:order"] == ["j2", "j1"]
        assert r.expires["soar:testjobs"] == 7 * 24 * 3600

    async def test_load_all_skips_bad_json_and_bytes(self):
        from soar_lab.infrastructure.messaging.redis_job_store import RedisJobStore

        r = _AsyncRedis()
        r.hashes["soar:testjobs"] = {
            "j1": "not json{",
            "j2": b'{"ok":true}',
        }
        rows = await RedisJobStore(r).load_all()
        assert rows == [{"ok": True}]


class TestAsyncioProcessSpawner:
    async def test_spawn_real_process(self):
        import sys

        from soar_lab.infrastructure.asyncio_process_spawner import AsyncioProcessSpawner

        proc = await AsyncioProcessSpawner().spawn(
            [sys.executable, "-c", "print('hello')"], cwd="/tmp"
        )
        out = await proc.stdout.read()
        await proc.wait()
        assert b"hello" in out and proc.returncode == 0


class TestBackCompatShims:
    def test_composition_reexports(self):
        import soar_lab.bootstrap.composition as canon
        import soar_lab.interfaces.api.composition as shim

        assert shim.create_app is canon.create_app
        assert shim.CompositionRoot is canon.CompositionRoot

    def test_lifecycle_reexports(self):
        import soar_lab.bootstrap.lifecycle as canon
        import soar_lab.interfaces.api.lifecycle as shim

        for name in shim.__all__:
            assert getattr(shim, name) is getattr(canon, name)


class TestRedisJobStoreExactCalls:
    async def test_save_calls_in_exact_order_and_args(self):
        from soar_lab.infrastructure.messaging.redis_job_store import RedisJobStore

        calls = []

        class Spy:
            async def hset(self, key, field, val):
                calls.append(("hset", key, field, val))

            async def lpush(self, key, val):
                calls.append(("lpush", key, val))

            async def ltrim(self, key, a, b):
                calls.append(("ltrim", key, a, b))

            async def expire(self, key, ttl):
                calls.append(("expire", key, ttl))

        await RedisJobStore(Spy()).save("j1", "PAYLOAD")
        assert calls == [
            ("hset", "soar:testjobs", "j1", "PAYLOAD"),
            ("lpush", "soar:testjobs:order", "j1"),
            ("ltrim", "soar:testjobs:order", 0, 999),
            ("expire", "soar:testjobs", 604800),
        ]

    async def test_load_all_bad_first_continues_not_breaks(self):
        """Corrupt row FIRST: a continue→break mutant drops the good
        rows that follow."""
        from soar_lab.infrastructure.messaging.redis_job_store import RedisJobStore

        class R:
            async def hgetall(self, key):
                return {"bad": "not-json{", "good": b"{\"x\":1}"}

        rows = await RedisJobStore(R()).load_all()
        assert rows == [{"x": 1}]

    async def test_load_all_str_passthrough(self):
        from soar_lab.infrastructure.messaging.redis_job_store import RedisJobStore

        class R:
            async def hgetall(self, key):
                return {"j": "{\"a\":2}"}

        assert await RedisJobStore(R()).load_all() == [{"a": 2}]


class TestEffectivePermissions:
    def test_grant_adds_only_when_active(self):
        from soar_lab.security.permissions import (
            EnvironmentGrant,
            FinePermission,
            effective_permissions,
        )

        base = effective_permissions("viewer", [], "staging", now=100.0)
        grant = EnvironmentGrant(
            permission=FinePermission.DLQ_EXECUTE,
            environment="staging",
            expires_at=200.0,
        )
        eff = effective_permissions("viewer", [grant], "staging", now=100.0)
        assert FinePermission.DLQ_EXECUTE in eff
        assert eff == base | {FinePermission.DLQ_EXECUTE}

    def test_grant_wrong_env_and_expiry(self):
        from soar_lab.security.permissions import (
            EnvironmentGrant,
            FinePermission,
            effective_permissions,
        )

        wrong_env = EnvironmentGrant(FinePermission.DLQ_EXECUTE, "prod", 200.0)
        expired = EnvironmentGrant(FinePermission.DLQ_EXECUTE, "staging", 50.0)
        for g in (wrong_env, expired):
            eff = effective_permissions("viewer", [g], "staging", now=100.0)
            assert FinePermission.DLQ_EXECUTE not in eff

    def test_role_base_permissions_without_grants(self):
        """Assert the role's own permissions directly — a ``get(role)``→
        ``get(None)`` mutant strips them; a baseline built from the same
        mutated call would mask it."""
        from soar_lab.security.permissions import FinePermission, effective_permissions

        eff = effective_permissions("viewer", [], "staging", now=100.0)
        assert FinePermission.ALERTS_READ in eff  # viewer base (_READ_ALL)
        assert FinePermission.SEARCH_EXECUTE in eff
        assert FinePermission.DLQ_EXECUTE not in eff
        assert FinePermission.CASES_DELETE not in eff
        admin = effective_permissions("admin", [], "prod", now=0.0)
        assert FinePermission.DLQ_EXECUTE in admin
        assert FinePermission.EXPORT_EXECUTE in admin

    def test_grant_boundary_expires_at_now(self):
        from soar_lab.security.permissions import EnvironmentGrant, FinePermission

        g = EnvironmentGrant(FinePermission.DLQ_EXECUTE, "staging", 100.0)
        assert g.active("staging", 99.9) is True
        assert g.active("staging", 100.0) is False   # > vs >= boundary
        assert g.active("prod", 99.9) is False        # env must match


class TestPermissionCatalogShape:
    def test_build_permissions_name_and_value_format(self):
        from soar_lab.security.permissions import _ACTIONS, _RESOURCES, FinePermission

        assert len(FinePermission) == len(_RESOURCES) * len(_ACTIONS)
        for p in FinePermission:
            res, act = p.value.split(":")
            assert p.name == f"{res.upper()}_{act.upper()}"
            assert res.islower() and act.islower()
        assert FinePermission.ALERTS_READ.value == "alerts:read"
        assert FinePermission.DLQ_EXECUTE.value == "dlq:execute"

    def test_build_permissions_returns_str_map(self):
        """Direct call pins the dict contract — a ``members[name] = None``
        mutant still yields an importable enum but with None values."""
        from soar_lab.security import permissions

        d = permissions._build_permissions()
        assert len(d) == len(permissions._RESOURCES) * len(permissions._ACTIONS)
        assert d["ALERTS_READ"] == "alerts:read"
        assert d["DLQ_EXECUTE"] == "dlq:execute"
        for k, v in d.items():
            res, act = v.split(":")
            assert k == f"{res.upper()}_{act.upper()}"
