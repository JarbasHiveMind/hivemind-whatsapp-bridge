"""The release workflow reads and writes the block between the two markers."""
import re
from pathlib import Path

VERSION_FILE = Path(__file__).parents[1] / "hivemind_whatsapp_bridge" / "version.py"


def test_the_version_is_the_one_in_the_release_block():
    source = VERSION_FILE.read_text()
    blocks = re.findall(r"^# START_VERSION_BLOCK\n(.*?)^# END_VERSION_BLOCK\n", source, re.M | re.S)
    assert len(blocks) == 1
    major, minor, build, alpha = re.findall(r"= (\d+)$", blocks[0], re.M)
    namespace = {}
    exec(source, namespace)
    expected = f"{major}.{minor}.{build}" + (f"a{alpha}" if alpha != "0" else "")
    assert namespace["__version__"] == expected
