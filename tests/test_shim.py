"""End-to-end test of the tmux shim against the running herdr session.

Run inside a herdr pane: python3 -m unittest discover tests
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

SHIM = Path(__file__).resolve().parent.parent / "shim" / "tmux"


def herdr(*args: str) -> dict:
    completed = subprocess.run(["herdr", *args], check=True, stdout=subprocess.PIPE, text=True)
    return json.loads(completed.stdout)["result"]


class ShimTest(unittest.TestCase):
    def setUp(self) -> None:
        workspace = os.environ["HERDR_WORKSPACE_ID"]
        created = herdr("tab", "create", "--workspace", workspace, "--label", "shim test", "--no-focus")
        self.lead = created["root_pane"]["pane_id"]
        self.addCleanup(herdr, "tab", "close", created["tab"]["tab_id"])
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.state = Path(directory.name)
        (self.state / "state.json").write_text(json.dumps({"%0": created["root_pane"]["terminal_id"]}))

    def tmux(self, *args: str) -> subprocess.CompletedProcess[str]:
        env = {**os.environ, "HERDR_TEAMMATES_STATE": str(self.state)}
        command = [str(SHIM), "-S", "/unused.sock", *args]
        return subprocess.run(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def spawn(self, target: str, *placement: str) -> str:
        split = self.tmux("split-window", "-d", "-t", target, *placement, "-P", "-F", "#{pane_id}", "--", "cat")
        self.assertEqual(split.returncode, 0, split.stderr)
        return split.stdout.strip()

    def herdr_pane(self, mate: str) -> str:
        terminal = json.loads((self.state / "state.json").read_text())[mate]
        return next(pane["pane_id"] for pane in herdr("pane", "list")["panes"] if pane["terminal_id"] == terminal)

    def panes(self) -> list[str]:
        return self.tmux("list-panes", "-t", "@0", "-F", "#{pane_id}").stdout.split()

    def teammate_heights(self) -> list[int]:
        layout = herdr("pane", "layout", "--pane", self.lead)["layout"]
        return [pane["rect"]["height"] for pane in layout["panes"] if pane["pane_id"] != self.lead]

    def wait_for_panes(self, expected: list[str]) -> None:
        deadline = time.monotonic() + 20
        while self.panes() != expected:
            self.assertLess(time.monotonic(), deadline, f"panes are {self.panes()}, expected {expected}")
            time.sleep(0.2)

    def assert_even(self) -> None:
        heights = self.teammate_heights()
        self.assertLessEqual(max(heights) - min(heights), 2, heights)

    def test_team_lifecycle(self) -> None:
        first = self.spawn("%0", "-h", "-l", "70%")
        mates = [first, self.spawn(first, "-v"), self.spawn(first, "-h"), self.spawn(first, "-v")]
        self.assertEqual(self.panes(), ["%0", *mates])
        self.assert_even()

        self.assertEqual(self.tmux("respawn-pane", "-k", "-t", mates[1], "--", "true").returncode, 0)
        self.wait_for_panes(["%0", mates[0], mates[2], mates[3]])

        self.assertEqual(self.tmux("kill-pane", "-t", mates[2]).returncode, 0)
        self.assertEqual(self.panes(), ["%0", mates[0], mates[3]])
        self.assert_even()

    def test_failed_teammate_stays_open(self) -> None:
        mate = self.spawn("%0", "-h", "-l", "70%")
        self.tmux("respawn-pane", "-k", "-t", mate, "--", "exit 3")
        pane = self.herdr_pane(mate)
        waited = ["herdr", "pane", "wait-output", pane, "--match", "exited with status 3", "--timeout", "20000"]
        subprocess.run(waited, check=True, stdout=subprocess.DEVNULL)
        self.assertEqual(self.panes(), ["%0", mate])

    def test_moved_teammates_stay_tracked(self) -> None:
        first = self.spawn("%0", "-h", "-l", "70%")
        second = self.spawn(first, "-v")
        herdr("pane", "move", self.herdr_pane(first), "--new-tab", "--no-focus")
        herdr("pane", "move", self.herdr_pane(second), "--new-workspace", "--no-focus")
        third = self.spawn(second, "-v")
        self.assertEqual(self.panes(), ["%0", first, second, third])
        self.assertEqual(len(self.teammate_heights()), 1)
        for mate in (first, second, third):
            killed = self.tmux("kill-pane", "-t", mate)
            self.assertEqual(killed.returncode, 0, killed.stderr)
        self.assertEqual(self.panes(), ["%0"])

    def test_unsupported_command_fails_loudly(self) -> None:
        result = self.tmux("new-window")
        self.assertEqual(result.returncode, 1)
        self.assertIn("unsupported tmux command", result.stderr)


if __name__ == "__main__":
    unittest.main()
