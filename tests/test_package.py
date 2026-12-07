import zipfile

import pytest

from arena import package


def test_zip_holds_the_agent_folder_with_description_and_paper(tmp_path):
    paper = tmp_path / "main.pdf"
    paper.write_bytes(b"%PDF-1.5")
    archive = package.build(tmp_path / "dist", paper)
    names = zipfile.ZipFile(archive).namelist()
    assert {n.split("/")[0] for n in names} == {"group187"}
    assert "group187/setup.py" in names
    assert "group187/group187/group187_agent.py" in names
    assert "group187/description.txt" in names
    assert "group187/paper.pdf" in names
    assert not [n for n in names if "__pycache__" in n or "egg-info" in n]
    assert (tmp_path / "dist" / "description.txt").read_text().startswith("Group 187")


def test_missing_paper_stops_the_build(tmp_path):
    with pytest.raises(SystemExit, match=r"absent\.pdf"):
        package.build(tmp_path / "dist", tmp_path / "absent.pdf")
