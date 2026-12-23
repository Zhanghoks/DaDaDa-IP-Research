"""Audit every eligible financial API using the frozen source-linked review ledger."""
import hashlib
import re

import numpy as np
import pandas as pd

from paths import DATASET, EMPIRICAL, result_file

review = pd.read_csv(EMPIRICAL / "api_adjudication.csv", keep_default_na=False).set_index("id")
assert review.index.is_unique
seen = set()
listing_signatures = {}
rows = []
for market in ["beijing", "zhejiang"]:
    raw = pd.read_csv(DATASET / "DaDaDa/data/raw_data" / (market + ".csv")).fillna("")
    for number, record in enumerate(raw.to_dict("records"), 1):
        listing_id = market + str(number)
        is_api = record.get("type", record.get("data_type")) in ["API数据", "API"]
        match = re.fullmatch(r"(\d+(?:\.\d+)?)元/次", record["price"].strip())
        price = float(match[1]) if match else np.nan
        task = flags = locator = evidence_digest = review_source = duplicate_of = ""
        if not is_api:
            decision, reason = "非API", "原始商品类型未明确为 API"
        elif not match or price <= 0:
            decision, reason = "非正元次或缺价", "未见完整的正价元/次原始表达"
        else:
            # Review is based on the immutable original description and response
            # documentation. Price is joined only after task/output adjudication.
            adjudication = review.loc[listing_id]
            fields = adjudication.evidence_locator.split("+")
            source = "\n".join(str(record[field]) for field in fields)
            assert adjudication.title == record["title"]
            assert hashlib.sha256(source.encode()).hexdigest() == adjudication.evidence_sha256
            seen.add(listing_id)
            task, flags = adjudication["task"], adjudication["flags"]
            decision, reason = adjudication.decision, adjudication.reason
            locator = f"{listing_id}:{adjudication.evidence_locator}"
            evidence_digest = adjudication.evidence_sha256
            review_source = adjudication.review_source
            # Exact raw content and price duplicates represent the same
            # documented offer. Distinct prices or response schemas survive.
            # Do not establish cross-provider identity for missing providers.
            provider = record.get("company_name", "").strip()
            if decision == "入样" and provider:
                signature = (market, provider, record["title"], price, evidence_digest)
                if signature in listing_signatures:
                    duplicate_of = listing_signatures[signature]
                    decision = "重复挂牌"
                    reason = f"供方、标题、金额及说明与 {duplicate_of} 完全一致"
                else:
                    listing_signatures[signature] = listing_id
        rows.append(dict(
            id=listing_id, market=market, title=record["title"],
            provider=record.get("company_name", ""), price0=record["price"], Price=price,
            filter=decision, task=task, flags=flags, evidence=reason,
            evidence_locator=locator, evidence_sha256=evidence_digest,
            review_source=review_source, duplicate_of=duplicate_of,
        ))
assert seen == set(review.index), "Review ledger must cover every eligible candidate"
screen = pd.DataFrame(rows)
screen.to_csv(result_file("api_screen"), index=False)
sample = screen[screen["filter"] == "入样"].copy()
for key, feature in zip("BRSIDK", ["BinaryResult", "Reason", "Score", "Interval", "RawRecord", "Class"]):
    sample[feature] = sample["flags"].str.contains(key).astype(int)
groups = dict(B="G1", BR="G2", I="G3", K="G3", S="G4", D="G5", SK="GM", DK="GM")
sample["G"] = sample["flags"].map(groups)
assert sample.G.notna().all() and sample.task.ne("").all()
sample["lnP"] = np.log(sample.Price)
sample.to_csv(result_file("api"), index=False)
print(screen.groupby(["market", "filter"]).size())
print(pd.crosstab(sample.task, sample.G))
