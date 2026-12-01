# L15 optional model-attack notebooks

Two short course adaptations, with supplied code and no required Python edits:

- `L15-label-poisoning.ipynb`: targeted training-label changes on the pinned L14 synthetic network dataset; approximately 15–20 minutes of student work.
- `L15-image-evasion.ipynb`: original, randomly modified and adversarially modified digit images; approximately 10–15 minutes.

Download the chosen file and open it in [Google Colab](https://colab.research.google.com/) through **File → Upload notebook**. Use CPU. No Drive mount or paid model API is needed. A Google account/runtime connection is required for Colab. The files have not been published to a remote repository; do not advertise an unverified one-click GitHub/Colab URL.

Run one cell at a time and stop at each prediction question. Percent-format `.py` files contain matching instructor sources. The lecture's appendix gives the two options; they are follow-up activities, not two extra tasks inside the 80-minute main session.

## Experimental scope

Poisoning changes only labels of brute-force training records. Training configuration, seed, test data, and review capacity remain fixed. Labels and attack-family metadata are excluded from model features. Exact top-100 selection is applied per test day; this differs from the upstream pooled threshold. Results are counts, with the family denominator shown. The activity uses a newly fitted random forest, not the previously saved L14 detector.

Evasion uses scikit-learn's bundled 8×8 digits and a multinomial logistic-regression classifier. The supplied white-box attack adjusts pixels under an explicit bound without retraining. Evaluation includes only initially correct test images. A random-perturbation control uses the same bound. Five visual examples are chosen before observing attack outcomes. The course's existing MNIST slide is a different published experiment.

## Provenance

Inspired by Ali Al Bataineh, [Machine Learning for Cybersecurity](https://aalbata.github.io/machine-learning-for-cybersecurity/), Labs 8a and 7a. The poisoning example adapts the targeted-label mechanism and feature selection; the evasion implementation is a separate small-classifier demonstration. Source teaching content: CC BY 4.0. Source code/data: MIT. Original source licence is included in `UPSTREAM-LICENSE`.

Dataset: [L14 pinned flows.csv](https://raw.githubusercontent.com/aalbata/machine-learning-for-cybersecurity/009634e4f6e414550e79ca704a3164020abd9b03/data/flows.csv). Its SHA-256 is checked before use. Digits: [scikit-learn dataset documentation](https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_digits.html).

Local execution results and package versions are recorded in `verification.json`; `results.html` provides saved outputs for an offline comparison. Colab hosting/runtime execution itself was not tested during this revision.
