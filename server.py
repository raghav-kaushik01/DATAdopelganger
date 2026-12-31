"""Serves screen1/ and runs the Stage 4 brain on a launched product.
Run from the project root:  python server.py   ->  http://localhost:8080
"""
import json, math, sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "stage-4" / "scripts"))
import run_stage4 as brain  # also adds stage-2 and stage-4 to sys.path
from business.pricing import customer_elasticity
from business.scenarios import run_scenario
brain.customer_elasticity, brain.run_scenario = customer_elasticity, run_scenario

# ASSUMPTION (not from the brain): share of customers who would try a free product.
MAX_TRIAL_RATE = 0.25

print("Preparing synthetic population (first start takes a while)...")
POP = brain.segment_population(brain.build_synthetic_population(5000), method="kmeans", n_clusters=5)
AT_RISK = brain.predict_churn_risk(POP, brain.train_churn_models(POP))
ELASTICITY = brain.customer_elasticity(POP)  # negative numbers


def evaluate(d):
    num = lambda k, default=0.0: float(d.get(k) if d.get(k) not in (None, "") else default)
    discount = min(max(num("discount"), 0), 100) / 100
    price = max(num("price"), 0) * (1 - discount)
    marketing = min(max(num("marketing", 1), 0.5), 5)
    retention = min(max(num("retention"), 0), 1)
    sub_price = max(num("subscription"), 0)
    segment = d.get("segment", "")

    spend = POP["spend_per_order"].astype(float).clip(lower=1)
    lift = 1 + 0.15 * math.log2(marketing)  # same marketing rule as scenarios.py
    prob = [min(1.0, MAX_TRIAL_RATE * math.exp(e * price / s) * lift) for e, s in zip(ELASTICITY, spend)]
    work = POP.assign(p=prob)
    groups = work.groupby("segment_label")["p"].agg(["count", "sum", "mean"])
    segments = [{"name": str(n), "customers": int(r["count"]), "buyers": round(r["sum"]),
                 "rate": round(float(r["mean"]), 4), "revenue": round(r["sum"] * price),
                 "target": n == segment} for n, r in groups.iterrows()]
    buyers = sum(prob)

    out = {"product": d.get("product") or "Your product", "price": round(price, 2),
           "buyers": round(buyers), "population": len(POP), "rate": round(buyers / len(POP), 4),
           "revenue": round(buyers * price), "segments": segments,
           "churn": None, "discount": None, "subscription": None}

    if (POP["segment_label"] == segment).any():
        r = brain.simulate_retention(AT_RISK, "discount", retention, target_segment=segment)
        out["churn"] = r
        if discount:
            out["discount"] = brain.simulate_discount(POP, segment, discount)
    if sub_price and round(buyers):
        out["subscription"] = brain.simulate_subscription(POP.head(round(buyers)), sub_price)

    # Only the change relative to baseline is reported.
    base = brain.run_scenario(AT_RISK, {}, 50)["revenue"]
    new = brain.run_scenario(AT_RISK, {"marketing_multiplier": marketing}, 50)["revenue"]
    out["marketing_lift"] = {k: round((new[k] / base["mean"] - 1) * 100, 2)
                             for k in ("mean", "ci95_low", "ci95_high")}
    return out


class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/api/results":
            return self.send_error(404)
        try:
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            status, result = 200, evaluate(body)
        except Exception as exc:
            status, result = 500, {"error": str(exc)}
        payload = json.dumps(result, default=float).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    print("Open http://localhost:8080")
    ThreadingHTTPServer(("127.0.0.1", 8080), partial(Handler, directory=str(ROOT / "screen1"))).serve_forever()
