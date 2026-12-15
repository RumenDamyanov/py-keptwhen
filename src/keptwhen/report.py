"""Text reports for the command line."""

from keptwhen.manifest import DiffEntry
from keptwhen.model import Decision


def render_decision(decision: Decision, heading: str) -> str:
    lines = [f"{decision.relative}", f"  {heading}: {decision.reason}"]
    if decision.chosen is not None:
        lines.append(f"  chosen: {decision.chosen.display()}")
    if decision.clocks:
        clocks = "; ".join(f"{clock.source} {clock.when.display()}" for clock in decision.clocks)
        lines.append(f"  clocks: {clocks}")
    if decision.writes:
        lines.append(f"  write: {', '.join(decision.writes)}")
    else:
        lines.append("  write: none")
    lines.append(f"  note: {decision.note}")
    return "\n".join(lines)


def render_summary(decisions: list[Decision], changed: int | None = None) -> str:
    counts: dict[str, int] = {}
    for decision in decisions:
        counts[decision.reason] = counts.get(decision.reason, 0) + 1
    parts = [f"{count} {reason}" for reason, count in sorted(counts.items())]
    body = ", ".join(parts) if parts else "0 files"
    if changed is None:
        return f"{len(decisions)} files. {body}."
    return f"{len(decisions)} files. {changed} written. {body}."


def render_diff(entries: list[DiffEntry]) -> str:
    if not entries:
        return "No differences."
    return "\n".join(f"{entry.path}: {entry.change} ({entry.detail})" for entry in entries)
