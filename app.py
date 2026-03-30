"""File Comparator — Streamlit application for comparing files against a reference."""

import streamlit as st

from comparator import ComparisonResult, compare_files
from report_generator import generate_html_report

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="File Comparator",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS for a polished dark UI
# ---------------------------------------------------------------------------
st.markdown(
    """
<style>
    /* Global tweaks */
    .block-container { padding-top: 2rem; }
    h1 { letter-spacing: -0.5px; }

    /* Metric cards */
    .metric-row {
        display: flex; gap: 1rem; flex-wrap: wrap; margin: 1rem 0;
    }
    .metric-card {
        flex: 1 1 140px;
        background: #1a1d24;
        border: 1px solid #2d3139;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        text-align: center;
        min-width: 140px;
    }
    .metric-card .label { font-size: .78rem; color: #8b949e; margin-bottom: .25rem; }
    .metric-card .value { font-size: 1.6rem; font-weight: 700; }
    .mc-green .value  { color: #3fb950; }
    .mc-yellow .value { color: #d29922; }
    .mc-blue .value   { color: #58a6ff; }
    .mc-red .value    { color: #f85149; }

    /* Diff table */
    .diff-wrap {
        max-height: 520px;
        overflow: auto;
        border: 1px solid #2d3139;
        border-radius: 8px;
        margin: .75rem 0 1.5rem;
    }
    table.dtable {
        width: 100%;
        border-collapse: collapse;
        font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
        font-size: .82rem;
    }
    table.dtable th {
        position: sticky; top: 0; z-index: 2;
        background: #161b22;
        color: #8b949e;
        padding: .45rem .7rem;
        text-align: left;
        border-bottom: 2px solid #2d3139;
    }
    table.dtable td {
        padding: .3rem .7rem;
        border-bottom: 1px solid #1e2228;
        vertical-align: top;
        white-space: pre-wrap;
        word-break: break-all;
    }
    .ln { color: #484f58; text-align: right; user-select: none; width: 40px; }
    .eq  { background: transparent; }
    .rep { background: rgba(210,153,34,.07); }
    .ins { background: rgba(63,185,80,.07); }
    .del { background: rgba(248,81,73,.07); }
    .ref-cell { background: rgba(248,81,73,.10); }
    .cmp-cell { background: rgba(63,185,80,.10); }
    .cd  { background: rgba(210,153,34,.35); border-radius: 2px; padding: 0 1px; font-weight: 700; }

    /* Filename badge */
    .fn-match  { color: #3fb950; font-weight: 600; }
    .fn-differ { color: #f85149; font-weight: 600; }

    /* Sidebar header */
    [data-testid="stSidebar"] h2 { font-size: 1.1rem; }
</style>
""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Sidebar — file uploads
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Upload Files")

    st.subheader("1. Reference File")
    ref_file = st.file_uploader(
        "Upload the reference (baseline) file",
        type=None,
        key="ref",
        help="This is the source-of-truth file that others will be compared against.",
    )

    st.divider()

    st.subheader("2. Comparison Files")
    comp_files = st.file_uploader(
        "Upload one or more files to compare",
        type=None,
        accept_multiple_files=True,
        key="comp",
        help="Select multiple files to compare against the reference.",
    )

    st.divider()
    compare_btn = st.button("Compare Files", type="primary", use_container_width=True)

# ---------------------------------------------------------------------------
# Main area — header
# ---------------------------------------------------------------------------
st.title("📄 File Comparator")
st.caption(
    "Upload a reference file and one or more comparison files to get a thorough character-by-character analysis."
)


def _escape(text: str) -> str:
    """HTML-escape and preserve whitespace."""
    import html as _html

    return _html.escape(text).replace(" ", "&nbsp;").replace("\t", "&nbsp;" * 4)


def _render_highlighted(line: str, char_diffs: list, side: str) -> str:
    """Build HTML for a line with character-level highlights."""
    if not char_diffs or not line:
        return _escape(line.rstrip("\n"))

    stripped = line.rstrip("\n")
    positions: set[int] = set()
    for cd in char_diffs:
        if side == "ref" and cd.ref_char:
            positions.add(cd.position)
        elif side == "comp":
            positions.add(cd.position)

    parts: list[str] = []
    for idx, ch in enumerate(stripped):
        if idx in positions:
            parts.append(f'<span class="cd">{_escape(ch)}</span>')
        else:
            parts.append(_escape(ch))
    return "".join(parts)


def show_result(result: ComparisonResult) -> None:
    """Render a single comparison result in the Streamlit UI."""
    # -- Filename comparison --
    fn = result.filename_comparison
    if fn.is_match:
        st.markdown(
            f"**Filename:** `{fn.ref_name}` — <span class='fn-match'>MATCH</span>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"**Filenames differ:** `{fn.ref_name}` vs `{fn.comp_name}` — "
            f"<span class='fn-differ'>DIFFERENT</span> ({fn.similarity}% similar)",
            unsafe_allow_html=True,
        )
        if fn.char_diffs:
            with st.expander("Filename character differences"):
                rows = ""
                for cd in fn.char_diffs:
                    rows += (
                        f"<tr><td>{cd.position}</td>"
                        f"<td><code>{_escape(cd.ref_char or '∅')}</code></td>"
                        f"<td><code>{_escape(cd.comp_char or '∅')}</code></td>"
                        f"<td>{cd.diff_type}</td></tr>"
                    )
                st.markdown(
                    f'<table class="dtable"><tr><th>Pos</th><th>Reference</th><th>Comparison</th><th>Type</th></tr>{rows}</table>',
                    unsafe_allow_html=True,
                )

    # -- Metric cards --
    st.markdown(
        f"""
    <div class="metric-row">
        <div class="metric-card mc-blue"><div class="label">Content Similarity</div><div class="value">{result.content_similarity}%</div></div>
        <div class="metric-card mc-green"><div class="label">Matching Lines</div><div class="value">{result.matching_lines}</div></div>
        <div class="metric-card mc-yellow"><div class="label">Changed Lines</div><div class="value">{result.changed_lines}</div></div>
        <div class="metric-card mc-blue"><div class="label">Added Lines</div><div class="value">{result.added_lines}</div></div>
        <div class="metric-card mc-red"><div class="label">Deleted Lines</div><div class="value">{result.deleted_lines}</div></div>
    </div>
    """,
        unsafe_allow_html=True,
    )

    # -- Diff table --
    diff_rows = ""
    for ld in result.line_diffs:
        if ld.diff_type == "equal":
            content = _escape(ld.ref_line.rstrip("\n"))
            diff_rows += (
                f'<tr class="eq"><td class="ln">{ld.line_number}</td>'
                f"<td>{content}</td><td>{content}</td></tr>"
            )
        elif ld.diff_type == "replace":
            ref_html = _render_highlighted(ld.ref_line, ld.char_diffs, "ref")
            cmp_html = _render_highlighted(ld.comp_line, ld.char_diffs, "comp")
            diff_rows += (
                f'<tr class="rep"><td class="ln">{ld.line_number or "-"}</td>'
                f'<td class="ref-cell">{ref_html}</td>'
                f'<td class="cmp-cell">{cmp_html}</td></tr>'
            )
        elif ld.diff_type == "insert":
            cmp_html = _escape(ld.comp_line.rstrip("\n"))
            diff_rows += (
                f'<tr class="ins"><td class="ln">+</td>'
                f'<td></td><td class="cmp-cell">{cmp_html}</td></tr>'
            )
        elif ld.diff_type == "delete":
            ref_html = _escape(ld.ref_line.rstrip("\n"))
            diff_rows += (
                f'<tr class="del"><td class="ln">{ld.line_number}</td>'
                f'<td class="ref-cell">{ref_html}</td><td></td></tr>'
            )

    st.markdown(
        f"""
    <div class="diff-wrap">
        <table class="dtable">
            <tr><th style="width:40px">#</th><th>Reference</th><th>Comparison</th></tr>
            {diff_rows}
        </table>
    </div>
    """,
        unsafe_allow_html=True,
    )

    # -- Unified diff (collapsible) --
    if result.unified_diff_text:
        with st.expander("View unified diff"):
            st.code(result.unified_diff_text, language="diff")


# ---------------------------------------------------------------------------
# Comparison logic
# ---------------------------------------------------------------------------
if compare_btn:
    if ref_file is None:
        st.error("Please upload a reference file first.")
    elif not comp_files:
        st.error("Please upload at least one comparison file.")
    else:
        # Read reference content once
        ref_bytes = ref_file.read()
        ref_content = ref_bytes.decode("utf-8", errors="replace")
        ref_filename = ref_file.name

        results: list[ComparisonResult] = []

        with st.spinner("Analysing files..."):
            for cf in comp_files:
                comp_bytes = cf.read()
                comp_content = comp_bytes.decode("utf-8", errors="replace")
                result = compare_files(ref_filename, ref_content, cf.name, comp_content)
                results.append(result)

        # Store in session state for report download
        st.session_state["results"] = results

        # Show each comparison
        for i, result in enumerate(results):
            st.divider()
            st.subheader(f"Comparison {i + 1}: {result.comp_filename}")
            show_result(result)

        # Download report button
        st.divider()
        report_html = generate_html_report(results)
        st.download_button(
            label="Download Full HTML Report",
            data=report_html,
            file_name="comparison_report.html",
            mime="text/html",
            type="primary",
            use_container_width=True,
        )

elif "results" not in st.session_state:
    # Welcome state
    st.info(
        "👈 Upload a reference file and comparison files in the sidebar, then click **Compare Files**."
    )
