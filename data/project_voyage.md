# Project: Voyage Analytics, Travel MLOps Platform

## Summary
AlmaBetter MLOps capstone with 3 production models served as a Flask REST API in Docker on Kubernetes, with Airflow retraining, Jenkins CI/CD and MLflow. Code: github.com/pranatipradhanwork-alt/travel-mlops

## Flight price regression (data leakage example: a score that was too good)
Random Forest scored R-squared 1.000 on a time split, which looked too good: price was effectively a lookup on route and class. So a Ridge fallback was added for unseen routes, R-squared 0.88. Lesson: a perfect score is a reason to check for leakage, not to celebrate.

## Gender classifier from first name
TF-IDF character n-grams + Logistic Regression, 89.4% accuracy. An instructor typed "abc" and got "male", so input rules were added: digits, symbols or one letter return an error, and names not in a 34,484-name list or with top probability under 0.60 return "uncertain". Retraining with 31,297 world names raised never-seen names from 76.4% to 88.6%, Indian names from 68.5% to 86.8%, and accuracy to 93.1%.

## Hotel recommender
Hybrid recommender (content + popularity), hit@3 of 0.375 versus 0.329 for random.

## MLOps (deployment, data drift monitoring, retraining)
Kubernetes autoscaling 2 to 10 pods (HPA) under load. Weekly Airflow retraining with PSI data-drift checks. Jenkins CI/CD with 24 tests and automatic rollback. MLflow model registry with a @champion alias. Streamlit front end.
