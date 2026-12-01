# What each stage shows

A short explanation of every stage of the detector-comparison activity, and the number that
makes the point. Every figure below came from a run of the course notebook on **26 November 2026**
with the fixed seed the notebook uses, so you should see the same values. Timings depend on the
machine and will not match exactly.

The data is synthetic: simulated connection records over 14 days at two sites. A row is one
connection, not a whole incident. These results illustrate how to evaluate a detector. They are not
a product recommendation.

---

## Stage 0. Setup

**What it shows:** the split is by time, not at random. The models learn from days 0 to 9 and are
scored on days 10 to 13, which they never saw.

**The numbers:** 26,275 training records holding 608 attacks, and 10,495 test records holding 432
attacks, after exact duplicates are removed. The 15 recorded columns become 24 numeric features.

**The point worth noticing before any model runs:** the attack rate is **2.31% in training and
4.12% in testing**. The test period is nearly twice as attack-heavy as the period the models
learned from. The world a detector is judged in is not the world it learned, and you can see that
here before a single model is trained.

---

## Stage 1. Predict

**What it shows:** nothing yet, on purpose. You write down which model you expect to win, and why.

**Why it is a stage at all:** a measurement only teaches you something if it can contradict
something. Most people pick the random forest, and here the random forest does win. The reason
usually given, that combining many trees is simply better, is not what the next stage shows. What
it shows is that the gaps between the top models are small enough to be unconvincing.

---

## Stage 2. Compare the detectors

**What it shows:** a ranking of seven detectors by average precision, how uncertain that ranking
is, and what each model costs in time.

**The numbers, average precision on the test days:**

| Model | AP | 95% bootstrap interval |
| --- | --- | --- |
| Random forest | 0.692 | [0.651, 0.729] |
| Gradient boosting | 0.644 | [0.603, 0.682] |
| SVM, RBF kernel | 0.613 | |
| k-nearest neighbours | 0.571 | |
| Logistic regression | 0.518 | [0.468, 0.561] |
| Decision tree | 0.495 | [0.451, 0.545] |
| Gaussian naive Bayes | 0.310 | [0.268, 0.351] |

**Three things to take from it.**

AP measures how well attacks concentrate near the top of a ranked queue. It is not accuracy. At a
4.1% attack rate, a model that calls everything normal is 95.9% accurate and useless.

The forest beats boosting by 0.048, and their intervals overlap. So do logistic regression and the
decision tree, which differ by 0.023. A gap smaller than the bars is not yet a finding. The
intervals also resample the same four days, so they say nothing about next month or another site.

The timing columns disagree with each other. k-nearest neighbours trains in about 0.001 seconds and
then takes about 0.196 seconds to score the test records. Logistic regression trains in about 0.33
seconds and scores in a time too small to measure. A detector that retrains nightly but scores
traffic continuously cares about the second column, and the cheapest model to train is the most
expensive to run.

---

## Stage 3. The team's alert budget

**What it shows:** that the model is not what limits this detection system. Capacity is.

**The arithmetic:** the team investigates the 20 highest-scoring records each day, and cannot carry
unused capacity into the next day. Four days at 20 alerts is **80 alerts**. There are **432 attack
records**. Even a perfect ranking that spends every alert on an attack reaches

```
80 / 432 = 0.185
```

**The measurement:** **four of the seven models sit exactly on 0.185**, so their APs of 0.692,
0.644, 0.613 and 0.571 become indistinguishable at this budget. Every slot is already filled with
an attack. A better ranking cannot do better than full.

**What more budget buys:** at 100 alerts a day the forest reaches **0.600 recall**, roughly 258 of
the 432 attacks. Five times the alerts bought **3.24 times** the attacks, not five times. The 320
additional alerts caught about 178 more attacks, an incremental precision of **0.559**. The extra
alerts come from further down the queue, where only a little over half are real.

**The sentence to leave with:** below the ceiling, buy analyst hours. Above it, buy a better model.
Knowing which side you are on is the point of this stage.

---

## Stage 4. A shared blind spot

**What it shows:** that a single headline number can hide an entire family of attacks.

**The numbers, recall by family at 100 alerts per day:**

