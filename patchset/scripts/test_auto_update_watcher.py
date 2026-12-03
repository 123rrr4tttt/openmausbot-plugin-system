#!/usr/bin/env python3
"""Unit tests for auto-update-watcher.py version detection & anti-repeat invariants."""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT_PATH = Path(__file__).resolve().parent / "auto-update-watcher.py"
SPEC = importlib.util.spec_from_file_location("auto_update_watcher", SCRIPT_PATH)
assert SPEC and SPEC.loader
MOD = importlib.util.module_from_spec(SPEC)
sys.modules["auto_update_watcher"] = MOD
SPEC.loader.exec_module(MOD)


def make_live(version: str = "0.1.181", cdhash: str = "aaa111", official: bool = False):
    return MOD.LiveAppInfo(True, version, cdhash, "" if not official else MOD.OFFICIAL_TEAM_ID, "adhoc", official)


def make_app_cand(
    release_id: str = "v0.1.181-patchset-001-032",
    cdhash: str = "bbb222",
    patches: list[str] | None = None,
    base_version: str = "0.1.181",
    allowed: set[str] | None = None,
):
    return MOD.AppCandidate(
        release_dir=Path(f"/tmp/{release_id}"),
        release_id=release_id,
        base_version=base_version,
        cdhash=cdhash,
        patches=patches or [f"PATCH-{i:03d}" for i in range(1, 33)],
        built_at="2026-11-28T19:41:35.899Z",
        allowed_current_cdhashes=allowed if allowed is not None else {"aaa111"},
        candidate_app_path=Path(f"/tmp/{release_id}/OpenMausBot-candidate.app"),
    )


def make_hot_cand(
    release_id: str = "v0.1.181-hotupdate-032",
    ui_sha: str = "ui_032",
    srv_sha: str = "srv_027",
    patches: list[str] | None = None,
    base_version: str = "0.1.181",
):
    return MOD.HotUpdateCandidate(
        update_dir=Path(f"/tmp/{release_id}"),
        release_id=release_id,
        base_version=base_version,
        patches=patches or [f"PATCH-{i:03d}" for i in range(1, 33)],
        ui_index_sha256=ui_sha,
        server_entry_sha256=srv_sha,
        built_at="2026-11-28T19:43:30.875Z",
    )


