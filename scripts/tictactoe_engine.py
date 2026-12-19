#!/usr/bin/env python3
"""
Interactive Playable Tic-Tac-Toe Engine for GitHub Profile README.
Visitors click any empty square -> opens a GitHub Issue (`ttt:move:R:C` or `ttt:reset`)
-> GitHub Actions runs this script, executes the move + Saif-Bot's Minimax reply,
updates README.md, and writes a response comment for the issue.
"""

from __future__ import annotations

import json
import os
import re
import urllib.parse
from pathlib import Path

REPO = os.environ.get("GITHUB_REPOSITORY", "saifarhan54-prog/saifarhan54-prog")
ISSUE_TITLE = os.environ.get("ISSUE_TITLE", "").strip()
ISSUE_AUTHOR = os.environ.get("ISSUE_AUTHOR", "visitor").strip()

STATE_PATH = Path("data/tictactoe.json")
COMMENT_PATH = Path("data/last_comment.txt")
README_PATH = Path("README.md")

WIN_LINES = [
    (0, 1, 2), (3, 4, 5), (6, 7, 8),
    (0, 3, 6), (1, 4, 7), (2, 5, 8),
    (0, 4, 8), (2, 4, 6),
]


def check_winner(board: list[str]) -> str | None:
    for a, b, c in WIN_LINES:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    if all(cell != "" for cell in board):
        return "DRAW"
    return None


def minimax(board: list[str], is_maximizing: bool, depth: int) -> int:
    winner = check_winner(board)
    if winner == "O":
        return 10 - depth
    if winner == "X":
        return depth - 10
    if winner == "DRAW":
        return 0

    if is_maximizing:
        best = -999
        for i in range(9):
            if board[i] == "":
                board[i] = "O"
                best = max(best, minimax(board, False, depth + 1))
                board[i] = ""
        return best
    else:
        best = 999
        for i in range(9):
            if board[i] == "":
                board[i] = "X"
                best = min(best, minimax(board, True, depth + 1))
                board[i] = ""
        return best


def choose_bot_move(board: list[str]) -> int | None:
    empty = [i for i, c in enumerate(board) if c == ""]
    if not empty:
        return None
    best_score = -999
    best_move = empty[0]
    for i in empty:
        board[i] = "O"
        score = minimax(board, False, 0)
        board[i] = ""
        if score > best_score:
            best_score = score
            best_move = i
    return best_move


def issue_link(title: str, body: str) -> str:
    params = urllib.parse.urlencode({"title": title, "body": body})
    return f"https://github.com/{REPO}/issues/new?{params}"


def render_markdown(state: dict) -> str:
    board = state["board"]
    status = state["status"]
    stats = state["stats"]

    rows_md = []
    for r in range(3):
        cols = []
        for c in range(3):
            cell = board[r * 3 + c]
            if cell == "X":
                cols.append("❌")
            elif cell == "O":
                cols.append("⭕")
            elif status == "playing":
                url = issue_link(
                    f"ttt:move:{r}:{c}",
                    f"Just click **Submit new issue** to place ❌ at Row {r + 1}, Column {c + 1}!",
                )
                cols.append(f"[⬜]({url})")
            else:
                cols.append("⬛")
        rows_md.append("| " + " | ".join(cols) + " |")

    reset_url = issue_link("ttt:reset", "Just click **Submit new issue** to start a fresh Tic-Tac-Toe board!")
    board_table = "\n".join(
        [
            "| Col 1 | Col 2 | Col 3 |",
            "|:---:|:---:|:---:|",
            *rows_md,
        ]
    )

    players_str = (
        ", ".join(f"[@{p}](https://github.com/{p})" for p in state.get("recent_players", [])[:6])
        or "_Be the first challenger!_"
    )

    action_line = (
        f"**Game Over!** 👉 [**Start a New Game**]({reset_url})"
        if status != "playing"
        else f"Click any **⬜** square to play as **❌** against **Saif-Bot (⭕)** — or [**Reset Board**]({reset_url})"
    )

    return "\n".join(
        [
            '<div align="center">',
            "",
            board_table,
            "",
            f"> **Status:** {state['last_move']}",
            f"> {action_line}",
            "",
            f"`Challengers Won: {stats['visitors_won']}` • `Saif-Bot Won: {stats['bot_won']}` • `Draws: {stats['draws']}`",
            "",
            f"<sub>Recent Challengers: {players_str}</sub>",
            "",
            "</div>",
        ]
    )


