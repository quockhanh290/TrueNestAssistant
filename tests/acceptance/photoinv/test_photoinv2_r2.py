"""PHOTOINV-2: R2 becomes the main photo store; old local photos are pushed by a script.

Owner decision 5/11 (spec section "Khanh 5/11 (lần 2)"): R2 is turned on with
R2_PHOTOS_ENABLED=1 (start-all sets it). With R2 on, a new photo's web_url is the R2
public URL; the local copy under PHOTO_DIR is still written and kept (fallback, and
never deleted). If R2 fails, the photo falls back to the local /media URL, as today.
Old local photos are pushed by scripts/push_photos_r2.py: dry run by default, writes only
with --apply, backs the database up first, keeps the local file, moves the photo's hash
to its new URL.

Cloudflare and Telegram are faked at urllib.request.urlopen only (pi_harness.FakeNet);
no real token is read (R2_TOKEN_FILE points at a temporary file).

Red on main 0750939: upload_photo_sync stores locally first and uses R2 only when the
local write fails; scripts/push_photos_r2.py does not exist. CONTROL is green on main.
"""
import importlib.util
import io
import os
from contextlib import redirect_stdout
from unittest.mock import patch

from pi_harness import R2_BASE, ROOT_DIR, TEXT_A, PhotoInvCase, config, db  # first: sets sys.path
from media import listing_photos  # noqa: E402
from media import photos  # noqa: E402

SCRIPT = os.path.join(ROOT_DIR, "scripts", "push_photos_r2.py")