class TestVersionGuards(unittest.TestCase):
    def test_app_same_cdhash_is_skipped(self) -> None:
        live = make_live(cdhash="bbb222")
        cand = make_app_cand(cdhash="bbb222")
        dec = MOD.evaluate_app_decision(live, cand, MOD.default_state())
        self.assertEqual(dec.action, "none")
        self.assertEqual(dec.reason, "up-to-date-cdhash")

    def test_app_already_completed_never_reinstalls_even_after_manual_rollback(self) -> None:
        live = make_live(cdhash="aaa111")  # User rolled back from bbb222 to aaa111
        cand = make_app_cand(cdhash="bbb222")
        st = MOD.default_state()
        st["completedAppCdhashes"]["bbb222"] = {
            "releaseId": cand.release_id,
            "baseVersion": "0.1.181",
            "maxPatch": 32,
            "patchCount": 32,
        }
        dec = MOD.evaluate_app_decision(live, cand, st)
        self.assertEqual(dec.action, "none")
        self.assertEqual(dec.reason, "skipped-already-completed")

    def test_app_previous_failure_never_loops(self) -> None:
        live = make_live(cdhash="aaa111")
        cand = make_app_cand(cdhash="bbb222")
        st = MOD.default_state()
        st["failedAppCdhashes"]["bbb222"] = {"releaseId": cand.release_id, "error": "boom"}
        dec = MOD.evaluate_app_decision(live, cand, st)
        self.assertEqual(dec.action, "none")
        self.assertEqual(dec.reason, "skipped-previous-failure")

        # Strictly newer candidate with a new CDHash IS allowed!
        newer = make_app_cand(
            release_id="v0.1.181-patchset-001-033",
            cdhash="ccc333",
            patches=[f"PATCH-{i:03d}" for i in range(1, 34)],
        )
        dec2 = MOD.evaluate_app_decision(live, newer, st)
        self.assertEqual(dec2.action, "apply-app")

    def test_app_older_patchset_cannot_downgrade(self) -> None:
        live = make_live(cdhash="aaa111")
        older = make_app_cand(
            release_id="v0.1.181-patchset-001-028",
            cdhash="old28",
            patches=[f"PATCH-{i:03d}" for i in range(1, 29)],
        )
        st = MOD.default_state()
        st["completedAppCdhashes"]["bbb222"] = {
            "releaseId": "v0.1.181-patchset-001-032",
            "baseVersion": "0.1.181",
            "maxPatch": 32,
            "patchCount": 32,
        }
        dec = MOD.evaluate_app_decision(live, older, st)
        self.assertEqual(dec.action, "none")
        self.assertEqual(dec.reason, "skipped-no-downgrade")

    def test_app_base_version_mismatch_protects_upstream_upgrade(self) -> None:
        live = make_live(version="0.1.182", cdhash="official182", official=True)
        cand = make_app_cand(base_version="0.1.181", cdhash="bbb222")
        dec = MOD.evaluate_app_decision(live, cand, MOD.default_state())
        self.assertEqual(dec.action, "none")
        self.assertEqual(dec.reason, "skipped-base-version-mismatch")

    def test_app_baseline_not_allowed_prevents_needless_quit(self) -> None:
        live = make_live(cdhash="unknown999", official=False)
        cand = make_app_cand(cdhash="bbb222", allowed={"aaa111"})
        dec = MOD.evaluate_app_decision(live, cand, MOD.default_state())
        self.assertEqual(dec.action, "none")
        self.assertEqual(dec.reason, "skipped-baseline-not-allowed")

    def test_hotupdate_ui_only_same_server_sha_does_not_restart_server(self) -> None:
        live = make_live()
        cand = make_hot_cand(release_id="v0.1.181-hotupdate-032", ui_sha="ui_032", srv_sha="srv_027")
        active = {
            "releaseId": "v0.1.181-hotupdate-032",
            "baseVersion": "0.1.181",
            "patches": [f"PATCH-{i:03d}" for i in range(1, 33)],
            "uiIndexSha256": "ui_032",
            "serverEntrySha256": "srv_027",
        }
        # Note: reload-status still says runningReleaseId=027, but server SHA matches!
        reload_status = {
            "runningReleaseId": "v0.1.181-hotupdate-027",
            "runningServerEntrySha256": "srv_027",
        }
        dec = MOD.evaluate_hotupdate_decision(live, cand, active, reload_status, MOD.default_state())
        self.assertEqual(dec.action, "none")
        self.assertEqual(dec.reason, "up-to-date-hotupdate")

    def test_hotupdate_new_ui_only_triggers_zero_restart_apply(self) -> None:
        live = make_live()
        cand = make_hot_cand(
            release_id="v0.1.181-hotupdate-033",
            ui_sha="ui_033",
            srv_sha="srv_027",
            patches=[f"PATCH-{i:03d}" for i in range(1, 34)],
        )
        active = {
            "releaseId": "v0.1.181-hotupdate-032",
            "baseVersion": "0.1.181",
            "patches": [f"PATCH-{i:03d}" for i in range(1, 33)],
            "uiIndexSha256": "ui_032",
            "serverEntrySha256": "srv_027",
        }
        reload_status = {"runningServerEntrySha256": "srv_027"}
        dec = MOD.evaluate_hotupdate_decision(live, cand, active, reload_status, MOD.default_state())
        self.assertEqual(dec.action, "apply-hotupdate-ui")

    def test_hotupdate_new_server_sha_triggers_drain_reload(self) -> None:
        live = make_live()
        cand = make_hot_cand(
            release_id="v0.1.181-hotupdate-033",
            ui_sha="ui_033",
            srv_sha="srv_033",
            patches=[f"PATCH-{i:03d}" for i in range(1, 34)],
        )
        active = {
            "releaseId": "v0.1.181-hotupdate-032",
            "baseVersion": "0.1.181",
            "patches": [f"PATCH-{i:03d}" for i in range(1, 33)],
            "uiIndexSha256": "ui_032",
            "serverEntrySha256": "srv_027",
        }
        reload_status = {"runningServerEntrySha256": "srv_027"}
        dec = MOD.evaluate_hotupdate_decision(live, cand, active, reload_status, MOD.default_state())
        self.assertEqual(dec.action, "apply-hotupdate-server")

    def test_hotupdate_respects_manual_rollback_via_completed_ledger(self) -> None:
        live = make_live()
        cand = make_hot_cand(release_id="v0.1.181-hotupdate-032", ui_sha="ui_032", srv_sha="srv_027")
        active = {
            "releaseId": "v0.1.181-hotupdate-030",
            "baseVersion": "0.1.181",
            "patches": [f"PATCH-{i:03d}" for i in range(1, 31)],
            "uiIndexSha256": "ui_030",
            "serverEntrySha256": "srv_027",
        }
        st = MOD.default_state()
        fp = MOD.hotupdate_fingerprint("v0.1.181-hotupdate-032", "ui_032", "srv_027")
        st["completedHotUpdates"][fp] = {"releaseId": "v0.1.181-hotupdate-032"}
        dec = MOD.evaluate_hotupdate_decision(live, cand, active, None, st)
        self.assertEqual(dec.action, "none")
        self.assertEqual(dec.reason, "skipped-already-completed")

    def test_paused_blocks_all_updates_unless_forced(self) -> None:
        live = make_live(cdhash="aaa111")
        cand = make_app_cand(cdhash="bbb222")
        st = MOD.default_state()
        st["paused"] = True
        dec = MOD.evaluate_app_decision(live, cand, st)
        self.assertEqual(dec.action, "none")
        self.assertEqual(dec.reason, "paused")
        dec_forced = MOD.evaluate_app_decision(live, cand, st, force=True)
        self.assertEqual(dec_forced.action, "apply-app")

    def test_discovery_picks_highest_patch_rank_ignoring_other_base_versions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for rel, ver, max_p, cdh in [
                ("v0.1.181-patchset-001-008", "v0.1.181", 8, "h008"),
                ("v0.1.181-patchset-001-032", "v0.1.181", 32, "h032"),
                ("v0.1.182-patchset-001-099", "v0.1.182", 99, "h099"),
            ]:
                d = root / rel
                app_dir = d / "OpenMausBot-candidate.app"
                app_dir.mkdir(parents=True)
                MOD.atomic_write_json(
                    d / "verified-candidate.json",
                    {
                        "releaseId": rel,
                        "baseVersion": ver,
                        "cdhash": cdh,
                        "patches": [f"PATCH-{i:03d}" for i in range(1, max_p + 1)],
                        "candidateAppPath": str(app_dir),
                        "allowedCurrentCdhashes": ["aaa111"],
                        "builtAt": "2026-11-28T19:41:35.899Z",
                    },
                )
            best = MOD.discover_latest_app_candidate(root, "0.1.181")
            self.assertIsNotNone(best)
            assert best is not None
            self.assertEqual(best.release_id, "v0.1.181-patchset-001-032")


