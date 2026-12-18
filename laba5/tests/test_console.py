import os
from pathlib import Path
import subprocess
import sys

import labs


def run_game(directory, answers):
    env = dict(os.environ, PYTHONPATH=str(Path(labs.__file__).parent.parent))
    result = subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "labs.lab3.main"],
        cwd=directory,
        env=env,
        input=answers,
        capture_output=True,
        encoding="utf-8",
        timeout=10,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_create_and_load_hero_after_restart(tmp_path):
    created = run_game(tmp_path, "1\nАртур\n0\n")
    assert "Артур разбивает лагерь" in created

    loaded = run_game(tmp_path, "1\n0\n")
    assert "1 - Артур, Воин 1 ур." in loaded
    assert "Артур разбивает лагерь" in loaded
