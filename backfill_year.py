import os
import subprocess
import sys
import pandas as pd
from gdelt_bulk import harvest_gdelt_gkg_year

def backfill_year_gdelt(year: int) -> None:
    """Fetches uncapped GDELT GKG records for `year`, merges into `data/YYYY-MM.csv`, and pushes."""
    os.makedirs("data", exist_ok=True)
    df = harvest_gdelt_gkg_year(year, sample_every_n=2)
    if df.empty:
        print(f"No GDELT records extracted for {year}.")
        return

    df["_ym"] = df["Published Date"].astype(str).str.slice(0, 7)
    subprocess.run(["git", "pull", "--rebase", "origin", "main"], check=False)

    for ym, grp in df.groupby("_ym"):
        if len(ym) != 7 or not ym.startswith(str(year)):
            continue
        out_path = f"data/{ym}.csv"
        clean_grp = grp.drop(columns=["_ym"])
        if os.path.exists(out_path) and os.path.getsize(out_path) > 0:
            old_df = pd.read_csv(out_path)
            combined = pd.concat([old_df, clean_grp], ignore_index=True)
        else:
            combined = clean_grp

        combined = combined.drop_duplicates(subset=["Headline", "Published Date"])
        combined = combined.sort_values(by="Published Date", ascending=False).reset_index(drop=True)
        combined.to_csv(out_path, index=False)
        print(f"Saved {out_path} ({len(combined):,} total rows)")

    subprocess.run(["git", "add", "data/*.csv"], check=False)
    subprocess.run(["git", "commit", "-m", f"chore(data): GDELT GKG bulk backfill {year}"], check=False)
    subprocess.run(["git", "push", "origin", "main"], check=False)

if __name__ == "__main__":
    target_yr = int(sys.argv[1]) if len(sys.argv) > 1 else 2024
    backfill_year_gdelt(target_yr)
