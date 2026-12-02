import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from rehearse import POST_BACKUP_INCIDENT, connect, reconcile, replay_incident, restore, run, seed, sha256, snapshot


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)

    def test_rehearsal_restores_and_replays_without_duplicates(self):
        result = run(self.directory)
        self.assertEqual(result["result"], "reconciled")
        self.assertEqual(result["restored_counts"],
                         {"incidents": 3, "repair_evidence": 3, "attachments": 3, "escalations": 1})
        self.assertEqual(result["final_counts"], result["restored_counts"] | {"incidents": 4})
        self.assertEqual(result["simulated_snapshot_age_minutes"], 5)
        self.assertEqual(result["post_backup_incidents_replayed"], 1)
        self.assertEqual(result["duplicate_rows_on_repeat_replay"], 0)
        self.assertEqual(result["unreconciled_known_writes"], 0)

    def test_checksum_failure_preserves_target_and_existing_target_is_refused(self):
        backup = self.directory / "backup.sqlite"
        target = self.directory / "target.sqlite"
        backup.write_bytes(b"original")
        digest = sha256(backup)
        backup.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "checksum"):
            restore(backup, target, digest)
        self.assertFalse(target.exists())
        target.write_bytes(b"existing")
        with self.assertRaises(FileExistsError):
            restore(backup, target, sha256(backup))
        self.assertEqual(target.read_bytes(), b"existing")

    def test_reconciliation_detects_changed_attachment_with_same_row_count(self):
        with closing(connect(self.directory / "source.sqlite")) as source:
            seed(source)
            expected = snapshot(source)
            with source:
                source.execute("UPDATE attachments SET body = ?", (b"changed evidence",))
            actual = snapshot(source)
        self.assertEqual(len(expected["attachments"]), len(actual["attachments"]))
        with self.assertRaisesRegex(ValueError, "attachments"):
            reconcile(expected, actual)

    def test_conflicting_journal_row_leaves_existing_record_unchanged(self):
        with closing(connect(self.directory / "source.sqlite")) as source:
            seed(source)
            replay_incident(source, POST_BACKUP_INCIDENT)
            original = snapshot(source)
            changed = (POST_BACKUP_INCIDENT[0], "Station X", *POST_BACKUP_INCIDENT[2:])
            with self.assertRaisesRegex(ValueError, "conflicts"):
                replay_incident(source, changed)
            self.assertEqual(snapshot(source), original)


if __name__ == "__main__":
    unittest.main()
