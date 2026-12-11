# Selected scripted-agent configurations

This folder stores one selected configuration for each centroid agent and game
difficulty. These are selected using development seeds; the final-report seeds
remain reserved. Each JSON file records the agent, difficulty and selected
parameters.

Each tuning script writes its selected configuration here after a full run. Smoke
runs never create a selected configuration. The scripts do not overwrite existing
files; use `--configuration-output` for a new path when repeating a run. Detailed
results, including seeds, summaries and source hashes, remain in
`tuning_evaluation/results/` and are ignored by Git.

The custom interface loads the selected settings for its difficulty when it
starts a centroid agent. When running an agent separately, standard settings load
by default; use `--difficulty hard` for the hard-mode custom server. Individual
command-line parameters can override the selected settings. Missing or invalid
files produce an error.
