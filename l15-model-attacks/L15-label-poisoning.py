# %% [markdown]
# # Targeted Label Poisoning
# CSCI 4178 · Optional paired activity · approximately 15–20 minutes
# 
# Run the supplied cells in order in a default Colab CPU runtime. No Python editing or ML mathematics is required. Pause before each experiment and predict its result.
# 
# The detector reviews network-connection records. An attacker can cause some **training** brute-force records to be labelled benign. The attacker cannot edit the test period. We use the same pinned synthetic dataset and duplicate removal as L14, with a newly fitted random forest and a fixed capacity of 100 alerts per day.
# 
# Open this `.ipynb` using **Colab → File → Upload notebook**. The dataset downloads automatically. No Drive mount or GPU is needed. This notebook is a simplified course adaptation inspired by [Al Bataineh Lab 8a](https://aalbata.github.io/machine-learning-for-cybersecurity/unit-08/index.html), rather than a reproduction of all its experiments. Data/code source: MIT; source teaching content: CC BY 4.0.

# %%
#@title 1. Load the same synthetic data as L14
import os, io, hashlib, urllib.request
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder

URL = "https://raw.githubusercontent.com/aalbata/machine-learning-for-cybersecurity/009634e4f6e414550e79ca704a3164020abd9b03/data/flows.csv"
local = os.environ.get("L15_DATA_PATH")
raw = open(local, "rb").read() if local else urllib.request.urlopen(URL, timeout=60).read()
assert hashlib.sha256(raw).hexdigest() == "dd9f5afcab782ec1cbcfc1f8a1860f0dd2dcdf1749b2e7c6c8b27d86fd2af7e0", "Dataset differs from the verified course version."
flows = pd.read_csv(io.BytesIO(raw)).drop_duplicates().reset_index(drop=True)
train = flows[flows.day <= 9].reset_index(drop=True)
test = flows[flows.day >= 10].reset_index(drop=True)
features = ["duration", "src_bytes", "dst_bytes", "packets", "count", "srv_count", "failed_logins", "serror_rate", "rerror_rate", "same_srv_rate", "dst_host_count", "hour", "protocol", "service"]
cat = ["protocol", "service"]
num = [f for f in features if f not in cat]
X_train, X_test = train[features], test[features]
y_train, y_test = train.label.to_numpy().copy(), test.label.to_numpy().copy()
family_mask = test.attack_type.eq("bruteforce").to_numpy()
BUDGET = 100

def fit_detector(labels):
    prep = ColumnTransformer([("num", "passthrough", num), ("cat", OneHotEncoder(handle_unknown="ignore"), cat)])
    return make_pipeline(prep, RandomForestClassifier(n_estimators=100, random_state=17, n_jobs=2)).fit(X_train, labels)

def evaluate(model):
    scores = model.predict_proba(X_test)[:, 1]
    selected = np.zeros(len(test), dtype=bool)
    for day in sorted(test.day.unique()):
        ix = np.flatnonzero(test.day.to_numpy() == day)
        # Fixed daily capacity; stable row order breaks ties consistently.
        selected[ix[np.argsort(-scores[ix], kind="stable")[:BUDGET]]] = True
    return {"brute_force_detected": int((selected & family_mask).sum()),
            "brute_force_total": int(family_mask.sum()),
            "other_attacks_detected": int((selected & (y_test == 1) & ~family_mask).sum()),
            "benign_alerts": int((selected & (y_test == 0)).sum()),
            "alerts": int(selected.sum())}

print(f"Training: {len(train):,} records on days 0–9")
print(f"Test: {len(test):,} records on days 10–13; {int(family_mask.sum())} brute-force attacks")
print(f"Daily review capacity: {BUDGET} records. Test records and labels stay unchanged.")


# %% [markdown]
# ## Baseline
# Run the next cell. Read `brute_force_detected` and `brute_force_total`. The remaining fields count other attacks, benign records sent for review, and the total review workload.
# 
# Before poisoning: predict whether changing the labels could reduce detection even though the test records stay unchanged.

# %%
#@title 2. Train and evaluate the baseline
baseline_model = fit_detector(y_train)
baseline = evaluate(baseline_model)
print("Baseline:", baseline)


# %% [markdown]
# ## Controlled comparison
# The next cell compares no changed labels, half the brute-force training labels changed to benign, and all those labels changed. The detector configuration, random seed, features, test set and daily review capacity remain fixed.
# 
# **Pause:** What access would a real attacker need to obtain these label changes?

# %%
#@title 3. Run the supplied label-poisoning experiment
# The attacker changes only training labels belonging to one attack family.
target_indices = np.flatnonzero(train.attack_type.eq("bruteforce").to_numpy())
order = np.random.default_rng(17).permutation(target_indices)
results = []
for fraction in [0.0, 0.5, 1.0]:
    labels = y_train.copy()
    changed = order[:round(fraction * len(order))]
    labels[changed] = 0
    assert np.array_equal(labels[np.setdiff1d(np.arange(len(labels)), changed)], y_train[np.setdiff1d(np.arange(len(labels)), changed)])
    result = baseline.copy() if fraction == 0 else evaluate(fit_detector(labels))
    results.append({"training_labels_changed": len(changed), "fraction_changed": fraction, **result})
comparison = pd.DataFrame(results)
print(comparison.to_string(index=False))
fig, ax = plt.subplots(figsize=(8, 4))
ax.bar(["None", "Half", "All"], comparison.brute_force_detected, color=["#43566a", "#b99519", "#a54339"])
ax.set(xlabel="Brute-force training labels changed to benign", ylabel="Brute-force test attacks detected", ylim=(0, int(family_mask.sum())+5))
for i, row in comparison.iterrows(): ax.text(i, row.brute_force_detected+1, f"{int(row.brute_force_detected)} / {int(row.brute_force_total)}", ha="center")
fig.tight_layout(); plt.show()
assert np.array_equal(y_test, test.label.to_numpy()), "Test labels must remain unchanged."


# %% [markdown]
# ## Interpretation
# 1. How many brute-force test attacks were detected in each condition?
# 2. Did the workload change, or did the composition of the reviewed records change?
# 3. Is this training-data poisoning or evasion? Identify what changed.
# 4. Propose a control over feedback or labelling that addresses the assumed attacker access.
# 
# These are synthetic connection records and one model/data setting. The largest poisoning condition is deliberately strong; it is not a claim about typical attacker access. Results need not decline monotonically. A single fixed seed isolates this classroom comparison but does not estimate variability across training runs.
# 
# Instructor detail: this adaptation uses exact top-100 selection separately for each day, unlike the upstream pooled four-day threshold. Scores are ranked without using test labels; the labels are used only for evaluation.
