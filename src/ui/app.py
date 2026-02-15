import sys
from pathlib import Path
from datetime import datetime
import json
from typing import Any

import streamlit as st

# When Streamlit runs a script, it adds the script directory (here: `src/ui`) to
# `sys.path`, not the repo root. Ensure the repo root is importable so `config/*`
# and other top-level packages resolve correctly.
REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from config.settings import DEPARTMENTS, LOGS_PATH
from src.rag.pipeline import RAGPipeline


@st.cache_resource
def get_pipeline() -> RAGPipeline:
    return RAGPipeline()


def main() -> None:
    st.set_page_config(page_title="IUE Course Intelligence", layout="centered")
    st.title("IUE Course Intelligence")

    st.caption("Ask questions about IUE Faculty of Engineering courses using the scraped curriculum data.")

    department_options = ["All Departments"] + list(DEPARTMENTS)
    selected_dept = st.selectbox("Department", department_options, index=0)

    query = st.text_area("Question", placeholder="e.g., Which courses cover machine learning?", height=120)

    ask = st.button("Ask", type="primary", disabled=not query.strip())

    if ask:
        department_filter = None if selected_dept == "All Departments" else selected_dept

        try:
            pipeline = get_pipeline()
        except Exception as e:
            st.error(
                "RAG pipeline could not be initialized.\n\n"
                "Make sure you have built the data + vector DB first:\n"
                "1) `python3 -m src.processing.pipeline`\n"
                "2) `python3 -m src.vectorstore.build_db`\n\n"
                f"Details: {e}"
            )
            return

        with st.spinner("Retrieving and generating answer..."):
            result = pipeline.query(query.strip(), department_filter=department_filter)

        st.subheader("Answer")
        st.write(result.answer)

        st.subheader("Sources")
        if result.sources:
            for s in result.sources:
                st.write(f"- {s}")
        else:
            st.write("No sources returned.")

        st.subheader("Debug")
        st.write(
            {
                "grounded": bool(result.is_grounded),
                "retrieved_chunks": len(result.retrieved_chunks),
                "department_filter": department_filter or "(none)",
            }
        )

    with st.expander("Answers log (saved Q&A)", expanded=False):
        date_str = datetime.now().strftime("%Y-%m-%d")
        log_path = Path(LOGS_PATH) / f"answers_{date_str}.jsonl"
        st.caption(f"File: {log_path}")

        if not log_path.exists():
            st.info("No saved answers yet today. Ask a question above first.")
        else:
            max_entries = st.number_input("Show last N answers", min_value=1, max_value=200, value=20, step=1)
            try:
                lines = log_path.read_text(encoding="utf-8").splitlines()
            except Exception as e:
                st.error(f"Could not read answers log: {e}")
                return

            lines = lines[-int(max_entries):]
            if not lines:
                st.info("Answers log is empty.")
            else:
                for line in reversed(lines):
                    try:
                        rec: dict[str, Any] = json.loads(line)
                    except Exception:
                        continue
                    st.markdown(f"**Time:** {rec.get('timestamp', '')}")
                    st.markdown(f"**Department:** {rec.get('department_filter') or 'All Departments'}")
                    st.markdown(f"**Question:** {rec.get('query', '')}")
                    st.markdown(f"**Answer:**\n\n{rec.get('answer', '')}")
                    sources = rec.get("sources") or []
                    if sources:
                        st.markdown("**Sources:**")
                        for s in sources:
                            st.write(f"- {s}")
                    st.divider()


if __name__ == "__main__":
    main()
