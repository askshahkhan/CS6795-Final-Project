import json
import networkx as nx


def load_network(filepath):
    """Load a network from a JSON file and return a NetworkX graph."""
    with open(filepath, "r") as f:
        data = json.load(f)

    G = nx.Graph()
    G.add_nodes_from(data["nodes"])
    for u, v, w in data["edges"]:
        G.add_edge(u, v, weight=w)

    return G


def run_simulation(G, source_node, decay_rate=0.3, threshold=0.1, spread_coeff=0.5, steps=50):
    """
    Run spreading activation simulation on graph G.

    Parameters:
        G            : NetworkX graph
        source_node  : starting node (string)
        decay_rate   : how fast activation fades each step (0-1)
        threshold    : minimum activation to stay active (0-1)
        spread_coeff : fraction of activation passed to neighbors (0-1)
        steps        : number of time steps to simulate

    Returns:
        history : list of dicts, one per step, mapping node -> activation value
        metrics : dict with summary statistics
    """
    if source_node not in G.nodes:
        raise ValueError(f"Source node '{source_node}' not found in network.")

    # Initialize activation
    activation = {node: 0.0 for node in G.nodes}
    activation[source_node] = 1.0

    history = []
    activated_counts = []

    for step in range(steps):
        new_activation = {node: val for node, val in activation.items()}

        # Spread activation from each active node
        for node in G.nodes:
            if activation[node] > threshold:
                for neighbor in G.neighbors(node):
                    edge_weight = G[node][neighbor].get("weight", 1.0)
                    transfer = activation[node] * edge_weight * spread_coeff
                    new_activation[neighbor] += transfer

        # Apply decay to all nodes
        for node in G.nodes:
            new_activation[node] *= (1 - decay_rate)

        # Apply threshold — zero out nodes below it
        for node in G.nodes:
            if new_activation[node] < threshold:
                new_activation[node] = 0.0

        activation = new_activation

        # Record state
        snapshot = {node: round(val, 4) for node, val in activation.items()}
        history.append(snapshot)

        active_nodes = [n for n, v in activation.items() if v > 0]
        activated_counts.append(len(active_nodes))

    # Compute summary metrics
    total_activated = len(set(
        node
        for snapshot in history
        for node, val in snapshot.items()
        if val > 0
    ))

    # Spread rate: average new nodes activated per step
    new_per_step = []
    seen = set()
    for snapshot in history:
        active_now = set(n for n, v in snapshot.items() if v > 0)
        new_nodes = active_now - seen
        new_per_step.append(len(new_nodes))
        seen |= active_now
    spread_rate = round(sum(new_per_step) / steps, 2)

    # Average path length from source to all activated nodes
    activated_nodes = [n for n in G.nodes if any(h[n] > 0 for h in history)]
    path_lengths = []
    for node in activated_nodes:
        if node == source_node:
            continue
        try:
            length = nx.shortest_path_length(G, source=source_node, target=node)
            path_lengths.append(length)
        except nx.NetworkXNoPath:
            pass
    avg_path_length = round(sum(path_lengths) / len(path_lengths), 2) if path_lengths else 0

    # Steps to reach 50% coverage
    total_nodes = len(G.nodes)
    steps_to_half = None
    for i, count in enumerate(activated_counts):
        if count >= total_nodes * 0.5:
            steps_to_half = i + 1
            break

    metrics = {
        "total_activated_nodes": total_activated,
        "spread_rate": spread_rate,
        "avg_path_length": avg_path_length,
        "steps_to_50pct": steps_to_half if steps_to_half else "Not reached",
        "activated_counts_per_step": activated_counts,
    }

    return history, metrics
