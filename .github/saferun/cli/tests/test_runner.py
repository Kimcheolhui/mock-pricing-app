from __future__ import annotations

import unittest

from ghcp_saferun.runner import RunnerError, _delete_sandbox, _sandbox_client_from_created


class FakeSandboxClient:
    sandbox_id = "sandbox-client-id"

    def __init__(self) -> None:
        self.deleted = False

    def exec(self, command: str):  # pragma: no cover - capability marker
        raise NotImplementedError

    def write_file(self, path: str, content: bytes):  # pragma: no cover - capability marker
        raise NotImplementedError

    def begin_delete(self):
        self.deleted = True
        return self

    def result(self):
        return None


class FakeSandboxModel:
    id = "sandbox-model-id"


class FakeSandboxWithoutDelete:
    pass


class FakeGroupClient:
    def __init__(self) -> None:
        self.requested_id = None
        self.deleted_id = None

    def get_sandbox_client(self, sandbox_id: str) -> FakeSandboxClient:
        self.requested_id = sandbox_id
        return FakeSandboxClient()

    def begin_delete_sandbox(self, sandbox_id: str):
        self.deleted_id = sandbox_id
        return self

    def result(self):
        return None


class RunnerTests(unittest.TestCase):
    def test_uses_created_sandbox_client_directly(self) -> None:
        group_client = FakeGroupClient()
        created = FakeSandboxClient()

        sandbox_id, sandbox = _sandbox_client_from_created(group_client, created)

        self.assertEqual(sandbox_id, "sandbox-client-id")
        self.assertIs(sandbox, created)
        self.assertIsNone(group_client.requested_id)

    def test_converts_created_sandbox_model_to_client(self) -> None:
        group_client = FakeGroupClient()

        sandbox_id, sandbox = _sandbox_client_from_created(group_client, FakeSandboxModel())

        self.assertEqual(sandbox_id, "sandbox-model-id")
        self.assertEqual(group_client.requested_id, "sandbox-model-id")
        self.assertIsInstance(sandbox, FakeSandboxClient)

    def test_deletes_sandbox_client_directly(self) -> None:
        group_client = FakeGroupClient()
        sandbox = FakeSandboxClient()

        _delete_sandbox(group_client, sandbox, sandbox.sandbox_id)

        self.assertTrue(sandbox.deleted)
        self.assertIsNone(group_client.deleted_id)

    def test_deletes_sandbox_by_id_when_client_has_no_delete_method(self) -> None:
        group_client = FakeGroupClient()

        _delete_sandbox(group_client, FakeSandboxWithoutDelete(), "sandbox-model-id")

        self.assertEqual(group_client.deleted_id, "sandbox-model-id")

    def test_raises_when_sandbox_cannot_be_deleted(self) -> None:
        with self.assertRaises(RunnerError):
            _delete_sandbox(FakeGroupClient(), FakeSandboxWithoutDelete(), None)


if __name__ == "__main__":
    unittest.main()
