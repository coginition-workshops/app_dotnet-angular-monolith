"""Generate HTML reports from comparison results."""

import html
from datetime import datetime, timezone

from comparator import CharDiff, ComparisonResult


def _escape(text: str) -> str:
    """HTML-escape text and preserve whitespace."""
    return (
        html.escape(text)
        .replace(" ", "&nbsp;")
        .replace("\t", "&nbsp;&nbsp;&nbsp;&nbsp;")
    )


def _render_char_highlighted_line(
    line: str, char_diffs: list[CharDiff], side: str
) -> str:
    """Render a line with character-level highlighting."""
    if not char_diffs or not line:
        return _escape(line.rstrip("\n"))

    stripped = line.rstrip("\n")
    result_parts: list[str] = []
    diff_positions: dict[int, CharDiff] = {}
    for cd in char_diffs:
        if side == "ref":
            if cd.ref_char:
                diff_positions[cd.position] = cd
        else:
            diff_positions.setdefault(cd.position, cd)

    for idx, ch in enumerate(stripped):
        if idx in diff_positions:
            css_class = "char-diff"
            result_parts.append(f'<span class="{css_class}">{_escape(ch)}</span>')
        else:
            result_parts.append(_escape(ch))

    return "".join(result_parts)


def generate_html_report(results: list[ComparisonResult]) -> str:
    """Generate a full HTML report from a list of comparison results."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    sections: list[str] = []

    for idx, result in enumerate(results, 1):
        # Summary card
        fn_status = (
            '<span class="badge badge-ok">MATCH</span>'
            if result.filename_comparison.is_match
            else '<span class="badge badge-warn">DIFFERENT</span>'
        )

        summary_html = f"""
        <div class="summary-card">
            <h3>File {idx}: {_escape(result.comp_filename)}</h3>
            <table class="summary-table">
                <tr><td>Reference File</td><td><strong>{_escape(result.ref_filename)}</strong></td></tr>
                <tr><td>Comparison File</td><td><strong>{_escape(result.comp_filename)}</strong></td></tr>
                <tr><td>Filename Match</td><td>{fn_status} ({result.filename_comparison.similarity}% similar)</td></tr>
                <tr><td>Content Similarity</td><td><strong>{result.content_similarity}%</strong></td></tr>
                <tr><td>Lines in Reference</td><td>{result.total_lines_ref}</td></tr>
                <tr><td>Lines in Comparison</td><td>{result.total_lines_comp}</td></tr>
                <tr><td>Matching Lines</td><td class="text-ok">{result.matching_lines}</td></tr>
                <tr><td>Changed Lines</td><td class="text-warn">{result.changed_lines}</td></tr>
                <tr><td>Added Lines</td><td class="text-info">{result.added_lines}</td></tr>
                <tr><td>Deleted Lines</td><td class="text-err">{result.deleted_lines}</td></tr>
            </table>
        </div>
        """

        # Filename character diff
        fn_diff_html = ""
        if result.filename_comparison.char_diffs:
            fn_diff_html = '<div class="fn-diff"><h4>Filename Character Differences</h4><table class="diff-table"><tr><th>Position</th><th>Reference</th><th>Comparison</th><th>Type</th></tr>'
            for cd in result.filename_comparison.char_diffs:
                fn_diff_html += f"<tr><td>{cd.position}</td><td><code>{_escape(cd.ref_char or '(empty)')}</code></td><td><code>{_escape(cd.comp_char or '(empty)')}</code></td><td>{cd.diff_type}</td></tr>"
            fn_diff_html += "</table></div>"

        # Line-by-line diff
        diff_rows: list[str] = []
        for ld in result.line_diffs:
            if ld.diff_type == "equal":
                ref_display = _escape(ld.ref_line.rstrip("\n"))
                diff_rows.append(
                    f'<tr class="line-equal"><td class="line-num">{ld.line_number}</td>'
                    f'<td class="line-content">{ref_display}</td>'
                    f'<td class="line-content">{ref_display}</td></tr>'
                )
            elif ld.diff_type == "replace":
                ref_display = _render_char_highlighted_line(
                    ld.ref_line, ld.char_diffs, "ref"
                )
                comp_display = _render_char_highlighted_line(
                    ld.comp_line, ld.char_diffs, "comp"
                )
                diff_rows.append(
                    f'<tr class="line-replace"><td class="line-num">{ld.line_number or "-"}</td>'
                    f'<td class="line-content ref-side">{ref_display}</td>'
                    f'<td class="line-content comp-side">{comp_display}</td></tr>'
                )
            elif ld.diff_type == "insert":
                comp_display = _escape(ld.comp_line.rstrip("\n"))
                diff_rows.append(
                    f'<tr class="line-insert"><td class="line-num">+</td>'
                    f'<td class="line-content"></td>'
                    f'<td class="line-content comp-side">{comp_display}</td></tr>'
                )
            elif ld.diff_type == "delete":
                ref_display = _escape(ld.ref_line.rstrip("\n"))
                diff_rows.append(
                    f'<tr class="line-delete"><td class="line-num">{ld.line_number}</td>'
                    f'<td class="line-content ref-side">{ref_display}</td>'
                    f'<td class="line-content"></td></tr>'
                )

        diff_table = f"""
        <div class="diff-section">
            <h4>Line-by-Line Comparison</h4>
            <table class="diff-table full-diff">
                <tr><th style="width:50px">#</th><th>Reference</th><th>Comparison</th></tr>
                {"".join(diff_rows)}
            </table>
        </div>
        """

        sections.append(summary_html + fn_diff_html + diff_table)

    all_sections = '<hr class="section-divider">'.join(sections)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>File Comparison Report</title>
<style>
    :root {{
        --bg: #0e1117;
        --surface: #1a1d24;
        --border: #2d3139;
        --text: #e6edf3;
        --text-muted: #8b949e;
        --ok: #3fb950;
        --warn: #d29922;
        --err: #f85149;
        --info: #58a6ff;
        --accent: #7c3aed;
    }}
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif;
        background: var(--bg);
        color: var(--text);
        line-height: 1.6;
        padding: 2rem;
    }}
    h1 {{ color: var(--text); margin-bottom: .5rem; font-size: 1.8rem; }}
    h3 {{ color: var(--info); margin-bottom: 1rem; font-size: 1.2rem; }}
    h4 {{ color: var(--text-muted); margin: 1rem 0 .5rem; font-size: 1rem; }}
    .header {{ text-align: center; padding: 1.5rem 0 2rem; border-bottom: 1px solid var(--border); margin-bottom: 2rem; }}
    .header p {{ color: var(--text-muted); font-size: .9rem; }}
    .summary-card {{
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 8px;
        padding: 1.5rem;
        margin-bottom: 1.5rem;
    }}
    .summary-table {{ width: 100%; border-collapse: collapse; }}
    .summary-table td {{ padding: .5rem .75rem; border-bottom: 1px solid var(--border); }}
    .summary-table td:first-child {{ color: var(--text-muted); width: 200px; }}
    .badge {{
        display: inline-block;
        padding: 2px 10px;
        border-radius: 12px;
        font-size: .8rem;
        font-weight: 600;
    }}
    .badge-ok {{ background: rgba(63,185,80,.15); color: var(--ok); }}
    .badge-warn {{ background: rgba(210,153,34,.15); color: var(--warn); }}
    .text-ok {{ color: var(--ok); font-weight: 600; }}
    .text-warn {{ color: var(--warn); font-weight: 600; }}
    .text-info {{ color: var(--info); font-weight: 600; }}
    .text-err {{ color: var(--err); font-weight: 600; }}
    .diff-section {{ margin: 1.5rem 0; }}
    .diff-table {{
        width: 100%;
        border-collapse: collapse;
        font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
        font-size: .85rem;
    }}
    .diff-table th {{
        background: var(--surface);
        padding: .5rem .75rem;
        text-align: left;
        border-bottom: 2px solid var(--border);
        color: var(--text-muted);
        position: sticky;
        top: 0;
    }}
    .diff-table td {{
        padding: .3rem .75rem;
        border-bottom: 1px solid var(--border);
        vertical-align: top;
    }}
    .line-num {{ color: var(--text-muted); text-align: right; user-select: none; width: 50px; }}
    .line-content {{ white-space: pre-wrap; word-break: break-all; }}
    .line-equal {{ background: transparent; }}
    .line-replace {{ background: rgba(210,153,34,.08); }}
    .line-insert {{ background: rgba(63,185,80,.08); }}
    .line-delete {{ background: rgba(248,81,73,.08); }}
    .ref-side {{ background: rgba(248,81,73,.1); }}
    .comp-side {{ background: rgba(63,185,80,.1); }}
    .char-diff {{
        background: rgba(210,153,34,.35);
        border-radius: 2px;
        padding: 0 1px;
        font-weight: 700;
    }}
    .fn-diff {{ margin: 1rem 0; }}
    .fn-diff table {{ font-size: .85rem; }}
    .section-divider {{ border: none; border-top: 2px solid var(--accent); margin: 2.5rem 0; }}
    code {{ background: var(--surface); padding: 2px 6px; border-radius: 4px; }}
    .full-diff {{ max-height: 600px; overflow: auto; display: block; }}
</style>
</head>
<body>
<div class="header">
    <h1>File Comparison Report</h1>
    <p>Generated on {now}</p>
    <p>{len(results)} file(s) compared against reference</p>
</div>
{all_sections}
</body>
</html>"""
