# %% [markdown]
# # Image Evasion
# CSCI 4178 · Optional paired activity · approximately 10–15 minutes
# 
# Run supplied cells in order in a default Colab CPU runtime. No code editing or gradient derivation is required. Open this `.ipynb` using **Colab → File → Upload notebook**.
# 
# A small classifier recognizes handwritten digits. The attack changes the image while keeping the trained model fixed. Compare the original, random changes and deliberately selected changes.
# 
# This course example is inspired by [Al Bataineh Lab 7a](https://aalbata.github.io/machine-learning-for-cybersecurity/unit-07/index.html). It uses scikit-learn's bundled **8 × 8 digit dataset** and a logistic-regression classifier, rather than the reference's MNIST neural network. There is no dataset download or GPU requirement. [Dataset documentation](https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_digits.html).

# %%
#@title 1. Train the supplied digit classifier
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression

digits = load_digits()
X_train, X_test, y_train, y_test = train_test_split(digits.data / 16.0, digits.target, test_size=0.3, random_state=17, stratify=digits.target)
model = LogisticRegression(C=5.0, max_iter=2000).fit(X_train, y_train)
prediction = model.predict(X_test)
correct = prediction == y_test
X_base, y_base = X_test[correct].copy(), y_test[correct].copy()
weights_before = model.coef_.copy()
print(f"Correct original predictions: {correct.sum()} / {len(y_test)} test images")
print(f"Attack evaluation uses these {len(y_base)} initially correct images only.")
fig, axes = plt.subplots(1, 5, figsize=(10, 2.5))
for i, ax in enumerate(axes):
    ax.imshow(X_base[i].reshape(8,8), cmap="gray", vmin=0, vmax=1)
    ax.set_title(f"Label {y_base[i]} / prediction {model.predict(X_base[i:i+1])[0]}", fontsize=9)
    ax.axis("off")
fig.tight_layout(); plt.show()


# %% [markdown]
# ## Attack and random-change control
# Pixel brightness is represented from 0 to 1. The attack can change each pixel by at most 0.05, 0.10 or 0.20, depending on the condition. These are limits on pixel changes, not guarantees of invisibility.
# 
# **Pause:** Predict whether random changes and attack-selected changes will have the same effect. Then run the supplied comparison. The attack function is implementation detail; you do not need to explain its mathematics.

# %%
#@title 2. Compare random changes and attack-selected changes
# Supplied white-box iterative attack on a multinomial linear classifier.
# The model is never fitted or updated in this function.
def attack(original, labels, limit, steps=20):
    changed = original.copy()
    target = np.eye(len(model.classes_))[labels]
    for _ in range(steps):
        gradient = (model.predict_proba(changed) - target) @ model.coef_
        changed += (limit / 5) * np.sign(gradient)
        changed = np.minimum(np.maximum(changed, original-limit), original+limit)
        changed = np.clip(changed, 0, 1)
    assert np.max(np.abs(changed-original)) <= limit + 1e-8
    return changed

rows, attacked_images = [], {}
for limit in [0.05, 0.10, 0.20]:
    random_images = np.clip(X_base + np.random.default_rng(17).uniform(-limit, limit, X_base.shape), 0, 1)
    crafted = attack(X_base, y_base, limit)
    attacked_images[limit] = crafted
    rows.append({"pixel_change_limit": limit, "random_changed_predictions": int((model.predict(random_images) != y_base).sum()), "attack_changed_predictions": int((model.predict(crafted) != y_base).sum()), "images_evaluated": len(y_base)})
comparison = pd.DataFrame(rows)
print(comparison.to_string(index=False))
assert np.array_equal(weights_before, model.coef_), "The deployed classifier must remain unchanged."
fig, ax = plt.subplots(figsize=(8,4))
x = np.arange(len(rows))
ax.bar(x-.18, comparison.random_changed_predictions, width=.36, label="Random changes", color="#43566a")
ax.bar(x+.18, comparison.attack_changed_predictions, width=.36, label="Attack-selected changes", color="#a54339")
ax.set_xticks(x, comparison.pixel_change_limit)
ax.set(xlabel="Maximum permitted change per pixel", ylabel="Changed predictions", ylim=(0,len(y_base)))
ax.legend(); fig.tight_layout(); plt.show()


# %% [markdown]
# ## Visual inspection
# The next cell shows five examples at the middle setting. They are the first five initially correct test images, selected **before** checking attack success. An unchanged prediction is therefore possible.
# 
# Compare what you can recognize with the model's prediction. Decide whether the modified images still represent the original digits; the numerical pixel limit cannot decide that for you.

# %%
#@title 3. Inspect original and modified images
crafted = attacked_images[0.10]
fig, axes = plt.subplots(2,5,figsize=(10,4.5))
for col in range(5):
    for row, images in enumerate([X_base, crafted]):
        axes[row,col].imshow(images[col].reshape(8,8), cmap="gray", vmin=0, vmax=1)
        label = model.predict(images[col:col+1])[0]
        axes[row,col].set_title(f"Prediction: {label}")
        axes[row,col].set_xticks([]); axes[row,col].set_yticks([])
axes[0,0].set_ylabel("Original")
axes[1,0].set_ylabel("Modified")
fig.tight_layout(); plt.show()


# %% [markdown]
# ## Interpretation
# 1. Did the trained model or the input images change?
# 2. Compare random and attack-selected changes under the same permitted pixel limit.
# 3. Which modified digits remain recognizable? Which are ambiguous?
# 4. What additional constraint would matter for an email or malware sample?
# 
# The attacker in this demonstration has access to the classifier's parameters. This is not evidence of a successful attack against a remote vision service. The result table uses only initially correct test images; the printed denominator makes that selection explicit. Random changes are a control, not a competing optimized attack. No claim of imperceptibility or universal transfer is made.
