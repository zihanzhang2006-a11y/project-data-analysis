* Synthetic data only. Run from repository root in a fresh session.
import delimited using "examples/paired.csv", varnames(1)
isid id
count if missing(post)
ttest post == pre
