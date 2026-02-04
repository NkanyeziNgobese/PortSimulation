# Notebooks Index

This folder keeps notebooks separated from source code and scripts.

## Main notebooks
- `notebooks/main/durban_port_simulation.ipynb` - Main model notebook (fuller simulation and exploration).
- `notebooks/main/agentic_layer_focused_presentation.ipynb` - Presentation-oriented walkthrough.

## Teaching notebooks
- `notebooks/math_physics/port_sim_math_physics_workbook.ipynb` - Formulas, distributions, and modeling assumptions.
- `notebooks/math_physics/model_validation_sanity_checks.ipynb` - Lightweight sanity checks on the demo model.

## How to run notebooks
1) Create and activate a virtual environment.
2) Install dependencies: `python -m pip install -r requirements.txt`
3) Install Jupyter if needed: `python -m pip install jupyter`
4) Launch from repo root: `python -m jupyter lab` (or `python -m jupyter notebook`)

Notes:
- Each notebook includes a top "Path Setup" cell that finds the repo root and sets `sys.path`.
