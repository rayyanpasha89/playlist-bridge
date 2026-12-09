"""Validate local graph snapshot; only aggregate outputs go to Git."""
import argparse
import json
import subprocess
from pathlib import Path
import pandas as pd
from data_pipeline.aotm import get_archive,load_corpus,file_hash
from data_pipeline.graph_export import export,validate,parity_fixtures
from experiments.report import table

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--output",type=Path,default=Path("data/processed/neptune_v1"));args=ap.parse_args()
    base=args.output.resolve()
    root=Path("data/processed").resolve()
    if not base.is_relative_to(root) or base==root:raise ValueError("Export must stay inside gitignored data/processed")
    cp=Path("data/processed/multimodal_catalog_v1.csv")
    expected=json.loads(Path("experiments/results/multimodal_training/run_metadata.json").read_text())["local_catalog_sha256"]
    if file_hash(cp)!=expected:raise ValueError("Catalog hash changed")
    archive=get_archive();c=load_corpus(archive,1000000,450,endpoint_catalog_size=2500)
    frame=pd.read_csv(cp,dtype={"song_id":str,"artist_id":str})
    csvdir=base/"csv"
    print("Write and validate local Neptune CSV files",flush=True)
    v,e=export(csvdir,c,frame)
    print("Build private parity fixtures",flush=True)
    fixtures=parity_fixtures(c)
    (base/"parity_fixtures.json").write_text(json.dumps(fixtures,indent=2)+"\n")
    entries=[{"file":p.name,"bytes":p.stat().st_size,"sha256":file_hash(p)} for p in sorted(csvdir.glob("*.csv"))]
    manifest={"snapshot":"pb1","catalog_sha256":expected,"aotm_sha256":file_hash(archive),
              "training_cutoff":c.summary["validation_start"],"vertices":v,"edges":e,"files":entries,
              "parity_fixture_count":len(fixtures),"total_vertices":sum(v.values()),"total_edges":sum(e.values()),
              "total_csv_bytes":sum(f["bytes"] for f in entries)}
    (base/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    out=Path("experiments/results/graph_export_v1");out.mkdir(parents=True,exist_ok=True)
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    lines=["# T16a — Graph export integrity","Rayyan Pasha · local snapshot; no AWS ingestion",
           "## Vertex counts",table(pd.DataFrame(v.items(),columns=["label","count"])),
           "## Edge counts",table(pd.DataFrame(e.items(),columns=["label","count"])),
           "## Files and checksums",table(pd.DataFrame(entries)),
           f"All edge endpoints validated locally; {len(fixtures)} private parity fixtures generated. Total CSV bytes: {manifest['total_csv_bytes']:,}.",
           "Snapshot-local track and curator indexes, hashed artist/tag keys; numeric properties only. No raw curator names, titles, tag text, or raw playlist records. Hashing/pseudonymization does not guarantee anonymity. Private source-derived data still requires permission for cloud upload. No playlist/position layer in this initial aggregated graph.",
           "Only csv/ is loader input; manifest and fixtures stay outside that directory. No AWS access, cloud load, or cloud parity claimed."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"scope":"local graph export validation only"},indent=2)+"\n")
    print(json.dumps({k:manifest[k] for k in ("vertices","edges","total_csv_bytes","parity_fixture_count")},indent=2))
    print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