class TestRemotePublishHook(unittest.TestCase):
    def _setup_patches_root(self, tmp: str) -> tuple[Path, Path, Path]:
        patches_root = Path(tmp) / "patches"
        (patches_root / "scripts").mkdir(parents=True)
        publish_script = patches_root / "scripts" / "publish-remote.sh"
        publish_script.write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8")
        state_path = Path(tmp) / "state.json"
        log_path = Path(tmp) / "watcher.log"
        return patches_root, state_path, log_path

    def test_first_success_triggers_publish_and_records_dedup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            patches_root, state_path, log_path = self._setup_patches_root(tmp)
            cand = make_hot_cand(release_id="v0.1.181-hotupdate-053", ui_sha="ui_053", srv_sha="srv_053")
            fp = MOD.hotupdate_fingerprint(cand.release_id, cand.ui_index_sha256, cand.server_entry_sha256)
            st = MOD.default_state()
            fake_proc = subprocess.CompletedProcess(args=[], returncode=0, stdout="ok", stderr="")
            with mock.patch.dict(os.environ, {"OMB_REMOTE_PUBLISH_ENABLED": "1"}), mock.patch.object(
                MOD.subprocess, "run", return_value=fake_proc
            ) as run_mock:
                ok = MOD.maybe_publish_remote(patches_root, cand, fp, st, state_path, log_path)
            self.assertTrue(ok)
            self.assertEqual(run_mock.call_count, 1)
            self.assertIn(fp, st["publishedRemoteReleases"])
            self.assertIsNone(st["lastRemotePublishError"])

    def test_repeat_cycle_skips_idempotently(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            patches_root, state_path, log_path = self._setup_patches_root(tmp)
            cand = make_hot_cand(release_id="v0.1.181-hotupdate-053", ui_sha="ui_053", srv_sha="srv_053")
            fp = MOD.hotupdate_fingerprint(cand.release_id, cand.ui_index_sha256, cand.server_entry_sha256)
            st = MOD.default_state()
            st["publishedRemoteReleases"][fp] = {"releaseId": cand.release_id}
            with mock.patch.dict(os.environ, {"OMB_REMOTE_PUBLISH_ENABLED": "1"}), mock.patch.object(
                MOD.subprocess, "run"
            ) as run_mock:
                ok = MOD.maybe_publish_remote(patches_root, cand, fp, st, state_path, log_path)
            self.assertFalse(ok)
            run_mock.assert_not_called()

    def test_remote_failure_and_timeout_isolated_from_local_success(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            patches_root, state_path, log_path = self._setup_patches_root(tmp)
            cand = make_hot_cand(release_id="v0.1.181-hotupdate-053", ui_sha="ui_053", srv_sha="srv_053")
            fp = MOD.hotupdate_fingerprint(cand.release_id, cand.ui_index_sha256, cand.server_entry_sha256)
            st = MOD.default_state()
            fail_proc = subprocess.CompletedProcess(args=[], returncode=1, stdout="", stderr="network unreachable")
            with mock.patch.dict(os.environ, {"OMB_REMOTE_PUBLISH_ENABLED": "1"}), mock.patch.object(
                MOD.subprocess, "run", return_value=fail_proc
            ):
                ok = MOD.maybe_publish_remote(patches_root, cand, fp, st, state_path, log_path)
            self.assertFalse(ok)
            self.assertNotIn(fp, st["publishedRemoteReleases"])
            self.assertIsNotNone(st["lastRemotePublishError"])
            self.assertIn("network unreachable", st["lastRemotePublishError"]["error"])

            with mock.patch.dict(os.environ, {"OMB_REMOTE_PUBLISH_ENABLED": "1"}), mock.patch.object(
                MOD.subprocess, "run", side_effect=subprocess.TimeoutExpired(cmd="publish-remote.sh", timeout=120)
            ):
                ok_timeout = MOD.maybe_publish_remote(patches_root, cand, fp, st, state_path, log_path)
            self.assertFalse(ok_timeout)
            self.assertNotIn(fp, st["publishedRemoteReleases"])
            self.assertIn("timeout", st["lastRemotePublishError"]["error"])

    def test_disabled_via_env_var(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            patches_root, state_path, log_path = self._setup_patches_root(tmp)
            cand = make_hot_cand(release_id="v0.1.181-hotupdate-053", ui_sha="ui_053", srv_sha="srv_053")
            fp = MOD.hotupdate_fingerprint(cand.release_id, cand.ui_index_sha256, cand.server_entry_sha256)
            st = MOD.default_state()
            with mock.patch.dict(os.environ, {"OMB_REMOTE_PUBLISH_ENABLED": "0"}), mock.patch.object(
                MOD.subprocess, "run"
            ) as run_mock:
                ok = MOD.maybe_publish_remote(patches_root, cand, fp, st, state_path, log_path)
            self.assertFalse(ok)
            run_mock.assert_not_called()

    def test_load_state_backfills_published_remote_releases(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            state_path = Path(tmp) / "auto-update-state.json"
            MOD.atomic_write_json(state_path, {"schemaVersion": 1, "paused": False})
            st = MOD.load_state(state_path)
            self.assertEqual(st["publishedRemoteReleases"], {})
            self.assertIsNone(st["lastRemotePublishError"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
