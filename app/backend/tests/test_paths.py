import pytest

from wyc_music_streaming.paths import (
    UnsafePath,
    safe_resolve,
    sanitize_name,
    track_filename,
    unique_path,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Numb", "Numb"),
        ('AC/DC: "Back" <In> Black?', "ACDC_Back_In_Black"),
        ("  spaced  ", "spaced"),
        ("Linkin Park", "Linkin_Park"),
        ("a  \t b", "a_b"),
        ("เพลง ไทย", "เพลง_ไทย"),
        ("x" * 119 + " y", "x" * 119),
        ("..", "Unknown"),
        ("", "Unknown"),
        ("a\x00b\nc", "abc"),
        ("x" * 200, "x" * 120),
        ("เพลงไทย", "เพลงไทย"),
        # NTFS/Windows: no trailing dot or space, even after truncation
        ("x" * 119 + ".y", "x" * 119),
        ("x" * 118 + ". y", "x" * 118),
        ("Mr. Brightside.", "Mr._Brightside"),
        ("...leading dots", "leading_dots"),
        # NTFS/Windows: reserved device names get a "_" prefix, in any case
        ("CON", "_CON"),
        ("nul", "_nul"),
        ("Aux.mp3", "_Aux.mp3"),
        ("com1", "_com1"),
        ("LPT9", "_LPT9"),
        ("COM¹", "_COM¹"),
        ("CON ", "_CON"),
        ("CON." + "x" * 200, "_CON." + "x" * 115),
        ("CON." + "x" * 114 + ".y", "_CON." + "x" * 114),
        # look-alikes that are not reserved stay unchanged
        ("CON .x", "CON_.x"),
        ("CON" + "x" * 200, "CON" + "x" * 117),
        ("CONSOLE", "CONSOLE"),
        ("COM0", "COM0"),
        ("COM10", "COM10"),
        ("Nulla", "Nulla"),
        ("A CON", "A_CON"),
    ],
)
def test_sanitize_name(raw, expected):
    assert sanitize_name(raw) == expected


@pytest.mark.parametrize("raw", ["CON", "x" * 300, "CON." + "x" * 300, "a. " * 80, "เพลง " * 60])
def test_sanitize_name_ntfs_invariants(raw):
    name = sanitize_name(raw)
    assert 0 < len(name) <= 120
    assert not name.endswith((".", " "))
    assert name.split(".", 1)[0].upper() not in {"CON", "PRN", "AUX", "NUL"}


def test_track_filename_reserved_title():
    assert track_filename("Con", "m4a") == "_Con.m4a"
    assert track_filename("Con", "m4a", 3) == "03__Con.m4a"  # title is sanitized first


def test_sanitize_name_custom_fallback():
    assert sanitize_name("???", fallback="Singles") == "Singles"


def test_safe_resolve_inside(tmp_path):
    root = tmp_path / "music"
    (root / "A").mkdir(parents=True)
    assert safe_resolve(root, "A/x.m4a") == (root / "A" / "x.m4a").resolve()


@pytest.mark.parametrize("rel", ["../etc/passwd", "A/../../x.m4a", "/etc/passwd", "", "."])
def test_safe_resolve_rejects_escape(tmp_path, rel):
    root = tmp_path / "music"
    root.mkdir()
    with pytest.raises(UnsafePath):
        safe_resolve(root, rel)


def test_safe_resolve_rejects_symlink_escape(tmp_path):
    root = tmp_path / "music"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (root / "link").symlink_to(outside)
    with pytest.raises(UnsafePath):
        safe_resolve(root, "link/x.m4a")


def test_unique_path(tmp_path):
    p = tmp_path / "a.m4a"
    assert unique_path(p) == p
    p.touch()
    assert unique_path(p) == tmp_path / "a_(2).m4a"
    (tmp_path / "a_(2).m4a").touch()
    assert unique_path(p) == tmp_path / "a_(3).m4a"


def test_track_filename():
    assert track_filename("Numb", "m4a") == "Numb.m4a"
    assert track_filename("Faint", "m4a", 7) == "07_Faint.m4a"
    assert track_filename("Smooth Operator", "opus") == "Smooth_Operator.opus"
    assert track_filename("a/b", "opus") == "ab.opus"
