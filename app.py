import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import networkx as nx

from simulation import load_network, run_simulation

NETWORKS = {
    "Hierarchical": os.path.join(os.path.dirname(os.path.abspath(__file__)), "hierarchical.json"),
    "Distributed":  os.path.join(os.path.dirname(os.path.abspath(__file__)), "distributed.json"),
}

HIER_COLOR  = "#378ADD"
DIST_COLOR  = "#1D9E75"
INACTIVE_COLOR = "#D3D1C7"


def build_plotly_animation(G, history, color_hex):
    """Build an animated Plotly figure for a single network."""
    pos = nx.spring_layout(G, seed=42)

    edge_x, edge_y = [], []
    for u, v in G.edges():
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        edge_x += [x0, x1, None]
        edge_y += [y0, y1, None]

    edge_trace = go.Scatter(
        x=edge_x, y=edge_y,
        mode="lines",
        line=dict(width=0.8, color="#B4B2A9"),
        hoverinfo="none",
    )

    nodes = list(G.nodes)
    node_x = [pos[n][0] for n in nodes]
    node_y = [pos[n][1] for n in nodes]

    def make_node_trace(snapshot):
        sizes  = [8 + snapshot.get(n, 0) * 28 for n in nodes]
        colors = []
        for n in nodes:
            val = snapshot.get(n, 0)
            if val > 0:
                colors.append(color_hex)
            else:
                colors.append(INACTIVE_COLOR)
        return go.Scatter(
            x=node_x, y=node_y,
            mode="markers+text",
            marker=dict(size=sizes, color=colors, line=dict(width=0.5, color="#888780")),
            text=nodes,
            textposition="top center",
            textfont=dict(size=9),
            hovertext=[f"{n}: {snapshot.get(n, 0):.3f}" for n in nodes],
            hoverinfo="text",
        )

    frames = [
        go.Frame(
            data=[edge_trace, make_node_trace(snapshot)],
            name=str(i),
        )
        for i, snapshot in enumerate(history)
    ]

    init_trace = make_node_trace(history[0])

    fig = go.Figure(
        data=[edge_trace, init_trace],
        frames=frames,
        layout=go.Layout(
            showlegend=False,
            margin=dict(l=0, r=0, t=0, b=0),
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            height=380,
            updatemenus=[dict(
                type="buttons",
                showactive=False,
                y=0,
                x=0.5,
                xanchor="center",
                buttons=[
                    dict(label="Play",  method="animate",
                         args=[None, dict(frame=dict(duration=120, redraw=True), fromcurrent=True)]),
                    dict(label="Pause", method="animate",
                         args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate")]),
                ],
            )],
            sliders=[dict(
                steps=[dict(method="animate", args=[[str(i)], dict(mode="immediate", frame=dict(duration=0, redraw=True))], label=str(i))
                       for i in range(len(history))],
                transition=dict(duration=0),
                x=0, y=-0.05, len=1.0,
                currentvalue=dict(prefix="Step: ", visible=True, xanchor="center"),
            )],
        )
    )
    return fig


def build_decay_chart(hier_counts, dist_counts, steps):
    """Line chart comparing activated node counts over time."""
    x = list(range(1, steps + 1))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=hier_counts, mode="lines", name="Hierarchical",
                             line=dict(color=HIER_COLOR, width=2)))
    fig.add_trace(go.Scatter(x=x, y=dist_counts, mode="lines", name="Distributed",
                             line=dict(color=DIST_COLOR, width=2)))
    fig.update_layout(
        xaxis_title="Step",
        yaxis_title="Active nodes",
        height=260,
        margin=dict(l=40, r=20, t=10, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


# Streamlit UI 

st.set_page_config(page_title="Spreading Activation Visualizer", layout="wide")
st.title("Spreading Activation Network Visualizer")

# Sidebar
with st.sidebar:
    st.header("Parameters")

    view_mode = st.selectbox("Network type", ["Both (side by side)", "Hierarchical only", "Distributed only"])

    # Source node options depend on view mode
    if view_mode == "Distributed only":
        default_nodes = ["dog", "coffee", "sleep", "food", "health"]
    else:
        default_nodes = ["animal", "mammal", "dog", "plant", "bird"]

    source_node = st.selectbox("Source node", default_nodes)

    decay_rate   = st.slider("Decay rate",          0.0, 0.9, 0.3, 0.05)
    threshold    = st.slider("Threshold",           0.01, 0.5, 0.1, 0.01)
    spread_coeff = st.slider("Spreading coefficient", 0.1, 1.0, 0.5, 0.05)
    steps        = st.selectbox("Steps", [30, 50, 75], index=1)

    run = st.button("Run simulation", use_container_width=True)

# Main panel
if run:
    show_hier = view_mode in ["Both (side by side)", "Hierarchical only"]
    show_dist = view_mode in ["Both (side by side)", "Distributed only"]

    hier_history, hier_metrics = None, None
    dist_history, dist_metrics = None, None

    # Load and run
    if show_hier:
        G_hier = load_network(NETWORKS["Hierarchical"])
        src_hier = source_node if source_node in G_hier.nodes else list(G_hier.nodes)[0]
        hier_history, hier_metrics = run_simulation(
            G_hier, src_hier, decay_rate, threshold, spread_coeff, steps)

    if show_dist:
        G_dist = load_network(NETWORKS["Distributed"])
        src_dist = source_node if source_node in G_dist.nodes else list(G_dist.nodes)[0]
        dist_history, dist_metrics = run_simulation(
            G_dist, src_dist, decay_rate, threshold, spread_coeff, steps)

    # Metric cards
    st.subheader("Summary metrics")
    cols = st.columns(4)
    labels = ["Total activated nodes", "Spread rate (nodes/step)", "Avg path length", "Steps to 50% coverage"]

    def get_vals(metrics):
        if metrics is None:
            return ["—"] * 4
        return [
            metrics["total_activated_nodes"],
            metrics["spread_rate"],
            metrics["avg_path_length"],
            metrics["steps_to_50pct"],
        ]

    h_vals = get_vals(hier_metrics)
    d_vals = get_vals(dist_metrics)

    for i, col in enumerate(cols):
        with col:
            st.metric(label=f"{labels[i]}", value="")
            if show_hier and show_dist:
                st.markdown(
                    f"<span style='color:{HIER_COLOR};font-weight:500'>Hier: {h_vals[i]}</span><br>"
                    f"<span style='color:{DIST_COLOR};font-weight:500'>Dist: {d_vals[i]}</span>",
                    unsafe_allow_html=True,
                )
            elif show_hier:
                st.markdown(f"<span style='color:{HIER_COLOR};font-weight:500'>{h_vals[i]}</span>", unsafe_allow_html=True)
            else:
                st.markdown(f"<span style='color:{DIST_COLOR};font-weight:500'>{d_vals[i]}</span>", unsafe_allow_html=True)

    st.divider()

    # Network animations 
    st.subheader("Network visualization")

    if show_hier and show_dist:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(f"**Hierarchical** — source: *{src_hier}*")
            st.plotly_chart(build_plotly_animation(G_hier, hier_history, HIER_COLOR),
                            use_container_width=True, key="hier_anim")
        with c2:
            st.markdown(f"**Distributed** — source: *{src_dist}*")
            st.plotly_chart(build_plotly_animation(G_dist, dist_history, DIST_COLOR),
                            use_container_width=True, key="dist_anim")
    elif show_hier:
        st.markdown(f"**Hierarchical** — source: *{src_hier}*")
        st.plotly_chart(build_plotly_animation(G_hier, hier_history, HIER_COLOR),
                        use_container_width=True, key="hier_only")
    else:
        st.markdown(f"**Distributed** — source: *{src_dist}*")
        st.plotly_chart(build_plotly_animation(G_dist, dist_history, DIST_COLOR),
                        use_container_width=True, key="dist_only")

    st.divider()

    # Decay / activation count chart 
    st.subheader("Active nodes over time")

    if show_hier and show_dist:
        fig = build_decay_chart(
            hier_metrics["activated_counts_per_step"],
            dist_metrics["activated_counts_per_step"],
            steps,
        )
        st.plotly_chart(fig, use_container_width=True)
    elif show_hier:
        fig = build_decay_chart(hier_metrics["activated_counts_per_step"], [], steps)
        st.plotly_chart(fig, use_container_width=True)
    else:
        fig = build_decay_chart([], dist_metrics["activated_counts_per_step"], steps)
        st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # CSV export 
    st.subheader("Export results")

    if show_hier and hier_history:
        df_hier = pd.DataFrame(hier_history)
        df_hier.insert(0, "step", range(1, steps + 1))
        st.download_button("Download hierarchical results (CSV)",
                           df_hier.to_csv(index=False),
                           file_name="hierarchical_results.csv",
                           mime="text/csv")

    if show_dist and dist_history:
        df_dist = pd.DataFrame(dist_history)
        df_dist.insert(0, "step", range(1, steps + 1))
        st.download_button("Download distributed results (CSV)",
                           df_dist.to_csv(index=False),
                           file_name="distributed_results.csv",
                           mime="text/csv")

else:
    st.info("Set your parameters in the sidebar and click **Run simulation** to begin.")
