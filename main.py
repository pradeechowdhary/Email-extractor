import os, argparse, tempfile
from pathlib import Path
import pandas as pd
from dotenv import load_dotenv

from domain_search import find_domain
from crawler import build_target_urls, emails_on_url
from classifier import classify
from validator import has_mx
from picker import pick_best

import yaml

# load .env
load_dotenv()
print("SERPAPI_KEY loaded?:", bool(os.getenv("SERPAPI_KEY")))

def load_cfg():
    cfg_path = Path("config.yaml")
    if cfg_path.exists():
        with open(cfg_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    return {}

def ensure_dirs():
    Path("data").mkdir(exist_ok=True)
    Path("out").mkdir(exist_ok=True)
    Path("logs").mkdir(exist_ok=True)

def load_inputs():
    companies = pd.read_csv("data/companies_unique.csv", dtype=str)["Company"].fillna("").tolist()
    seed = Path("data/seed_emails.csv")
    seed_df = pd.read_csv(seed, dtype=str) if seed.exists() else pd.DataFrame(
        columns=["Company","Domain","Department","Contact Person","Email","Status","Confidence"]
    )
    return companies, seed_df

def bootstrap_output(companies, seed_df):
    cols = ["Company","Domain","Department","Contact Person","Email","Status","Confidence"]
    out_path = Path("out/final.csv")
    if out_path.exists():
        return pd.read_csv(out_path, dtype=str)
    df = pd.DataFrame({"Company": companies})
    for c in cols[1:]:
        df[c] = ""
    df["Status"] = "Pending"
    if not seed_df.empty:
        df = df.merge(seed_df, on="Company", how="left", suffixes=("", "_seed"))
        for col in cols[1:]:
            df[col] = df[col].where(df[col].astype(str).str.strip() != "", df[f"{col}_seed"])
        has_email = df["Email"].astype(str).str.strip() != ""
        df.loc[has_email, "Status"] = df.loc[has_email, "Status"].replace("", "Found")
        df = df[cols]
    # atomic write
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.parent / "final.tmp.csv"
    df.to_csv(tmp, index=False)
    if tmp.exists():
        tmp.replace(out_path)
    return df

def save_output(df):
    out_path = Path("out/final.csv")
    tmp = out_path.parent / "final.tmp.csv"
    df.to_csv(tmp, index=False)
    if tmp.exists():
        tmp.replace(out_path)

def process_company_domain_only(row):
    """
    Domain-only pass: resolve domain and leave other fields blank/pending.
    Use this for Pass A (conserve SerpAPI credits).
    """
    company = row["Company"]
    print(f"\n📌 Resolving domain for: {company}")
    domain = find_domain(company) or ""
    row["Domain"] = domain
    row["Status"] = "Pending"
    row["Email"] = ""
    row["Department"] = ""
    row["Contact Person"] = ""
    row["Confidence"] = ""
    return row

def process_company_full(row, cfg):
    """
    Full pass: resolve domain (if missing), crawl target pages and pick best email.
    """
    company = row["Company"]
    if str(row.get("Status","")) == "Found" and str(row.get("Email","")).strip():
        return row  # skip already done

    print(f"\n📌 Processing company: {company}")

    # 1) domain (respect existing domain if present, otherwise resolve)
    domain = str(row.get("Domain", "") or "").strip()
    if not domain:
        domain = find_domain(company) or ""
        row["Domain"] = domain
    print(f"   domain={domain}")

    # 2) crawl targets
    emails = set()
    if domain:
        targets = cfg.get("crawl", {}).get("targets", [
            "/contact","/press","/media","/newsroom","/advertising","/marketing",
            "/brand","/communications","/about","/careers"
        ])
        for url in build_target_urls(domain, targets):
            found = emails_on_url(url)
            if found:
                print(f"   ↳ found {len(found)} emails on {url}")
            emails |= found

    # Filter by domain or plausible parent
    filt = {e for e in emails if ("@" in e and (
        not domain or e.lower().endswith("@" + domain) or e.lower().endswith("." + domain)
    ))}
    if not filt and emails:
        filt = emails

    # 3) pick best
    best, dept = ("","")
    if filt:
        best, dept = pick_best(filt)
        print(f"   ✅ best pick: {best} ({dept})")

    # 4) validation / confidence
    conf = ""
    if best:
        conf = "Medium"
        try:
            if domain and has_mx(domain):
                conf = "Medium"
        except Exception:
            conf = "Medium"
        if domain and any(best.endswith("@" + domain) or best.endswith("." + domain) for _ in [0]):
            conf = "High"

    if best:
        row["Email"] = best
        row["Department"] = dept
        row["Contact Person"] = row.get("Contact Person","")
        row["Status"] = "Found"
        row["Confidence"] = conf
    else:
        row["Status"] = "Pending"
        print("   ⚠️ no email found")

    return row

def main(batch_size: int, start_index: int, domain_only: bool):
    cfg = load_cfg()
    ensure_dirs()
    companies, seed_df = load_inputs()
    df = bootstrap_output(companies, seed_df)

    total = len(df)
    if start_index < 0 or start_index >= total:
        print(f"start index {start_index} out of range (0..{total-1}) — using 0")
        start_index = 0

    for i in range(start_index, total, batch_size):
        batch = df.iloc[i:i+batch_size].copy()
        print(f"\n=== Processing batch {i+1}-{min(i+batch_size, total)} / {total} ===")
        for idx in batch.index:
            row = df.loc[idx].to_dict()
            if domain_only:
                row = process_company_domain_only(row)
            else:
                row = process_company_full(row, cfg)
            for k, v in row.items():
                df.at[idx, k] = v
        save_output(df)

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--batch-size", type=int, default=100)
    p.add_argument("--start", type=int, default=0, help="Row index (0-based) to start from")
    p.add_argument("--domain-only", action="store_true", help="Resolve domains only (no crawling).")
    args = p.parse_args()
    main(args.batch_size, args.start, args.domain_only)
