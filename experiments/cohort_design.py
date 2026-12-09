"""T16f: disjoint validation cohort construction, no model scores or test evaluation."""
import hashlib
import json
import subprocess
from pathlib import Path
import numpy as np
import pandas as pd
from data_pipeline.aotm import get_archive,load_corpus,playlists,windows,file_hash
from experiments.report import table

def select_panels(records,seen,index,limit=600):
    # Exact replay of make_panel's original seed and eligible-window traversal.
    rng=np.random.default_rng(42)
    fresh_rng=np.random.default_rng(84)
    head=[];broad=[]
    for ts,mix,segs in sorted(records):
        h=[];b=[]
        for seg in segs:
            for w in windows(seg):
                if w in seen:continue
                seen.add(w)
                enc=tuple(index.get(s,-1) for s in w)
                a,_,_,d=enc
                if 0<=a<2500 and 0<=d<2500:h.append(enc)
                elif a>=0 and d>=0:b.append(enc)
        if h:head.append((mix,h[rng.integers(len(h))]))
        if b:broad.append((mix,b[fresh_rng.integers(len(b))]))
    old_order=rng.permutation(len(head))[:450]
    old=[head[i] for i in old_order]
    blocked={mix for mix,_ in old}
    def take(rows):
        # At most one case per source playlist, even if IDs repeat in archive.
        eligible={}
        for mix,q in rows:
            if mix not in blocked:eligible.setdefault(mix,q)
        values=list(eligible.items())
        selected=[values[i] for i in fresh_rng.permutation(len(values))[:limit]]
        blocked.update(mix for mix,_ in selected)
        return selected,len(values)
    new_head,nh=take(head);new_broad,nb=take(broad)
    return old,new_head,new_broad,{"eligible_head_after_exclusion":nh,"eligible_broad_after_exclusion":nb}

def main():
    archive=get_archive();c=load_corpus(archive,1000000,450,endpoint_catalog_size=2500)
    cp=Path("data/processed/multimodal_catalog_v1.csv")
    expected=json.loads(Path("experiments/results/multimodal_training/run_metadata.json").read_text())["local_catalog_sha256"]
    if file_hash(cp)!=expected:raise ValueError("Catalog changed")
    f=pd.read_csv(cp,dtype={"song_id":str})
    if f.song_id.tolist()!=c.songs:raise ValueError("Catalog order changed")
    index={s:i for i,s in enumerate(c.songs)};seen=set();records=[];support=set()
    for p in playlists(archive):
        ts=p.get("timestamp")
        if not ts or ts>=c.summary["test_start"]:continue
        if ts<c.summary["validation_start"]:
            for seg in p["filtered_lists"]:
                for w in windows(seg):seen.add(w);support.update(index[s] for s in w if s in index)
        else:records.append((ts,p["mix_id"],p["filtered_lists"]))
    old,head,broad,diag=select_panels(records,seen,index)
    ph=hashlib.sha256(json.dumps([q for _,q in old]).encode()).hexdigest()
    if ph!=json.loads(Path("experiments/results/data_quality_q450/run_metadata.json").read_text())["panel_sha256"] or [q for _,q in old]!=c.validation:raise ValueError("Old panel replay mismatch")
    private=Path("data/processed/validation_cohorts_v1");private.mkdir(parents=True,exist_ok=True)
    rows=[];hashes={};artists=f.artist_id.fillna("").to_numpy();degree=f.transition_degree.to_numpy()
    for label,items in (("original_head",old),("additional_head",head),("additional_broad",broad)):
        qs=[q for _,q in items]
        if not qs:raise ValueError("Empty cohort "+label)
        hashes[label]=hashlib.sha256(json.dumps(qs).encode()).hexdigest()
        if label!="original_head":(private/(label+".json")).write_text(json.dumps(qs)+"\n")
        a=np.asarray(qs,dtype=int);t=a[:,1:3];known=t>=0;safe=np.maximum(t,0)
        same=0;different=0
        for x,b,y,d in qs:
            for target in (b,y):
                if target>=0 and artists[x] and artists[d] and artists[target]:
                    if artists[target] in (artists[x],artists[d]):same+=1
                    else:different+=1
        rows.append({"cohort":label,"queries":len(qs),"positions":int(t.size),"known_positions":int(known.sum()),
          "both_known":int(known.all(axis=1).sum()),"tail_positions":int((t>=10000).sum()),
          "isolated_known_positions":int((known&(degree[safe]==0)).sum()),
          "window_unsupported_known_positions":sum(int(x)>=0 and int(x) not in support for x in t.ravel()),
          "same_endpoint_artist":same,"different_endpoint_artist":different,
          "unknown_artist_or_unseen":int(t.size)-same-different})
    out=Path("experiments/results/cohort_design_v1");out.mkdir(parents=True,exist_ok=True)
    m=pd.DataFrame(rows);m.to_csv(out/"composition.csv",index=False)
    diag.update({"old_panel_sha256":ph,"cohort_hashes":hashes,"scope":"same validation period; additional disjoint playlists; no test scores",
       "seed":84,"cap_per_additional_cohort":600})
    (out/"diagnostics.json").write_text(json.dumps(diag,indent=2)+"\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"catalog_sha256":expected,"aotm_sha256":file_hash(archive)},indent=2)+"\n")
    lines=["# T16f — Validation cohort composition","No model scoring. Original panel replay verified.","",table(m),
       "Additional head excludes all original source playlists; additional broad requires at least one endpoint outside top2500 and excludes source playlists selected by either head cohort. Global raw-window dedup against training and earlier validation windows. At most one selected case per playlist. Known tail is rank >10k; isolated means zero incident direct transitions. Artist masks need both endpoints and target known artist IDs.",
       "Same validation period, not independent test or random population sample. Other historical pilot exposures are not proven absent. No true catalog-unseen retrieval universe yet. Private encoded queries stay under ignored data/processed. Freeze primary comparisons before scoring."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
    print(m.to_string(index=False));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
