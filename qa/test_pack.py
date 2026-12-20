"""Reject accidental additions and regressions without ever modifying the originals."""

import re
import shutil
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from check import SITE
from pack import BASENAME, make_package


class PackagingTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.site = self.root / "site"
        shutil.copytree(SITE, self.site)
        self.output = self.root / "output"

    def refuse(self, message):
        with redirect_stdout(StringIO()), self.assertRaisesRegex(ValueError, message):
            make_package(self.site, self.output)
        self.assertFalse(self.output.exists())

    def test_unexpected_paths(self):
        for name in [".env", "play.sqlite", "save.json", "cli.log", ".DS_Store"]:
            with self.subTest(name=name):
                path = self.site / name
                path.write_bytes(b"dummy")
                self.refuse("Unexpected or missing")
                path.unlink()
        for name in ["node_modules", ".wrangler", "dist", ".git", "__pycache__"]:
            with self.subTest(name=name):
                (self.site / name).mkdir()
                self.refuse("Unexpected or missing")
                (self.site / name).rmdir()

    def test_missing_input(self):
        (self.site / "tabletop.pdf").unlink()
        self.refuse("Unexpected or missing")

    def test_link_inside_site(self):
        local = self.site / "index.html"
        outside = self.root / "external"
        local.rename(outside)
        local.symlink_to(outside)
        self.refuse("Not a plain file")

    def test_linked_site(self):
        self.site.rename(self.root / "original")
        self.site.symlink_to(self.root / "original", target_is_directory=True)
        self.refuse("Refusing linked source")

    def test_private_data_in_allowed_file(self):
        path = self.site / "README.txt"
        contents = path.read_bytes()
        for sample in [
            b"prerenderSecret",
            b"API_KEY=example",
            b"/Users/example/",
            b"SQLite format 3",
            b"reader" + b"@" + b"example.invalid",
        ]:
            with self.subTest(sample=sample):
                path.write_bytes(contents + sample)
                self.refuse("Possible sensitive data")

    def edit(self, original, changed):
        path = self.site / "index.html"
        initial = path.read_text(encoding="utf-8")
        self.assertIn(original, initial)
        path.write_text(initial.replace(original, changed, 1), encoding="utf-8")

    def test_contact_boundary(self):
        for name in ("NOTICE.txt", "README.txt", "index.html"):
            path = self.site / name
            original = path.read_bytes()
            line = next(x for x in original.splitlines() if b"@" in x and not x.startswith(b"@"))
            addresses = re.findall(rb"[a-z0-9]+@[a-z]+[.][a-z]+", original)
            self.assertEqual(len(addresses), 2)
            for changed in (
                original + line,
                original.replace(line, b"") + line,
                original + b"extra" + b"@" + b"example.invalid",
                original.replace(addresses[0], addresses[1]),
                *(original + address for address in addresses),
                *(original.replace(address, b"x"+address) for address in addresses),
            ):
                with self.subTest(file=name):
                    path.write_bytes(changed)
                    self.refuse("Review any change|Possible sensitive data")
                    path.write_bytes(original)

    def test_rule_drift(self):
        self.edit("不设中途改胜利条件的机制", "可以中途改胜利条件")
        self.refuse("HTML differs from official")

    def test_example_drift(self):
        self.edit("储备有 37 币", "储备有 39 币")
        self.refuse("Check the example")

    def test_script(self):
        self.edit("</body>", "<script></script></body>")
        self.refuse("Unexpected active")

    def test_wrong_pdf(self):
        shutil.copyfile(self.site / "guide.pdf", self.site / "tabletop.pdf")
        self.refuse("PDF pages")

    def test_offline_notice_missing(self):
        (self.site / "NOTICE.txt").unlink()
        self.refuse("Unexpected or missing")

    def test_notice_changed(self):
        (self.site / "NOTICE.txt").write_text("MIT", encoding="utf-8")
        self.refuse("Review any change")

    def test_missing_print_setting(self):
        self.edit("实际大小（100%）", "缩放")
        self.refuse("Print hint")

    def test_misdirected_pdf(self):
        self.edit('href="guide.pdf"', 'href="other.pdf"')
        self.refuse("Unexpected player link")

    def test_missing_anchor(self):
        self.edit('href="#setup"', 'href="#wrong"')
        self.refuse("Broken anchor")

    def test_repeatable_and_no_overwrite(self):
        with redirect_stdout(StringIO()):
            make_package(self.site, self.output)
            name = BASENAME + ".zip"
            make_package(self.site, self.root / "second")
            path = self.output / name
            self.assertEqual(
                path.read_bytes(), (self.root / "second" / name).read_bytes()
            )
            path.write_bytes(b"previous build")
            with self.assertRaisesRegex(ValueError, "new directory"):
                make_package(self.site, self.output)
            self.assertEqual(path.read_bytes(), b"previous build")


if __name__ == "__main__":
    unittest.main()
