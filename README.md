# Spreading Activation Network Visualizer

A computational tool that simulates spreading activation over hierarchical and distributed semantic networks. Built for CS 6795 (Cognitive Science) Spring 2026.

## Project Structure

```
/networks/
    hierarchical.json       # Taxonomy tree (Collins & Quillian 1969)
    distributed.json        # Associative network (Collins & Loftus 1975)
/src/
    simulation.py           # Spreading activation algorithm
    app.py                  # Streamlit web interface
/experiments/
    run_experiments.py      # Runs all 3 experiments and saves results
/results/
    experiment_results.csv  # Generated after running experiments
```

## Installation

```bash
pip install networkx plotly streamlit pandas
```

## Running the App

```bash
streamlit run src/app.py
```

Then open the local URL shown in the terminal (usually http://localhost:8501).

## Running Experiments

```bash
python experiments/run_experiments.py
```

Results are saved to `results/experiment_results.csv`.

## Parameters

| Parameter | Description | Default |
|---|---|---|
| Decay rate | How fast activation fades each step | 0.3 |
| Threshold | Minimum activation to stay active | 0.1 |
| Spreading coefficient | Fraction of activation passed to neighbors | 0.5 |
| Steps | Number of simulation time steps | 50 |

## Experiments

1. **Baseline** both networks, same parameters, compare all four metrics
2. **Decay sensitivity** vary decay rate (0.1, 0.3, 0.5) across both networks
3. **Source node variation** hub, mid-degree, and leaf source nodes on both networks
