# Robustness of the replay conclusions to the agent's grading errors (20261214T143400Z)

Replay `20261207T151139Z`, 1000 draws (seed 42), 421 agent grades
redrawn, 40 fixed by the user's blind reviews (random and targeted). Blind
counts from the random review only, agent grade
(rows) against user grade (columns 0, 1, 2), plus a Dirichlet prior of 0.0:

- agent 0: [4, 3, 0]
- agent 1: [1, 2, 3]
- agent 2: [0, 3, 4]

| comparison | metric | difference | p | conclusion | same direction | holds |
|---|---|---|---|---|---|---|
| hybrid vs dense | recall@10 | +0.028 | 1.000 | better, not significant | 26% | 100% robust |
| hybrid vs dense | nDCG@10 | +0.011 | 0.732 | better, not significant | 49% | 100% robust |
| hybrid vs dense | MRR@10 | +0.041 | 0.425 | better, not significant | 90% | 100% robust |
| hybrid vs sparse | recall@10 | +0.083 | 0.261 | better, not significant | 100% | 100% robust |
| hybrid vs sparse | nDCG@10 | +0.119 | 0.001 | better, significant | 100% | 100% robust |
| hybrid vs sparse | MRR@10 | +0.102 | 0.088 | better, not significant | 100% | 99% robust |
| hybrid_rerank vs hybrid | recall@10 | +0.000 | 1.000 | equal, not significant | 100% | 100% robust |
| hybrid_rerank vs hybrid | nDCG@10 | +0.113 | 0.001 | better, significant | 100% | 100% robust |
| hybrid_rerank vs hybrid | MRR@10 | +0.120 | 0.005 | better, significant | 100% | 100% robust |
