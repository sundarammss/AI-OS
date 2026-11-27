# Academic Risk

The academic risk pipeline captures records available at the exam cutoff, fits and evaluates a logistic regression model on completed terms, and publishes End Semester estimates for the dashboards. Published estimates include the factors that contributed most to the model's prediction. [Feature capture](./risk_data.py) · [Model](./risk_model.py) · [CLI](./risk_cli.py)

For the local demo, run `docker compose exec backend python -m app.ml.risk_demo` from the project root with the stack running. It seeds internal marks for demo students and publishes estimates using synthetic training data. [Demo seed](./risk_demo.py)

## Verification

Run `pytest app/tests/test_academic_risk.py` from `backend/`.
