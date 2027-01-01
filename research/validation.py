"""Synthetic 2D validation baseline; not a resource estimator."""
from math import isfinite, sqrt

def validate_section(samples):
    """Hold out entire x columns (synthetic vertical drillholes).
    Predict from the nearest remaining column at the same depth.
    """
    columns = {}
    for x, z, grade in samples:
        if not all(map(isfinite, (x, z, grade))) or grade < 0:
            raise ValueError("Invalid sample")
        col = columns.setdefault(x, {})
        if z in col:
            raise ValueError("Duplicate coordinate")
        col[z] = grade
    if len(columns) < 2:
        raise ValueError("At least two drillholes required")
    errors = []
    folds = []
    for x in sorted(columns):
        fold = []
        for z, grade in sorted(columns[x].items()):
            candidates = [other for other in columns if other != x and z in columns[other]]
            if not candidates:
                raise ValueError("No training sample at held-out depth")
            nearest = min(candidates, key=lambda other: (abs(other-x), other))
            fold.append(columns[nearest][z] - grade)
        errors.extend(fold)
        folds.append({"x_m": x, "samples": len(fold),
                      "mae": sum(map(abs, fold))/len(fold)})
    return {"samples": len(errors), "drillholes": len(columns),
            "mae": sum(map(abs, errors))/len(errors),
            "rmse": sqrt(sum(e*e for e in errors)/len(errors)),
            "bias": sum(errors)/len(errors), "folds": folds}
