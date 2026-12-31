import pandas as pd

# Load 38-District Master and Official LGD 388-Block Export
districts_df = pd.read_csv("lgd_tn_districts.csv")
raw_blocks = pd.read_csv("raw_lgd_blocks_tn.csv")

# Standardize column names from LGD portal export
# Typical LGD headers: 'District Code', 'District Name (In English)', 'Block Code', 'Block Name (In English)', 'Block Name (In Local)'
raw_blocks = raw_blocks.rename(columns={
    "District Code": "district_lgd",
    "Block Code": "block_lgd",
    "Block Name (In English)": "block_name",
    "Block Name (In Local)": "block_name_ta"
})

# Merge block records with district metadata & coordinates
merged = pd.merge(
    raw_blocks[["district_lgd", "block_lgd", "block_name", "block_name_ta"]],
    districts_df[["state_lgd", "state_name", "district_lgd", "district_name", "lat", "lon"]],
    on="district_lgd",
    how="left"
)

# Build combined English & Tamil alias columns for NLP matching
merged["aliases_en"] = merged["block_name"].str.strip() + "," + merged["district_name"].str.strip()
merged["aliases_ta"] = merged["block_name_ta"].fillna("").str.strip()

# Reorder to match app.py schema
final_cols = [
    "state_lgd", "state_name", "district_lgd", "district_name",
    "block_lgd", "block_name", "aliases_en", "aliases_ta", "lat", "lon"
]
merged[final_cols].to_csv("lgd_tn_master.csv", index=False, encoding="utf-8-sig")
print(f"Compiled {len(merged)} LGD blocks across {merged['district_lgd'].nunique()} TN districts.")
