"""Freeze release and privately construct a pilot-disjoint later panel. No model scoring."""
import hashlib
import json
import subprocess
from collections import Counter
from itertools import chain
from pathlib import Path
import numpy as np
import pandas as pd
from data_pipeline.aotm import get_archive,load_corpus,playlists,windows,file_hash
from evaluation.protected_panel import pilot_panel,protected_panel
from mlops.bundle import load_bundle,require
from experiments.report import table

SPEC=Path("configs/release_v1.json")
OUT=Path("experiments/results/release_freeze_v1")
PRIVATE=Path("data/processed/release_freeze_v1")
BUNDLE=Path("data/processed/pipeline_bundles/warm_v1_772dbdc9a7f4_mps")
FILES=("data_pipeline/aotm.py","evaluation/protected_panel.py","evaluation/charter_metrics.py",
       "retrieval/release_policy.py","retrieval/serving.py","retrieval/offline.py","retrieval/modalities.py",
       "retrieval/playlist_context.py","retrieval/joint_bridge.py","retrieval/pair_policy.py","retrieval/masked_bridge.py",
       "mlops/bundle.py","experiments/release_freeze.py","experiments/protected_evaluation.py","configs/release_v1.json")

def read(path):return json.loads(Path(path).read_text())
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def main():
    require(not OUT.exists() and not PRIVATE.exists(),"Preserve existing freeze")
    require(not subprocess.check_output(["git","status","--porcelain","--untracked-files=no"],text=True).strip(),"Commit tracked changes first")
    spec=read(SPEC);prior=read("experiments/results/pipeline_bundle_v1_772dbdc9_mps/run_metadata.json")
    require(spec["bundle_manifest_sha256"]==prior["bundle_manifest_sha256"],"Bundle reference mismatch")
    svc,m=load_bundle(BUNDLE,spec["bundle_manifest_sha256"],"cpu")
    archive=get_archive();c=load_corpus(archive,1000000,450,endpoint_catalog_size=2500)
    require(c.songs==svc.c.songs and c.summary["validation_start"]==m["training_cutoff"],"Frozen catalog/cutoff mismatch")
    require(hashlib.sha256(json.dumps(c.validation).encode()).hexdigest()==prior["panel_sha256"],"Development panel changed")
    # Verify historical notebook bytes from the recorded Day6 run commit, not current notebook.
    old=read("experiments/results/day6_tradeoffs/run_metadata.json")
    nb=subprocess.check_output(["git","show",old["git_commit"]+":notebooks/Playlist_Bridge_Day6_Comparisons.ipynb"])
    require(hashlib.sha256(nb).hexdigest()==old["notebook_sha256"],"Historical notebook hash mismatch")
    require(file_hash(archive)==old["data_sha256"],"Historical source mismatch")
    val=c.summary["validation_start"];test=c.summary["test_start"]
    require(test=="2006-08-09T01:30:00","Unexpected protected cutoff")
    freq=Counter();old_seen=set();earlier_seen=set();earlier_ids=set();dev=[];later=[]
    for p in playlists(archive):
        ts=p.get("timestamp")
        if not ts:continue
        mix=p["mix_id"];segments=p["filtered_lists"]
        if ts<val:
            freq.update(set(chain.from_iterable(segments)))
            for seg in segments:old_seen.update(zip(seg,seg[1:],seg[2:],seg[3:]))
        if ts<test:
            earlier_ids.add(mix)
            for seg in segments:earlier_seen.update(windows(seg))
            if ts>=val:dev.append((ts,mix,segments))
        else:later.append((ts,mix,segments))
    pilot_ids=sorted(freq,key=lambda s:(-freq[s],s))[:2500]
    require(pilot_ids==c.songs[:2500],"Pilot catalog replay mismatch")
    pi={s:i for i,s in enumerate(pilot_ids)}
    pv,nv=pilot_panel(dev,old_seen,pi,450,42);pt,nt=pilot_panel(later,old_seen,pi,1000,43)
    def availability(rows):return sum(s in pi for _,w in rows for s in w[1:3])/(2*len(rows))
    require(nv==1585 and nt==1090 and len(pv)==450 and len(pt)==1000,"Historical eligible/count replay mismatch")
    require(f"{availability(pv):.1%}"=="45.2%" and f"{availability(pt):.1%}"=="38.8%","Historical availability replay mismatch")
    blocked_ids=earlier_ids|{mix for mix,_ in pt};blocked_windows={w for _,w in pt}
    # The charter also names one illustrative playlist; exclude matching raw title/artist sequence
    # anywhere in the later period, without using recommendation scores.
    example=(("kate bush","wuthering heights"),("david bowie","new york’s in love"),
             ("echo and the bunnymen","crocodiles"),("peter murphy","i’ll fall with your knife"))
    def norm(s):return " ".join(str(s or "").casefold().replace("’","'").replace("&","and").split())
    example=tuple(tuple(norm(x) for x in p) for p in example);example_ids=set()
    for p in playlists(archive):
        if not p.get("timestamp") or p["timestamp"]<test:continue
        names=[(norm(a),norm(t)) for (a,t),_ in p["playlist"]]
        if any(w==example for w in zip(names,names[1:],names[2:],names[3:])):example_ids.add(p["mix_id"])
    blocked_ids|=example_ids
    index={s:i for i,s in enumerate(c.songs)}
    chosen,counts=protected_panel(later,earlier_seen,index,blocked_ids,blocked_windows,1000,104)
    require(len(chosen)>0,"No eligible later panel")
    require(len({m for m,_ in chosen})==len(chosen) and not {m for m,_ in chosen}&blocked_ids,"Source overlap")
    require(not {w for _,w in chosen}&blocked_windows,"Pilot window overlap")
    panel=[{"mix_id":mix,"window":[index.get(s,-1) for s in w]} for mix,w in chosen]
    ph=digest(panel)
    manifest={"release_id":spec["release_id"],"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
              "bundle_manifest_sha256":spec["bundle_manifest_sha256"],"catalog_sha256":prior["catalog_sha256"],
              "source_sha256":file_hash(archive),"policy":spec,"code_hashes":{p:file_hash(Path(p)) for p in FILES},
              "panel_sha256":ph,"queries":len(panel),"test_start":test,
              "scope":"later-period confirmation excluding reconstructed Day6 pilot sources; no model scores",
              "limitations":"Historical replay verified by source/notebook hashes and saved aggregate checks, not a stored original per-query ID hash. Other undocumented exposures cannot be ruled out; retrospective metadata."}
    PRIVATE.mkdir(parents=True);OUT.mkdir(parents=True)
    (PRIVATE/"panel.json").write_text(json.dumps(panel,separators=(",",":"))+"\n")
    diag={"pilot_validation_eligible":nv,"pilot_test_eligible":nt,"pilot_test_replayed":len(pt),
          "pilot_distinct_sources_excluded":len({m for m,_ in pt}),"pilot_test_hidden_availability":availability(pt),
          "charter_example_source_matches":len(example_ids),"selected_queries":len(panel),"pilot_source_overlap":0,
          "pilot_window_overlap":0,"earlier_source_overlap":0,"selected_head_endpoint_queries":sum(max(x["window"][0],x["window"][3])<2500 for x in panel),
          "selected_broad_endpoint_queries":sum(max(x["window"][0],x["window"][3])>=2500 for x in panel),**counts,"scoring_performed":False}
    (OUT/"diagnostics.json").write_text(json.dumps(diag,indent=2)+"\n")
    (OUT/"REPORT.md").write_text("\n".join(["# P6 — release freeze and exposure audit",table(pd.DataFrame(diag.items(),columns=["check","value"])),
        "Freeze seed86 MLP+AA+DF3, K100, depth100, MMR .25, no popularity penalty; K500 diagnostic only. Reference selected for reproducibility, not best random seed. Replay exact Day6 sampling against verified historical notebook/source and aggregate counts. Exclude earlier source IDs and recovered pilot test sources/windows; deduplicate chronological raw windows. Sample up to1000 remaining eligible source playlists with known warm endpoints, seed104. Head/broad are post-strata, not equal-quota groups. No evaluation labels published, no model scoring. Historical replay lacks stored per-query hash; unknown undocumented exposures cannot be ruled out. No AWS or automatic promotion."])+ "\n")
    (OUT/"run_metadata.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(json.dumps(diag,indent=2));print("SUCCESS:",OUT,flush=True)
if __name__=="__main__":main()
