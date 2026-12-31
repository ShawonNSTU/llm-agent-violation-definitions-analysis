# Labels of 30 recorded calls

`labels.csv` holds the labels and reasons of a colleague of the first author, who was not one of the three raters and is not an author. `key.csv` holds the verdicts of the reference rules. `sample.py` drew the calls, and `python score.py labels.csv key.csv` compares the two. `one_modify_per_order.py` counts the retail calls that depend on the reading of "can only be called once per order".
