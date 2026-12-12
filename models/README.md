# Trained models

This folder stores trained models and their training settings for use by the
agents and for the assignment submission. Model files in this folder are not
ignored by Git; commit the models and accompanying settings that the group
wants to keep.

## Current model

- `ppo.zip`: an initial PPO model trained on the **standard** game and is the default for the PPO agent and the
  custom interface. It is a starting model, not yet the final tuned model.
- `ppo.json`: the model's training settings, source and SHA-256 checksum.
- `ppo-standard.zip` and `ppo-hard.zip`: final models created by the all-in-one
  PPO tuning script, with matching JSON settings files. The script retains these
  two models and removes temporary candidate checkpoints when it completes.

Training a new model also saves its settings in a JSON file beside the model.
Avoid overwriting existing models; use a different output filename.

For example, from the repository root with the PPO dependencies installed:

```bash
python -m ppo.train --output models/ppo-hard.zip --difficulty hard
python -m agents.ppo_agent --model models/ppo-hard.zip
```

The combined tuning results remain in the Git-ignored `tuning/results/` folder.
Retain the results and code revision needed to explain and reproduce any model
submitted.
