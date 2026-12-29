import pytest
from samples import FIELDS, LINE, fields_of

from loglens.backend import resolve
from loglens.generator import generate_lines


@pytest.fixture
def reader_type(implementation):
    return implementation("LogReader")


def test_reads_valid_entries_and_counts_the_rest(reader_type, tmp_path):
    path = tmp_path / "access.log"
    path.write_bytes(f"{LINE}\nbad\n{LINE}\r\n\n{LINE}".encode())
    reader = reader_type(path)
    assert [fields_of(entry) for entry in reader] == [FIELDS] * 3
    assert reader.rejected == 2


def test_is_lazy_and_stays_exhausted(reader_type, tmp_path):
    path = tmp_path / "access.log"
    path.write_text(f"{LINE}\nbad\n", encoding="utf-8")
    reader = reader_type(str(path))
    assert iter(reader) is reader
    assert reader.rejected == 0
    next(reader)
    assert reader.rejected == 0
    for _ in range(2):
        with pytest.raises(StopIteration):
            next(reader)
    assert reader.rejected == 1


def test_invalid_utf8_is_replaced(reader_type, tmp_path):
    path = tmp_path / "access.log"
    path.write_bytes(LINE.encode().replace("É".encode(), b"\xff"))
    assert next(reader_type(path)).message == "\ufffdchec du service"


def test_missing_file(reader_type, tmp_path):
    with pytest.raises(FileNotFoundError):
        reader_type(tmp_path / "missing.log")


def test_matches_reference(reader_type, tmp_path):
    path = tmp_path / "access.log"
    path.write_text("\n".join(generate_lines(1000, seed=6)), encoding="utf-8")
    reader, reference = reader_type(path), resolve("LogReader", "python")(path)
    assert [fields_of(entry) for entry in reader] == [fields_of(entry) for entry in reference]
    assert reader.rejected == reference.rejected
