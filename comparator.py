"""Core file comparison logic."""

from dataclasses import dataclass, field
from difflib import SequenceMatcher, unified_diff


@dataclass
class CharDiff:
    """Represents a character-level difference."""

    position: int
    ref_char: str
    comp_char: str
    diff_type: str  # "replace", "insert", "delete"


@dataclass
class LineDiff:
    """Represents a line-level difference."""

    line_number: int
    ref_line: str
    comp_line: str
    diff_type: str  # "equal", "replace", "insert", "delete"
    char_diffs: list[CharDiff] = field(default_factory=list)


@dataclass
class FileNameComparison:
    """Result of comparing two filenames."""

    ref_name: str
    comp_name: str
    is_match: bool
    similarity: float
    char_diffs: list[CharDiff] = field(default_factory=list)


@dataclass
class ComparisonResult:
    """Full comparison result between a reference file and a comparison file."""

    ref_filename: str
    comp_filename: str
    filename_comparison: FileNameComparison
    line_diffs: list[LineDiff]
    total_lines_ref: int
    total_lines_comp: int
    matching_lines: int
    changed_lines: int
    added_lines: int
    deleted_lines: int
    content_similarity: float
    unified_diff_text: str


def compare_chars(ref_text: str, comp_text: str) -> list[CharDiff]:
    """Compare two strings character by character and return differences."""
    diffs: list[CharDiff] = []
    matcher = SequenceMatcher(None, ref_text, comp_text)

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        elif tag == "replace":
            max_len = max(i2 - i1, j2 - j1)
            for k in range(max_len):
                ref_char = ref_text[i1 + k] if (i1 + k) < i2 else ""
                comp_char = comp_text[j1 + k] if (j1 + k) < j2 else ""
                diffs.append(
                    CharDiff(
                        position=i1 + k,
                        ref_char=ref_char,
                        comp_char=comp_char,
                        diff_type="replace",
                    )
                )
        elif tag == "insert":
            for k in range(j1, j2):
                diffs.append(
                    CharDiff(
                        position=i1,
                        ref_char="",
                        comp_char=comp_text[k],
                        diff_type="insert",
                    )
                )
        elif tag == "delete":
            for k in range(i1, i2):
                diffs.append(
                    CharDiff(
                        position=k,
                        ref_char=ref_text[k],
                        comp_char="",
                        diff_type="delete",
                    )
                )
    return diffs


def compare_filenames(ref_name: str, comp_name: str) -> FileNameComparison:
    """Compare two filenames character by character."""
    similarity = SequenceMatcher(None, ref_name, comp_name).ratio()
    char_diffs = compare_chars(ref_name, comp_name)
    return FileNameComparison(
        ref_name=ref_name,
        comp_name=comp_name,
        is_match=(ref_name == comp_name),
        similarity=round(similarity * 100, 2),
        char_diffs=char_diffs,
    )


def compare_files(
    ref_filename: str,
    ref_content: str,
    comp_filename: str,
    comp_content: str,
) -> ComparisonResult:
    """
    Compare a reference file with a comparison file.

    Performs line-by-line and character-by-character analysis.
    """
    ref_lines = ref_content.splitlines(keepends=True)
    comp_lines = comp_content.splitlines(keepends=True)

    filename_comparison = compare_filenames(ref_filename, comp_filename)

    matcher = SequenceMatcher(None, ref_lines, comp_lines)
    line_diffs: list[LineDiff] = []
    matching_lines = 0
    changed_lines = 0
    added_lines = 0
    deleted_lines = 0

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for idx in range(i1, i2):
                line_diffs.append(
                    LineDiff(
                        line_number=idx + 1,
                        ref_line=ref_lines[idx],
                        comp_line=comp_lines[j1 + (idx - i1)],
                        diff_type="equal",
                    )
                )
            matching_lines += i2 - i1
        elif tag == "replace":
            max_len = max(i2 - i1, j2 - j1)
            for k in range(max_len):
                ref_line = ref_lines[i1 + k] if (i1 + k) < i2 else ""
                comp_line = comp_lines[j1 + k] if (j1 + k) < j2 else ""
                char_diffs = compare_chars(
                    ref_line.rstrip("\n"), comp_line.rstrip("\n")
                )
                line_diffs.append(
                    LineDiff(
                        line_number=(i1 + k + 1) if (i1 + k) < i2 else 0,
                        ref_line=ref_line,
                        comp_line=comp_line,
                        diff_type="replace",
                        char_diffs=char_diffs,
                    )
                )
            changed_lines += max_len
        elif tag == "insert":
            for idx in range(j1, j2):
                line_diffs.append(
                    LineDiff(
                        line_number=0,
                        ref_line="",
                        comp_line=comp_lines[idx],
                        diff_type="insert",
                    )
                )
            added_lines += j2 - j1
        elif tag == "delete":
            for idx in range(i1, i2):
                line_diffs.append(
                    LineDiff(
                        line_number=idx + 1,
                        ref_line=ref_lines[idx],
                        comp_line="",
                        diff_type="delete",
                    )
                )
            deleted_lines += i2 - i1

    # Generate unified diff
    unified = list(
        unified_diff(
            ref_lines,
            comp_lines,
            fromfile=ref_filename,
            tofile=comp_filename,
            lineterm="",
        )
    )
    unified_diff_text = "\n".join(unified)

    total_ref = len(ref_lines)
    total_comp = len(comp_lines)
    content_similarity = SequenceMatcher(None, ref_content, comp_content).ratio()

    return ComparisonResult(
        ref_filename=ref_filename,
        comp_filename=comp_filename,
        filename_comparison=filename_comparison,
        line_diffs=line_diffs,
        total_lines_ref=total_ref,
        total_lines_comp=total_comp,
        matching_lines=matching_lines,
        changed_lines=changed_lines,
        added_lines=added_lines,
        deleted_lines=deleted_lines,
        content_similarity=round(content_similarity * 100, 2),
        unified_diff_text=unified_diff_text,
    )
