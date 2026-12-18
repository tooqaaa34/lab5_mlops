# \# Model Selection

#

# \## The question

#

# This model estimates the probability that a telecom customer will churn. A false negative may cause the business to miss an opportunity to retain a customer, while a false positive may waste retention resources.

#

# \## Candidates

#

# All three candidates were evaluated on `data/churn\_v1.csv` with the same recorded data hash (`1d52fd2731ce`).

#

# | Candidate | Why I tried it | AUC | F1 | Lowest F1 per contract slice | p95 latency (ms) | Size (KB) | MLflow run ID |

# |---|---|---:|---:|---:|---:|---:|---|

# | Logistic Regression | Simple and lightweight baseline | 0.7833 | 0.5124 | 0.0000 | 6.8724 | 3.5479 | `8b493e9d0cec41fd8eb7b08a48a7355b` |

# | Random Forest | Non-linear ensemble candidate | 0.7593 | 0.5289 | 0.1667 | 33.9153 | 3105.7207 | `86a3e35a65a14f1db61c8c1240631a61` |

# | Gradient Boosting | Boosted-tree candidate | 0.7753 | 0.4960 | 0.2222 | 13.3958 | 140.6602 | `abbf1a98f0444c55a4aa1754fbd3abf6` |

#

# \## The champion

#

# Logistic Regression is the selected candidate under the promotion gate's 25 ms latency budget. Random Forest has the highest overall F1 (0.5289), but it exceeds the latency budget at 33.9153 ms and is therefore ineligible. Among eligible candidates, Logistic Regression has the higher F1 than Gradient Boosting.

#

# This choice accepts a weak contract-slice result (lowest F1 = 0.0) in exchange for better overall AUC, latency, and model size. This slice weakness should be investigated before relying on the model for customer-level decisions.

#

# The recorded MLflow results identify Logistic Regression as the best eligible candidate in this comparison. The current production champion should be confirmed from the promotion metadata before claiming that this run was actually promoted.

#

# \## My promotion rules

#

# \- Latency budget (p95): \*\*25 ms\*\*, because the prediction API should respond quickly enough for interactive retention workflows.

# \- Minimum gain to replace the champion (F1 points): \*\*0.005\*\*, matching the implemented promotion gate and requiring a measurable improvement before replacing the existing model.

#

# \## What I would check next

#

# Investigate the contract-type slice with F1 = 0.0 for Logistic Regression, especially the two-year contract segment. Check the number of examples in that slice and its confusion matrix before making production decisions.

#