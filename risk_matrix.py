"""Generate a reproducible 5×5 risk matrix and structured assessment outputs."""
import argparse
import csv
import json
import re
from pathlib import Path

FIELDS = ("risk_id", "title", "likelihood", "impact", "owner")
BANDS = ((4, "Low", "#C9E9DA"), (9, "Moderate", "#FAE8A3"),
         (15, "High", "#F9C49A"), (25, "Critical", "#F2A0A1"))
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,31}\Z")

def band(score):
    return next((name, color) for ceiling, name, color in BANDS if score <= ceiling)

def read_risks(path):
    rows, seen = [], set()
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)
        headers = reader.fieldnames or []
        if len(headers) != len(set(headers)):
            raise ValueError("duplicate column headers")
        missing = set(FIELDS) - set(headers)
        if missing:
            raise ValueError("missing columns: " + ", ".join(sorted(missing)))
        for row in reader:
            prefix = f"row {reader.line_num}: "
            if None in row or any(value is None for value in row.values()):
                raise ValueError(prefix + "wrong number of columns")
            fields = {key: row[key].strip() for key in FIELDS}
            for key, value in fields.items():
                if not value:
                    raise ValueError(prefix + key + " is required")
            risk_id = fields["risk_id"]
            if ID.fullmatch(risk_id) is None:
                raise ValueError(prefix + "risk_id must be 1–32 ASCII letters, digits, dots, dashes, or underscores")
            folded = risk_id.casefold()
            if folded in seen:
                raise ValueError(prefix + "duplicate risk_id " + risk_id)
            seen.add(folded)
            for key in ("likelihood", "impact"):
                if fields[key] not in {"1", "2", "3", "4", "5"}:
                    raise ValueError(prefix + key + " must be an integer from 1 to 5")
                fields[key] = int(fields[key])
            fields["score"] = fields["likelihood"] * fields["impact"]
            fields["band"] = band(fields["score"])[0]
            rows.append(fields)
    if not rows:
        raise ValueError("no risks in input")
    return sorted(rows, key=lambda r: (-r["score"], -r["impact"], r["risk_id"].casefold()))

def matrix_of(rows):
    result = {i: {j: [] for j in range(1, 6)} for i in range(1, 6)}
    for r in rows:
        result[r["likelihood"]][r["impact"]].append(r["risk_id"])
    return result

def heatmap(cells, path, count):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.patches import Patch, Rectangle

    fig, ax = plt.subplots(figsize=(11, 8.5), facecolor="#F7F9FC")
    fig.subplots_adjust(left=.14, right=.95, top=.83, bottom=.20)
    fig.text(.14, .927, "AI Risk Assessment Matrix", fontweight="bold", fontsize=24, color="#16283C")
    fig.text(.14, .885, f"{count} risks  |  Likelihood × Impact  |  5 × 5 scoring model", fontsize=12, color="#43566C")
    for likelihood, by_impact in cells.items():
        for impact, ids in by_impact.items():
            score = likelihood * impact
            name, color = band(score)
            x, y = impact, likelihood
            ax.add_patch(Rectangle((x-.5,y-.5), 1, 1, facecolor=color, edgecolor="white", linewidth=2))
            ax.text(x-.43, y+.38, f"{score}  {name}", ha="left", va="top", fontsize=9, color="#233648")
            if ids:
                ax.text(x, y+.10, f"{len(ids)} {'risk' if len(ids)==1 else 'risks'}", ha="center", fontweight="bold", fontsize=11, color="#16283C")
                preview = "\n".join(i if len(i)<=21 else i[:19]+"…" for i in ids[:2])
                if len(ids)>2:
                    preview += f"\n+{len(ids)-2} more"
                ax.text(x,y-.04,preview,ha="center",va="top",fontsize=8,color="#24374A")
    ax.set(xlim=(.5,5.5), ylim=(.5,5.5), xticks=range(1,6), yticks=range(1,6), xlabel="Impact (1–5)", ylabel="Likelihood (1–5)")
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(length=0, pad=8, colors="#233648")
    fig.legend(handles=[Patch(color=color,label=name) for _,name,color in BANDS], loc="lower center", bbox_to_anchor=(.545,.06), ncol=4, frameon=False)
    fig.text(.14,.035,"Cell labels show score and risk band; see the CSV or JSON for every risk ID.", fontsize=9,color="#43566C")
    fig.savefig(path, dpi=150, facecolor=fig.get_facecolor())
    plt.close(fig)

def safe_csv(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="CSV containing risk_id,title,likelihood,impact,owner")
    parser.add_argument("--out", type=Path, default=Path("output"))
    args = parser.parse_args()
    try:
        risks = read_risks(args.input)
        cells = matrix_of(risks)
        args.out.mkdir(parents=True, exist_ok=True)
        heatmap(cells, args.out/"risk_matrix.png", len(risks))
        report = {"schema_version": "1.0", "formula": "likelihood * impact",
                  "risk_count": len(risks), "average_score": sum(r["score"] for r in risks) / len(risks),
                  "band_thresholds": {name: ceiling for ceiling,name,_ in BANDS},
                  "band_counts": {name: sum(r["band"] == name for r in risks) for _,name,_ in BANDS},
                  "matrix": cells, "risks": risks}
        with (args.out/"prioritized_risks.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=[*FIELDS, "score", "band"], lineterminator="\n")
            writer.writeheader()
            writer.writerows({k: safe_csv(v) for k,v in r.items()} for r in risks)
        (args.out/"risk_matrix.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2, f"error: {error}\n")
    except ModuleNotFoundError as error:
        parser.exit(3, f"dependency unavailable: {error}. Install requirements.txt.\n")
    print(f"Wrote PNG, CSV, and JSON for {len(risks)} risks to {args.out}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
