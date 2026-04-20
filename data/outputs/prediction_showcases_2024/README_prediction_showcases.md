# 2024 Four-Model Trajectory Prediction Showcase

These plots reconstruct one-step-ahead offline predictions from saved model weights.
Each case is selected from grouped Bi-LSTM offline results to represent low / medium / high difficulty trajectories.

## Selected Cases

| Month | Case | Group | Trajectory ID | Reference difficulty | Steps | Overlay | Grid | Error curve |
| --- | --- | --- | --- | --- | ---: | --- | --- | --- |
| 2024-06 | Low error | group_a | traj_00001182 | 103.4 m | 73 | [overlay](lalb_2024_06/lalb_2024_06_group_a_traj_00001182_overlay.png) | [grid](lalb_2024_06/lalb_2024_06_group_a_traj_00001182_grid.png) | [error](lalb_2024_06/lalb_2024_06_group_a_traj_00001182_position_error.png) |
| 2024-06 | Median | group_b | traj_00002429 | 154.5 m | 51 | [overlay](lalb_2024_06/lalb_2024_06_group_b_traj_00002429_overlay.png) | [grid](lalb_2024_06/lalb_2024_06_group_b_traj_00002429_grid.png) | [error](lalb_2024_06/lalb_2024_06_group_b_traj_00002429_position_error.png) |
| 2024-06 | High error | group_a | traj_00000381 | 305.1 m | 72 | [overlay](lalb_2024_06/lalb_2024_06_group_a_traj_00000381_overlay.png) | [grid](lalb_2024_06/lalb_2024_06_group_a_traj_00000381_grid.png) | [error](lalb_2024_06/lalb_2024_06_group_a_traj_00000381_position_error.png) |
| 2024-05 | Low error | group_a | traj_00000265 | 104.3 m | 48 | [overlay](lalb_2024_05/lalb_2024_05_group_a_traj_00000265_overlay.png) | [grid](lalb_2024_05/lalb_2024_05_group_a_traj_00000265_grid.png) | [error](lalb_2024_05/lalb_2024_05_group_a_traj_00000265_position_error.png) |
| 2024-05 | Median | group_a | traj_00001282 | 165.8 m | 53 | [overlay](lalb_2024_05/lalb_2024_05_group_a_traj_00001282_overlay.png) | [grid](lalb_2024_05/lalb_2024_05_group_a_traj_00001282_grid.png) | [error](lalb_2024_05/lalb_2024_05_group_a_traj_00001282_position_error.png) |
| 2024-05 | High error | group_b | traj_00000117 | 339.4 m | 69 | [overlay](lalb_2024_05/lalb_2024_05_group_b_traj_00000117_overlay.png) | [grid](lalb_2024_05/lalb_2024_05_group_b_traj_00000117_grid.png) | [error](lalb_2024_05/lalb_2024_05_group_b_traj_00000117_position_error.png) |

## Interpretation Guide

- `overlay`: one chart with ground truth and all four model prediction paths.
- `grid`: four-panel comparison, one model per panel, with metrics shown in the title.
- `position_error`: per-step position error curve, useful for seeing whether a model drifts or stays stable over time.

## Reading Notes

- Ground truth is the black line.
- Predicted paths are one-step-ahead offline predictions aligned to the true next-step targets.
- These figures are designed for thesis figures and defense slides where the audience needs a direct visual answer to `which model follows the trajectory better?`