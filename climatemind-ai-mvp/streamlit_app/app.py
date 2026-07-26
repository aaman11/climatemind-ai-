"""
ClimateMind AI — Streamlit demo UI.

This is a thin client over the FastAPI backend (app/main.py) — it holds no
business logic of its own, on purpose. Carbon math, retrieval, and
verification all still happen server-side, so this UI is swappable for the
eventual Next.js frontend without touching anything under backend/.

Run:
    streamlit run streamlit_app/app.py

Configure the backend URL via the BACKEND_URL env var or the sidebar field
(defaults to http://localhost:8000, useful for local dev against `uvicorn
app.main:app --reload` running alongside this).
"""
import os

import requests
import streamlit as st

st.set_page_config(page_title="ClimateMind AI", page_icon="🌍", layout="wide")

DEFAULT_BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8000")

# --- Sidebar: backend connection + status ---
with st.sidebar:
    st.title("🌍 ClimateMind AI")
    st.caption("Google DeepMind Accelerator — AI for the Planet, APAC")

    backend_url = st.text_input("Backend URL", value=DEFAULT_BACKEND_URL).rstrip("/")

    try:
        health = requests.get(f"{backend_url}/health", timeout=5)
        if health.ok:
            st.success(f"Backend connected ({health.json().get('environment', 'unknown')})")
        else:
            st.error(f"Backend responded with {health.status_code}")
    except requests.RequestException as exc:
        st.error(f"Can't reach backend at {backend_url}\n\n{exc}")

    st.divider()
    st.markdown(
        "**Agents live in this MVP:**\n"
        "- Research (real literature retrieval)\n"
        "- Carbon Intelligence (deterministic Scope 1/2/3)\n"
        "- Verification (hard gate on every response)"
    )

st.title("Ask ClimateMind AI")

query = st.text_area(
    "Question",
    placeholder="e.g. What is our Scope 2 and Scope 3 footprint this quarter, "
                "and what does recent research say about reducing it?",
    height=90,
)

st.subheader("Carbon line items (optional)")
st.caption(
    "Add structured quantities for an exact Scope 1/2/3 number — the LLM "
    "never invents these figures, it only narrates what's computed here."
)

if "line_items" not in st.session_state:
    st.session_state.line_items = [
        {"category_key": "electricity_grid_avg_apac", "quantity": 5000.0, "label": "Office electricity (kWh)"}
    ]

CATEGORY_OPTIONS = [
    "diesel_stationary", "diesel_mobile", "natural_gas", "gasoline",
    "electricity_grid_avg_global", "electricity_grid_avg_apac",
    "air_travel_short_haul", "air_travel_long_haul",
    "road_freight_hgv", "sea_freight_container", "rail_freight",
]

to_remove = None
for i, item in enumerate(st.session_state.line_items):
    cols = st.columns([3, 2, 3, 1])
    item["category_key"] = cols[0].selectbox(
        "Category", CATEGORY_OPTIONS,
        index=CATEGORY_OPTIONS.index(item["category_key"]),
        key=f"cat_{i}",
    )
    item["quantity"] = cols[1].number_input(
        "Quantity", min_value=0.0, value=float(item["quantity"]), key=f"qty_{i}"
    )
    item["label"] = cols[2].text_input("Label", value=item.get("label", ""), key=f"label_{i}")
    if cols[3].button("✕", key=f"remove_{i}"):
        to_remove = i

if to_remove is not None:
    st.session_state.line_items.pop(to_remove)
    st.rerun()

if st.button("+ Add line item"):
    st.session_state.line_items.append(
        {"category_key": CATEGORY_OPTIONS[0], "quantity": 0.0, "label": ""}
    )
    st.rerun()

st.divider()

run_clicked = st.button("Run query", type="primary", disabled=not query.strip())

if run_clicked:
    payload = {
        "query": query,
        "line_items": [
            {"category_key": li["category_key"], "quantity": li["quantity"], "label": li["label"] or None}
            for li in st.session_state.line_items
            if li["quantity"] > 0
        ],
    }

    with st.spinner("Running agents..."):
        try:
            response = requests.post(f"{backend_url}/api/v1/query", json=payload, timeout=60)
            response.raise_for_status()
            result = response.json()
        except requests.RequestException as exc:
            st.error(f"Request failed: {exc}")
            st.stop()

    verification = result["verification"]
    if verification["passed"]:
        st.success(f"Verified · aggregate confidence {verification['aggregate_confidence']:.2f}")
    else:
        st.warning(f"Not verified · aggregate confidence {verification['aggregate_confidence']:.2f}")
        if verification["unsupported_claims"]:
            st.write("**Unsupported claims:**", verification["unsupported_claims"])

    st.markdown("### Answer")
    st.write(result["final_answer"])

    if verification["notes"]:
        with st.expander("Verification notes"):
            for note in verification["notes"]:
                st.write(f"- {note}")

    for agent_name, output in result["agent_outputs"].items():
        with st.expander(f"{agent_name} — confidence {output['confidence']:.2f}"):
            st.write(output["summary"])
            if output["evidence"]:
                st.markdown("**Evidence**")
                for ev in output["evidence"]:
                    st.write(f"- {ev['claim']}  \n  _source: {ev['citation']}_ (confidence {ev['confidence']:.2f})")
