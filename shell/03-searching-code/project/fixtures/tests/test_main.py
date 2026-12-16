from src.main import parse_config


def test_parse_config(tmp_path):
    path = tmp_path / "c.txt"
    path.write_text("a=1")
    assert parse_config(str(path)) == "a=1"
