"""Create one local, reproducible ZIP from the five verified player files."""

import argparse
import re
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from check import SITE, require, verify

BASENAME = "CritterQuest-V7.1-tabletop"
FILES = ("README.txt", "index.html", "guide.pdf", "tabletop.pdf", "NOTICE.txt")
FORBIDDEN = re.compile(
    rb"(?i)(?:-----BEGIN [A-Z ]*PRIVATE KEY|\bsk-[A-Za-z0-9_-]{16,}|"
    rb"\b(?:ghp_|github_pat_|AKIA|AIza)[A-Za-z0-9_]{14,}|authorization:\s*bearer|"
    rb"prerenderSecret|[a-z0-9_]*(?:api[_-]?key|access_token|secret_key)\s*[:=]|"
    rb"/Users/|/private/tmp/|file://|SQLite format 3|\.wrangler/state|"
    rb"\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b)"
)


def privacy_scan_input(name, data):
    """Exclude only an exact approved contact block inside its licensing section."""
    if name.endswith(".pdf"):
        return data
    lines = data.decode("utf-8-sig").splitlines()
    count = 3
    expected = "f417441b35ece409e5ecda9948e4f119e34abc06baf3893cecdb2e2b63f57672"
    if name == "NOTICE.txt":
        start = 0
    elif name == "README.txt":
        require(lines.count("版本及署名") == 1, "Review any change to licensing section")
        start = lines.index("版本及署名") + 1
    elif name == "index.html":
        marker = '<section id="credits" aria-label="版本和署名">'
        require(lines.count(marker) == 1, "Review any change to credits")
        start = lines.index(marker) + 3
        count = 1
        expected = "de6807e89094adecf4123d4f933c96b99875a170d8010e7d6439ef377c378f53"
    else:
        return data
    block = "\n".join(lines[start:start+count]).encode()
    require(sha256(block).hexdigest() == expected and data.count(block) == 1,
            "Review any change to authorized contacts in " + name)
    rest = data.replace(block, b"", 1)
    # The existing stylesheet uses only @media and @page.
    text = rest if name != "index.html" else re.sub(rb"(?m)^@(media |page\{)", b"", rest)
    require(b"@" not in text, "Possible sensitive data in " + name)
    return rest


def read_entries(src):
    require(not src.is_symlink(), "Refusing linked source")
    require(
        {p.name for p in src.iterdir()} == set(FILES),
        "Unexpected or missing player file",
    )
    files = {}
    for name in FILES:
        p = src / name
        require(p.is_file() and not p.is_symlink(), "Not a plain file: " + name)
        data = p.read_bytes()
        require(not FORBIDDEN.search(privacy_scan_input(name, data)), "Possible sensitive data in " + name)
        if not name.endswith(".pdf"):
            data.decode("utf-8")
            require(
                b"\0" not in data
                and b"data:" not in data.replace(b"font-src data:;", b""),
                "Unexpected embedded data",
            )
        files[name] = data
    return files


def make_package(src, dest):
    files = read_entries(src)
    buffer = BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_DEFLATED) as z:
        for name, data in files.items():
            info = ZipInfo(f"{BASENAME}/{name}", date_time=(2026, 12, 20, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    payload = buffer.getvalue()
    with TemporaryDirectory() as temp, ZipFile(BytesIO(payload)) as z:
        require(
            z.testzip() is None and z.namelist() == [f"{BASENAME}/{n}" for n in FILES],
            "Archive failed integrity or manifest check",
        )
        z.extractall(temp)
        extracted = Path(temp) / BASENAME
        require(read_entries(extracted) == files, "Bytes changed during packaging")
        verify(extracted)
    dest.mkdir(parents=True, exist_ok=True)
    path = dest / (BASENAME + ".zip")
    digest = sha256(payload).hexdigest()
    sums = f"{digest}  {path.name}\n".encode()
    checksum = dest / (path.name + ".sha256")
    for item, output in ((path, payload), (checksum, sums)):
        if item.exists() or item.is_symlink():
            require(
                not item.is_symlink() and item.read_bytes() == output,
                "Use a new directory for a different build",
            )
    for item, output in ((path, payload), (checksum, sums)):
        if not item.exists():
            with item.open("xb") as fh:
                fh.write(output)
    print(sums.decode().strip())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--site", type=Path, default=SITE)
    args = parser.parse_args()
    make_package(args.site, args.output)