| Model | scan | bruteforce | dos | exfil | c2beacon |
| --- | --- | --- | --- | --- | --- |
| Random forest | 1.00 | 0.94 | 0.98 | 0.97 | **0.08** |
| Gradient boosting | 1.00 | 0.96 | 0.96 | 0.94 | **0.00** |
| SVM | 0.99 | 0.95 | 0.98 | 0.94 | **0.04** |
| k-nearest neighbours | 0.99 | 0.93 | 0.98 | 0.88 | **0.00** |
| Logistic regression | 0.91 | 0.76 | 0.92 | 0.48 | **0.01** |
| Decision tree | 0.88 | 0.86 | 0.94 | 0.76 | **0.00** |
| Gaussian naive Bayes | 0.84 | 0.73 | 0.73 | 0.32 | **0.00** |

Command-and-control beaconing is **180 of the 432 test attacks, 42% of them**, and no model catches
a meaningful share of it. The forest's respectable 0.600 overall recall is almost entirely the
other 252 attacks. The biggest family in the test period is the one that is missed.

**Why it is missed.** The training days contain **zero** c2beacon records. The test days contain
**180**. Run the same features and the same forest on beacon against normal traffic inside the
later period, with five-fold cross-validation, and it reaches **AP 0.823, fold standard deviation
0.018**, against a 1.76% positive rate.

**So the cause is missing labels, not missing measurements.** The recorded columns carry enough
information about this family. The learner had never been shown one.

**The limit of that diagnostic, which matters:** it is an easier task than the original. It compares
one family against normal traffic, inside a single period, with shuffled folds. The 0.823 is a
diagnostic, not a forecast of what retraining would achieve on future days. It also does not prove
that missing labels are the only cause. A model can sometimes catch an unseen family that shares
features with known ones, and there is no guarantee either way.

**And the uncomfortable part:** nothing in the alert stream would have told the team this family
existed. A quiet queue is not evidence of a quiet network.

---

## Stage 5. Optional extras

**5a. Which features actually help?** A column of pure random numbers is added to the data. By
importance measured on training data it scores **0.016 and ranks 14th of 25 features**. By
permutation importance measured on held-out data it scores **0.0004**. The forest used random noise
to memorise training examples. Importance measured on the data a model learned from rewards
memorisation, so it is the wrong evidence for whether a feature is useful.

**5b. Learning patterns or memorising examples?** Decision tree, training AP against test AP:
depth 1 gives **0.309 / 0.247**, depth 6 gives **0.892 / 0.520**, depth 20 gives **1.000 / 0.458**.
Perfect on the days it learned from, and worse than depth 6 on later days. Note also that reading
depth 6 off this graph spends the test set on a choice, which means it is no longer an independent
test. Choose on validation days, then evaluate on untouched ones.

**5c. What shape does each model draw?** Two features only, so the decision surface can be drawn.
The tree makes rectangular steps, k-nearest neighbours follows local clumps of examples, the RBF
SVM makes smooth curves, naive Bayes makes broad elliptical regions. A two-feature picture explains
a mechanism. It does not explain a model's full score across all 24 features.

**5d. One neighbour or many?** k = 1 gives **AP 0.456 with 2 distinct scores**. k = 25 gives
**0.571 with 26**. k = 200 gives **0.544 with 134**. With one neighbour the vote is only 0 or 1, so
almost every record ties and the queue cannot be ordered at all. More neighbours add resolution,
then start smoothing away the local structure that was carrying the signal.

---

## The four lines to leave with

1. **Ranking:** the random forest had the highest AP at 0.692. The gap to gradient boosting at
   0.644 sits inside the uncertainty bars, so it is not yet a finding.
2. **Capacity:** at 20 alerts a day, recall cannot exceed 80 / 432 = 0.185, and four models already
   sit on it. The limit is the team's capacity, not the model.
3. **Coverage:** c2beacon is 42% of the test attacks and is caught at 0.08 or below. Training
   contained none of it, and the same features reach AP 0.823 once examples are supplied, so the
   cause is missing labels.
4. **Next step:** collect independently investigated examples of the missed attacks, evaluate on
   later untouched days, and monitor misses by family rather than only the total alert count.
