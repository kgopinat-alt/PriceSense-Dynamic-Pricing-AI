# PriceSense — Dynamic Pricing AI

Hotel Pricing Decision Support

Carnegie Mellon University
Tepper School of Business

## Business Objective

PriceSense supports hotel revenue managers in
evaluating room prices using machine learning
demand forecasts and capacity-constrained
revenue optimization.

## Application Features

- Interactive business scenarios
- Custom demand and pricing assumptions
- Recommended room price
- Simulated incremental revenue impact
- Inventory-constrained pricing optimization
- Benchmark comparison
- Forecast uncertainty and model limitations
- Input validation and human approval requirements

## Forecasting Model

- Selected model: Random Forest D
- Hotel scope: City Hotel
- Forecast horizon: 30 days
- Reporting lag: 45 days
- Held-out MAE: approximately 8.15 rooms
- Historical empirical forecast coverage: 78.49%

## Installation

pip install -r requirements.txt

## Run Application

streamlit run app.py

## Streamlit Community Cloud

Upload the application directory contents to GitHub.
Select app.py as the application entry point.

Use a Python version compatible with the exported
model and pinned dependencies.

## Important Limitations

Price elasticity and hotel capacity are assumed
business inputs rather than causally estimated
parameters.

Revenue improvements are simulated, not guaranteed.

Under default elasticity and nonbinding inventory,
the optimization can produce results equivalent
to a uniform maximum-discount strategy.

Historical forecast coverage does not guarantee
future coverage.

PriceSense is an academic decision-support
prototype. Human pricing approval is required.
Automatic price execution is not authorized.