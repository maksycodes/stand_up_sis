# Risk-adaptive review: synthetic feasibility demonstration

Python 3.10+; the policy module and its tests use only the standard library.

Run from this directory:

    python -m unittest -v
    python policy.py

Optional statistical demonstration (requires numpy and scikit-learn):

    python model_demo.py

The policy receives a supplied provisional score; it does not compute one. The optional model is a separate synthetic experiment, not connected to the policy. Its simulated severity is not an actual LLM finding. All recommendations are inert data, not CI/CD actions. No LLM, database, cloud service, or repository is connected. Existing policy is represented by a constant output field; the test verifies that field, not real branch protection. The test suite does not establish production safety or predictive accuracy. The synthetic model fits on training data, calibrates on separate data, and evaluates on held-out data; synthetic relationships are assumed, not empirical. Use real approved data and chronological splits for any later production study.

For assessment: independently inspect, adapt, rerun and explain the code, and disclose AI assistance according to university rules. The captured test results and scenario output are genuine local runs of these files. 