class R2Case(PhotoInvCase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self._r2env = patch.dict(os.environ, self.r2_env(self.photo_dir))
        self._r2env.start()
        self._r2flag = patch.object(photos, "R2_ENABLED", True)
        self._r2flag.start()
        # PHOTOFIX2 (Khanh 12/11): R2 retries wait 1 s + 4 s; the harness waits WAIT_S = 4 s.
        # The pause length is not what these tests check, so they run without it.
        self._r2delays = patch.object(photos, "R2_PUT_DELAYS", (0, 0), create=True)
        self._r2delays.start()

    async def asyncTearDown(self):
        self._r2delays.stop()
        self._r2flag.stop()
        self._r2env.stop()
        await super().asyncTearDown()

    def local_files(self):
        return sorted(n for n in os.listdir(self.photo_dir)
                      if n.endswith((".jpg", ".png", ".webp")) and not n.endswith(".thumb.jpg"))

    async def saved_album(self, uid, fids):
        await self.fwd_album(uid, fids, TEXT_A)
        lid = self.confirming_id(uid)
        await self.save(uid, lid)
        self.assertTrue(await self.wait_until(lambda: self.all_have_web_url(lid)),
                        f"photos never stored: {self.entries(lid)}")
        return lid


class TestR2MainStore(R2Case):
    async def test_new_photo_goes_to_r2_and_keeps_a_local_copy(self):
        """Red on main: web_url is /media/... although R2 is on."""
        uid = self.broker(phone="0905123456")
        lid = await self.saved_album(uid, ["r2a", "r2b"])
        urls = self.stored_urls(lid)
        for url in urls:
            self.assertTrue(url.startswith(R2_BASE + "/"), f"not an R2 URL: {urls}")
            key = url[len(R2_BASE) + 1:]
            self.assertIn(key, self.r2_objects, f"R2 never received {key}: {self.r2_calls}")
        self.assertEqual(len(self.local_files()), 2,
                         f"the local copy is kept as a fallback: {os.listdir(self.photo_dir)}")
        self.assertEqual(sorted(self.hash_keys(lid)), sorted(urls))
        for fid in ("r2a", "r2b"):
            self.assertEqual(self.downloads(fid), 1, self.tg_calls)

    async def test_CONTROL_r2_down_falls_back_to_local(self):
        """CONTROL (green on main): R2 failing never loses a photo."""
        self.r2_fail = True
        uid = self.broker(phone="0905123456")
        lid = await self.saved_album(uid, ["fb1"])
        url = self.stored_urls(lid)[0]
        self.assertTrue(url.startswith("/media/"), url)
        self.assertEqual(len(self.local_files()), 1)


def _load_script():
    assert os.path.isfile(SCRIPT), "scripts/push_photos_r2.py does not exist"
    spec = importlib.util.spec_from_file_location("push_photos_r2", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert hasattr(mod, "main"), "push_photos_r2.main(argv) -> int is the agreed entry point"
    return mod


class TestPushOldPhotos(R2Case):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self._backups_before = set(self._all_backups())

    def _all_backups(self):
        folder, base = os.path.split(config.DB_PATH)
        return [n for n in os.listdir(folder) if n.startswith(base) and n != base
                and not n.endswith(("-wal", "-shm", "-journal"))]

    def old_listing(self, uid):
        """One local photo (file + hash), one already on R2, one Telegram-only."""
        name = "e" * 32 + ".jpg"
        from pi_harness import jpeg_bytes
        with open(os.path.join(self.photo_dir, name), "wb") as f:
            f.write(jpeg_bytes("old-local"))
        entries = listing_photos.add_entry([], telegram_file_id="old1", web_url="/media/" + name)
        entries = listing_photos.add_entry(entries, telegram_file_id="old2",
                                           web_url=f"{R2_BASE}/broker/{'f' * 32}.jpg")
        entries = listing_photos.add_entry(entries, telegram_file_id="old3")
        lid = db.create_listing(uid, raw_text="Cho thuê căn hộ " + "z" * 60, photos=entries,
                                parsed={"price_vnd": 9_000_000.0, "district": "Sơn Trà",
                                        "primary_phone": "0905123456"},
                                missing_fields=[], status="submitted")
        db.add_photo_hash(lid, "/media/" + name, "0123456789abcdef", "fedcba9876543210")
        return lid, name

    def run_script(self, *args):
        mod = _load_script()
        out = io.StringIO()
        with redirect_stdout(out):
            code = mod.main(["--db", config.DB_PATH, *args])
        return code, out.getvalue()

    def backups(self):
        """Backup files this test created (the temp folder is shared by the run)."""
        return [n for n in self._all_backups() if n not in self._backups_before]

    async def test_dry_run_by_default_writes_nothing(self):
        """Red on main: the script does not exist."""
        uid = self.broker(phone="0905123456")
        lid, _name = self.old_listing(uid)
        before = self.entries(lid)
        code, out = self.run_script()
        self.assertEqual(code, 0, out)
        self.assertIn("1", out, "the dry run reports how many photos it would push")
        self.assertEqual(self.entries(lid), before)
        self.assertEqual([c for c in self.r2_calls if c[0] == "PUT"], [])
        self.assertEqual(self.backups(), [])

    async def test_apply_pushes_local_photo_backs_up_and_keeps_local(self):
        """Red on main: the script does not exist."""
        uid = self.broker(phone="0905123456")
        lid, name = self.old_listing(uid)
        code, out = self.run_script("--apply")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.backups(), "--apply must back the database up before writing")
        es = self.entries(lid)
        self.assertTrue(es[0]["web_url"].startswith(R2_BASE + "/"), es[0])
        self.assertIn(es[0]["web_url"][len(R2_BASE) + 1:], self.r2_objects)
        self.assertEqual(es[1]["web_url"], f"{R2_BASE}/broker/{'f' * 32}.jpg")
        self.assertIsNone(es[2]["web_url"], "Telegram-only photos are not this script's job")
        self.assertTrue(os.path.isfile(os.path.join(self.photo_dir, name)), "local file kept")
        self.assertIn(es[0]["web_url"], self.hash_keys(lid), "hash moves to the new URL")
        self.assertEqual(self.hash_keys(lid)[es[0]["web_url"]], "0123456789abcdef")
        puts = [k for v, k in self.r2_calls if v == "PUT" and not k.endswith(".thumb.jpg")]
        self.assertEqual(len(puts), 1, self.r2_calls)

    async def test_apply_with_r2_down_changes_nothing(self):
        """Red on main: the script does not exist. R2 failing leaves every URL as it was."""
        uid = self.broker(phone="0905123456")
        lid, name = self.old_listing(uid)
        before = self.entries(lid)
        self.r2_fail = True
        code, out = self.run_script("--apply")
        self.assertNotEqual(code, 0, "a failed push must say so in the exit code")
        self.assertEqual(self.entries(lid), before)
        self.assertTrue(os.path.isfile(os.path.join(self.photo_dir, name)))