def update_readme(md_block: str) -> None:
    readme = README_PATH.read_text(encoding="utf-8")
    pattern = re.compile(r"(<!-- TICTACTOE-START -->)(.*?)(<!-- TICTACTOE-END -->)", re.DOTALL)
    updated = pattern.sub(lambda m: f"{m.group(1)}\n{md_block}\n{m.group(3)}", readme)
    README_PATH.write_text(updated, encoding="utf-8")


def main() -> None:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    comment = ""

    if ISSUE_TITLE == "":
        update_readme(render_markdown(state))
        return

    if ISSUE_TITLE.lower().startswith("ttt:reset"):
        state["board"] = ["", "", "", "", "", "", "", "", ""]
        state["status"] = "playing"
        state["winner"] = None
        state["last_move"] = f"Board reset by **@{ISSUE_AUTHOR}** — your turn as ❌!"
        comment = f"🔄 Thanks @{ISSUE_AUTHOR}! The Tic-Tac-Toe board has been reset on the profile README."
    else:
        match = re.match(r"^ttt:move:([0-2]):([0-2])$", ISSUE_TITLE.lower())
        if not match:
            comment = "⚠️ Invalid move format. Click a square directly on the profile README to play!"
        elif state["status"] != "playing":
            comment = "🏁 This match is already over! Click **Start a New Game** on the profile README."
        else:
            r, c = int(match.group(1)), int(match.group(2))
            idx = r * 3 + c
            if state["board"][idx] != "":
                comment = f"⚠️ Square ({r + 1}, {c + 1}) is already taken! Refresh the profile and pick another square."
            else:
                state["board"][idx] = "X"
                players = [p for p in state.get("recent_players", []) if p != ISSUE_AUTHOR]
                state["recent_players"] = [ISSUE_AUTHOR, *players][:8]

                outcome = check_winner(state["board"])
                if outcome == "X":
                    state["status"] = "finished"
                    state["winner"] = "X"
                    state["stats"]["visitors_won"] += 1
                    state["last_move"] = f"🏆 **@{ISSUE_AUTHOR}** defeated Saif-Bot at ({r + 1},{c + 1})!"
                    comment = f"🏆 GG @{ISSUE_AUTHOR}! You beat Saif-Bot! The README board has been updated."
                elif outcome == "DRAW":
                    state["status"] = "finished"
                    state["winner"] = "DRAW"
                    state["stats"]["draws"] += 1
                    state["last_move"] = f"🤝 Match ended in a **Draw** after **@{ISSUE_AUTHOR}** played ({r + 1},{c + 1})."
                    comment = f"🤝 Nice match @{ISSUE_AUTHOR}! It ended in a draw. Board updated!"
                else:
                    bot_idx = choose_bot_move(state["board"])
                    if bot_idx is not None:
                        state["board"][bot_idx] = "O"
                        br, bc = divmod(bot_idx, 3)
                        outcome2 = check_winner(state["board"])
                        if outcome2 == "O":
                            state["status"] = "finished"
                            state["winner"] = "O"
                            state["stats"]["bot_won"] += 1
                            state["last_move"] = f"🤖 **Saif-Bot** countered at ({br + 1},{bc + 1}) and won!"
                            comment = f"🤖 You played ({r + 1},{c + 1}), and Saif-Bot countered at ({br + 1},{bc + 1}) to take the win! Rematch anytime."
                        elif outcome2 == "DRAW":
                            state["status"] = "finished"
                            state["winner"] = "DRAW"
                            state["stats"]["draws"] += 1
                            state["last_move"] = f"🤝 **@{ISSUE_AUTHOR}** played ({r + 1},{c + 1}), Saif-Bot replied ({br + 1},{bc + 1}) — **Draw!**"
                            comment = f"🤝 Solid defense @{ISSUE_AUTHOR}! Draw game. Board updated on the README."
                        else:
                            state["last_move"] = f"**@{ISSUE_AUTHOR}** played ❌ ({r + 1},{c + 1}) → **Saif-Bot** replied ⭕ ({br + 1},{bc + 1})."
                            comment = f"✅ Move recorded @{ISSUE_AUTHOR}! You played ❌ ({r + 1},{c + 1}) and Saif-Bot countered ⭕ ({br + 1},{bc + 1}). Check the profile README!"

    STATE_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    COMMENT_PATH.write_text(comment + "\n", encoding="utf-8")
    update_readme(render_markdown(state))
    print(comment)


if __name__ == "__main__":
    main()
