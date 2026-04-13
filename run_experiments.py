"""
run_experiments.py
Runs the three experiments described in the project design and saves
results as CSVs in the /results folder.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pandas as pd
from simulation import load_network, run_simulation

HIER_PATH = os.path.join(os.path.dirname(__file__), "..", "networks", "hierarchical.json")
DIST_PATH = os.path.join(os.path.dirname(__file__), "..", "networks", "distributed.json")
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "results")
os.makedirs(RESULTS_DIR, exist_ok=True)

G_hier = load_network(HIER_PATH)
G_dist = load_network(DIST_PATH)


def summarise(label, network_type, metrics):
    return {
        "experiment": label,
        "network": network_type,
        "total_activated_nodes": metrics["total_activated_nodes"],
        "spread_rate":           metrics["spread_rate"],
        "avg_path_length":       metrics["avg_path_length"],
        "steps_to_50pct":        metrics["steps_to_50pct"],
    }


rows = []

# ── Experiment 1: Baseline comparison ───────────────────────────────────────
# Same source node, same default parameters, both networks.
print("Running Experiment 1: Baseline comparison...")

_, m = run_simulation(G_hier, "animal",   decay_rate=0.3, threshold=0.1, spread_coeff=0.5, steps=50)
rows.append(summarise("1_baseline", "hierarchical", m))

_, m = run_simulation(G_dist, "dog",      decay_rate=0.3, threshold=0.1, spread_coeff=0.5, steps=50)
rows.append(summarise("1_baseline", "distributed", m))


# ── Experiment 2: Parameter sensitivity (decay rate) ────────────────────────
# Vary decay rate across [0.1, 0.3, 0.5], keep everything else fixed.
print("Running Experiment 2: Decay rate sensitivity...")

for decay in [0.1, 0.3, 0.5]:
    _, m = run_simulation(G_hier, "animal", decay_rate=decay, threshold=0.1, spread_coeff=0.5, steps=50)
    rows.append(summarise(f"2_decay_{decay}", "hierarchical", m))

    _, m = run_simulation(G_dist, "dog",    decay_rate=decay, threshold=0.1, spread_coeff=0.5, steps=50)
    rows.append(summarise(f"2_decay_{decay}", "distributed", m))


# ── Experiment 3: Source node variation ─────────────────────────────────────
# Run from three different source nodes on both networks:
#   - a central hub node
#   - a mid-degree node
#   - a peripheral leaf node
print("Running Experiment 3: Source node variation...")

hier_sources = {
    "hub":      "animal",
    "mid":      "mammal",
    "leaf":     "labrador",
}
dist_sources = {
    "hub":      "dog",
    "mid":      "pet",
    "leaf":     "collar",
}

for role, src in hier_sources.items():
    _, m = run_simulation(G_hier, src, decay_rate=0.3, threshold=0.1, spread_coeff=0.5, steps=50)
    rows.append(summarise(f"3_source_{role}", "hierarchical", m))

for role, src in dist_sources.items():
    _, m = run_simulation(G_dist, src, decay_rate=0.3, threshold=0.1, spread_coeff=0.5, steps=50)
    rows.append(summarise(f"3_source_{role}", "distributed", m))


# ── Save all results ─────────────────────────────────────────────────────────
df = pd.DataFrame(rows)
out_path = os.path.join(RESULTS_DIR, "experiment_results.csv")
df.to_csv(out_path, index=False)
print(f"\nAll experiments complete. Results saved to {out_path}")
print(df.to_string(index=False))
