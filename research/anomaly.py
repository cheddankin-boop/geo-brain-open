"""Screen out-of-fold residuals; flags are not grounds for deleting samples."""
from math import isfinite
from statistics import median

def screen(rows, threshold=3.5):
    """Rows: sample_id, drillhole_id, observed, predicted.
    Predictions must be generated with the entire drillhole held out.
    """
    if not isfinite(threshold) or threshold <= 0:
        raise ValueError("Invalid threshold")
    rows = list(rows)
    if len(rows) < 5:
        return {"status": "insufficient_data", "anomalies": []}
    ids = set()
    residuals = []
    for row in rows:
        sid = row["sample_id"]
        if sid in ids or not row["drillhole_id"]:
            raise ValueError("Duplicate sample or missing drillhole")
        ids.add(sid)
        a, b = row["observed"], row["predicted"]
        if not all(map(isfinite, (a,b))) or min(a,b)<0:
            raise ValueError("Invalid grade")
        residuals.append(a-b)
    center = median(residuals)
    mad = median(abs(r-center) for r in residuals)
    if mad == 0:
        return {"status":"zero_mad", "median_bias":center, "anomalies":[]}
    flags=[]
    for row, residual in zip(rows,residuals):
        score=0.67448975*(residual-center)/mad
        if abs(score)>=threshold:
            flags.append(dict(row,residual=residual,robust_score=score,
                direction="underprediction" if residual>0 else "overprediction"))
    return {"status":"ok","median_bias":center,"mad":mad,
            "anomalies":sorted(flags,key=lambda x:abs(x["robust_score"]),reverse=True)}
