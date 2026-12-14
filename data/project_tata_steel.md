# Project: Tata Steel Machine Failure Prediction

## Summary
Predictive maintenance on 136,429 machine records where only 1.57% are failures (heavily imbalanced). Python, pandas, NumPy, scikit-learn, Matplotlib, Seaborn, Streamlit. Code: github.com/pranatipradhanwork-alt/Tata_Steel_machine_failure_predict

## Handling imbalance and leakage
Removed columns that leaked the outcome (they were recorded after the failure). Trained a class-weighted Random Forest so the rare failure class counts more. Accuracy is useless here (always predicting "no failure" gives 98.4%), so the main metric was average precision.

## Results and threshold tuning
Average precision 0.415 versus a 0.016 baseline, about 26x better. Tuned the decision threshold instead of using 0.5: catches 61.9% of failures at 41.6% precision, a trade-off chosen because missing a failure costs more than an extra inspection. Deployed as a Streamlit app.
