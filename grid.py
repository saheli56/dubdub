"""Deterministic 9x9, 8-word connected crossword grid builder."""
import re

SIZE = 9
TARGET_WORDS = 8


def _empty_grid() -> list[list[str]]:
    return [["#" for _ in range(SIZE)] for _ in range(SIZE)]


def _in_bounds(r: int, c: int) -> bool:
    return 0 <= r < SIZE and 0 <= c < SIZE


def _can_place(grid: list[list[str]], word: str, row: int, col: int, direction: str) -> int:
    """Return number of intersections if word can be placed cleanly, else -1."""
    dr, dc = (0, 1) if direction == "across" else (1, 0)
    pr, pc = (1, 0) if direction == "across" else (0, 1)
    n = len(word)

    if not _in_bounds(row, col) or not _in_bounds(row + dr * (n - 1), col + dc * (n - 1)):
        return -1

    # Cell immediately before and after word must be empty
    if _in_bounds(row - dr, col - dc) and grid[row - dr][col - dc] != "#":
        return -1
    if _in_bounds(row + dr * n, col + dc * n) and grid[row + dr * n][col + dc * n] != "#":
        return -1

    intersections = 0
    for i, ch in enumerate(word):
        r, c = row + dr * i, col + dc * i
        cur = grid[r][c]
        if cur != "#" and cur != ch:
            return -1
        if cur == ch:
            intersections += 1
        else:
            # Avoid creating accidental parallel adjacent words
            if _in_bounds(r - pr, c - pc) and grid[r - pr][c - pc] != "#":
                return -1
            if _in_bounds(r + pr, c + pc) and grid[r + pr][c + pc] != "#":
                return -1

    return intersections


def _place(grid: list[list[str]], word: str, row: int, col: int, direction: str) -> list[tuple[int, int]]:
    dr, dc = (0, 1) if direction == "across" else (1, 0)
    placed = []
    for i, ch in enumerate(word):
        r, c = row + dr * i, col + dc * i
        if grid[r][c] == "#":
            grid[r][c] = ch
            placed.append((r, c))
    return placed


def _undo(grid: list[list[str]], placed: list[tuple[int, int]]) -> None:
    for r, c in placed:
        grid[r][c] = "#"


def _extract_runs(grid: list[list[str]]) -> list[dict]:
    """Extract standard crossword numbered runs (1-based row/col)."""
    at = lambda r, c: grid[r][c] if _in_bounds(r, c) else "#"
    runs = []
    num = 0
    for r in range(SIZE):
        for c in range(SIZE):
            if at(r, c) == "#":
                continue
            starts = []
            for direction, dr, dc in (("across", 0, 1), ("down", 1, 0)):
                if at(r - dr, c - dc) == "#" and at(r + dr, c + dc) != "#":
                    w, y, x = "", r, c
                    while at(y, x) != "#":
                        w += at(y, x)
                        y += dr
                        x += dc
                    starts.append((direction, w))
            if starts:
                num += 1
                for direction, w in starts:
                    runs.append({
                        "id": f"{num}{direction[0].upper()}",
                        "direction": direction,
                        "row": r + 1,
                        "col": c + 1,
                        "answer": w,
                    })
    return runs


def _is_connected(grid: list[list[str]]) -> bool:
    cells = {(r, c) for r in range(SIZE) for c in range(SIZE) if grid[r][c] != "#"}
    if not cells:
        return False
    seen, stack = set(), [next(iter(cells))]
    while stack:
        r, c = stack.pop()
        if (r, c) in seen or (r, c) not in cells:
            continue
        seen.add((r, c))
        stack.extend([(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)])
    return seen == cells


def build_grid(candidates: list[dict], max_nodes: int = 20000) -> tuple[list[str], list[dict]] | None:
    """Build a valid 9x9 grid with exactly 8 connected words from candidates.

    Each candidate dict must have an uppercase A-Z 'answer' (len 3..9).
    Returns (grid_rows, numbered_words) or None if no valid layout is found.
    """
    seen = set()
    clean = []
    for c in candidates:
        ans = re.sub(r"[^A-Z]", "", c["answer"].upper())
        if 3 <= len(ans) <= SIZE and ans not in seen:
            seen.add(ans)
            item = dict(c)
            item["answer"] = ans
            clean.append(item)

    if len(clean) < TARGET_WORDS:
        return None

    # Sort longer words first for better connectivity
    clean.sort(key=lambda x: (-len(x["answer"]), x["answer"]))
    grid = _empty_grid()
    by_answer = {c["answer"]: c for c in clean}
    nodes = [0]

    def backtrack(used: list[str]) -> list[dict] | None:
        if nodes[0] > max_nodes:
            return None
        if len(used) == TARGET_WORDS:
            if not _is_connected(grid):
                return None
            runs = _extract_runs(grid)
            if len(runs) != TARGET_WORDS:
                return None
            if any(run["answer"] not in by_answer for run in runs):
                return None
            return runs

        # Choose next candidate word
        remaining = [c["answer"] for c in clean if c["answer"] not in used]
        if not used:
            for first in remaining[:6]:
                for direction in ("across", "down"):
                    for r in (0, 2, 4):
                        c = max(0, (SIZE - len(first)) // 2) if direction == "across" else r
                        r_pos = r if direction == "across" else max(0, (SIZE - len(first)) // 2)
                        placed = _place(grid, first, r_pos, c, direction)
                        res = backtrack([first])
                        if res is not None:
                            return res
                        _undo(grid, placed)
            return None

        # Collect valid placements ordered by most intersections
        options = []
        for word in remaining:
            for direction in ("across", "down"):
                for r in range(SIZE):
                    for c in range(SIZE):
                        inter = _can_place(grid, word, r, c, direction)
                        if inter >= 1:
                            options.append((inter, r, c, direction, word))

        options.sort(key=lambda x: (-x[0], -len(x[4])))
        for _, r, c, direction, word in options[:24]:
            nodes[0] += 1
            if nodes[0] > max_nodes:
                return None
            placed = _place(grid, word, r, c, direction)
            res = backtrack(used + [word])
            if res is not None:
                return res
            _undo(grid, placed)
        return None

    runs = backtrack([])
    if runs is None:
        return None

    grid_rows = ["".join(row) for row in grid]
    words = []
    for run in runs:
        meta = by_answer[run["answer"]]
        words.append({
            "id": run["id"],
            "direction": run["direction"],
            "row": run["row"],
            "col": run["col"],
            "answer": run["answer"],
            "clue": meta["clue"],
            "topic": meta["topic"],
            "source": meta["source"],
        })
    return grid_rows, words
