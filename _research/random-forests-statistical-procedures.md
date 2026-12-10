---
title: "Random Forests as Statistical Procedures: Design, Variance, and Dependence"
kind: Preprint
area: "Methods & theory"
year: 2026
authors: "Nathaniel S. O’Connell"
venue: "arXiv"
summary: "Variance and dependence in random forests, including the uncertainty that remains as the number of trees grows."
featured: true
order: 1
published: true
example: false
link: "https://arxiv.org/abs/2602.13104"
---
We develop a finite-sample, design-based theory for random forests in which each tree is a randomized conditional predictor acting on fixed covariates and the forest is their Monte Carlo average. An exact variance identity separates Monte Carlo error from a covariance floor that persists under infinite aggregation. The floor arises through two mechanisms: observation reuse, where the same training outcomes receive weight across multiple trees, and partition alignment, where independently generated trees discover similar conditional prediction rules. We prove the floor is strictly positive under minimal conditions and show that alignment persists even when sample splitting eliminates observation overlap entirely. The underlying theory extends to any tree-based ensemble with an exchangeable tree-generating mechanism.
