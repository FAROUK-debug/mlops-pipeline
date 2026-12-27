"""Compare models with 5-fold cross-validation repeated 5 times. Run: python -m src.compare_models
Uses only the training part: the test set must not help choose the model."""
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.model_selection import RepeatedStratifiedKFold, cross_validate
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from src import ROOT, TARGET, load_params
from src.data.preprocess import clean
from src.data.split import split
from src.train import build_model

if __name__ == "__main__":
    p = load_params()
    train_df, _ = split(clean(pd.read_csv(ROOT / "data" / "dataset.csv"), p["preprocess"]), p["split"])
    models = {}
    for w in (1, 2):  # 2 = missing a sick patient costs twice as much, the same rule for every model
        weights = {0: 1, 1: w}
        models |= {
            f"logistic regression C=1 sick_weight={w}": build_model({"C": 1, "sick_weight": w, "max_iter": 1000}),
            f"logistic regression C=0.03 sick_weight={w}": build_model({"C": 0.03, "sick_weight": w, "max_iter": 1000}),
            f"SVM sick_weight={w}": make_pipeline(StandardScaler(), SVC(C=0.5, class_weight=weights)),
            f"random forest sick_weight={w}": RandomForestClassifier(300, min_samples_leaf=5, class_weight=weights, random_state=0, n_jobs=-1),
            f"extra trees sick_weight={w}": ExtraTreesClassifier(300, min_samples_leaf=5, class_weight=weights, random_state=0, n_jobs=-1),
            f"gradient boosting sick_weight={w}": HistGradientBoostingClassifier(learning_rate=0.05, class_weight=weights, random_state=0),
        }
    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=5, random_state=0)
    scoring = ["accuracy", "recall", "precision", "f1"]
    rows = {}
    for name, model in models.items():
        scores = cross_validate(model, train_df.drop(columns=TARGET), train_df[TARGET], cv=cv, scoring=scoring)
        rows[name] = {s: scores[f"test_{s}"].mean() for s in scoring}
    print(pd.DataFrame(rows).T.round(3).to_string())
