import calendar
from datetime import date, timedelta
import os
import subprocess
import sys
import pandas as pd
from media_scanner import harvest_media_batch

def backfill_year_daily(year: int) -> None:
    """Harvests every single day of `year` (1-day slices) and pushes `data/YYYY-MM.csv`."""
    os.makedirs("data", exist_ok=True)
    for month in range(1, 13):
        last_day = calendar.monthrange(year, month)[1]
        ym = f"{year}-{month:02d}"
        out_path = f"data/{ym}.csv"
        month_frames = []

        print(f"=== Starting Daily Harvest for {ym} ({last_day} days) ===")
        for day in range(1, last_day + 1):
            cur_dt = date(year, month, day)
            next_dt = cur_dt + timedelta(days=1)
            day_df = harvest_media_batch(cur_dt.isoformat(), next_dt.isoformat())
            if not day_df.empty:
                day_df["Published Date"] = cur_dt.isoformat()
                day_df["Year"] = year
                month_frames.append(day_df)
            if day % 5 == 0 or day == last_day:
                total_so_far = sum(len(f) for f in month_frames)
                print(f"  [{ym}] Day {day:02d}/{last_day} — {total_so_far:,} articles")

        if not month_frames:
            continue

        new_month_df = pd.concat(month_frames, ignore_index=True)
        subprocess.run(["git", "pull", "--rebase", "origin", "main"], check=False)

        if os.path.exists(out_path) and os.path.getsize(out_path) > 0:
            old_df = pd.read_csv(out_path)
            combined = pd.concat([old_df, new_month_df], ignore_index=True)
        else:
            combined = new_month_df

        combined = combined.sort_values(by="Published Date", ascending=False).reset_index(drop=True)
        combined.to_csv(out_path, index=False)
        print(f"Saved {out_path} ({len(combined):,} total rows)")

        subprocess.run(["git", "add", out_path], check=False)
        subprocess.run(["git", "commit", "-m", f"chore(data): daily harvest {ym}"], check=False)
        subprocess.run(["git", "push", "origin", "main"], check=False)

if __name__ == "__main__":
    target_yr = int(sys.argv[1]) if len(sys.argv) > 1 else 2024
    backfill_year_daily(target_yr)
