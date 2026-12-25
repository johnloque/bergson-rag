# Robustness of the replay conclusions to the agent's grading errors (20261213T114413Z)

Replay `20261207T151139Z`, 1000 draws (seed 42), 441 agent grades
redrawn, 20 fixed by the user's blind review. Blind counts, agent grade
(rows) against user grade (columns 0, 1, 2), plus a Dirichlet prior of 0.5:

- agent 0: [4, 3, 0]
- agent 1: [1, 2, 3]
- agent 2: [0, 3, 4]

| comparison | metric | difference | p | conclusion | same direction | holds |
|---|---|---|---|---|---|---|
| hybrid vs dense | recall@10 | +0.028 | 1.000 | better, not significant | 25% | 100% robust |
| hybrid vs dense | nDCG@10 | +0.006 | 0.834 | better, not significant | 62% | 99% robust |
| hybrid vs dense | MRR@10 | +0.036 | 0.498 | better, not significant | 89% | 100% robust |
| hybrid vs sparse | recall@10 | +0.083 | 0.261 | better, not significant | 86% | 100% robust |
| hybrid vs sparse | nDCG@10 | +0.124 | 0.001 | better, significant | 100% | 96% robust |
| hybrid vs sparse | MRR@10 | +0.120 | 0.050 | better, not significant | 100% | 64% |
| hybrid_rerank vs hybrid | recall@10 | +0.000 | 1.000 | equal, not significant | 98% | 100% robust |
| hybrid_rerank vs hybrid | nDCG@10 | +0.114 | 0.001 | better, significant | 100% | 91% |
| hybrid_rerank vs hybrid | MRR@10 | +0.102 | 0.008 | better, significant | 100% | 50% |
