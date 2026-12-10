"""P3b: verified sources, reconstructed features, immutable candidate bundle and parity."""
import argparse
import hashlib
import importlib.metadata as im
import json
import os
import platform
import shutil
import subprocess
import tempfile
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
from scipy.sparse import save_npz
from threadpoolctl import threadpool_limits
from data_pipeline.aotm import load_corpus,file_hash
from experiments.retrieval_controls import tag_indexes
from experiments.report import table
from retrieval.serving import HybridSnapshot,ServingRetrieval
from retrieval.release_policy import pools_for,order_pairs,artist_mmr
from mlops.bundle import require,contract,write_manifest,load_bundle

def read(path):return json.loads(Path(path).read_text())

def environment():
    names=("numpy","scipy","pandas","scikit-learn","torch","ijson","h5py","threadpoolctl","matplotlib","implicit","cornac","pytest")
    packages={}
    for name in names:
        try:packages[name]=im.version(name)
        except im.PackageNotFoundError:packages[name]=None
    return {"python":platform.python_version(),"architecture":platform.machine(),"platform":platform.system(),"packages":packages}

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--device",choices=("cpu","mps"),default="mps");args=ap.parse_args()
    import torch
    if args.device=="mps":require(torch.backends.mps.is_available(),"MPS unavailable")
    torch.set_num_threads(8)
    commit=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    require(not subprocess.check_output(["git","status","--porcelain","--untracked-files=no"],text=True).strip(),"Commit tracked changes first")
    root=Path("data/processed/pipeline_bundles");root.mkdir(parents=True,exist_ok=True)
    final=root/("warm_v1_"+commit[:12]+"_"+args.device)
    out=Path("experiments/results/pipeline_bundle_v1_"+commit[:8]+"_"+args.device)
    require(not final.exists() and not out.exists(),"Preserve existing immutable run")
    mm=read("experiments/results/multimodal_training/run_metadata.json")
    join=read("experiments/results/metadata_join_training/run_metadata.json")
    prev=read("experiments/results/serving_rank_e10_s86_mps_b512/run_metadata.json")
    cold=read("experiments/results/unseen_catalog_v1/run_metadata.json")
    graph=read("experiments/results/graph_export_v1/manifest.json")
    cp=Path("data/processed/multimodal_catalog_v1.csv")
    archive=Path(os.environ.get("AOTM_ARCHIVE","data/raw/aotm2011_playlists.json.gz"))
    snap=Path("data/processed/serving_v1/e10_s86_mps_b512")
    inputs=[
        ("aotm",archive,mm["aotm_sha256"]),
        ("msd_metadata",Path("data/raw/msd/track_metadata.db"),join["msd_metadata_sha256"]),
        ("msd_mapping",Path("data/raw/msd/unique_tracks.txt"),join["msd_mapping_sha256"]),
        ("msd_audio_summary",Path("data/raw/msd/msd_summary_file.h5"),mm["hdf5_sha256"]),
        ("lastfm",Path("data/raw/lastfm/lastfm_tags.db"),mm["lastfm_sha256"]),
        ("strict_catalog",Path("data/processed/msd_exact_catalog.csv"),mm["strict_catalog_sha256"]),
        ("multimodal_catalog",cp,mm["local_catalog_sha256"]),
        ("cold_identity_catalog",Path("data/processed/unseen_catalog_v1/metadata_only_ids.csv"),cold["metadata_only_catalog_sha256"]),
        ("neural_manifest",snap/"manifest.json",prev["snapshot_manifest_sha256"])]
    checks=[];lineage={};start=perf_counter()
    for name,path,digest in inputs:
        require(path.is_file(),"Missing input: "+name)
        actual=file_hash(path);require(actual==digest,"Source hash mismatch: "+name)
        lineage[name]={"sha256":actual,"bytes":path.stat().st_size}
        checks.append({"check":name+" integrity","passed":True})
    require(mm["aotm_sha256"]==join["aotm_sha256"]==prev["aotm_sha256"]==cold["aotm_sha256"]==graph["aotm_sha256"],"Archive lineage mismatch")
    require(mm["local_catalog_sha256"]==prev["catalog_sha256"]==graph["catalog_sha256"],"Catalog lineage mismatch")
    require(join["msd_metadata_sha256"]==cold["msd_metadata_sha256"] and join["msd_mapping_sha256"]==cold["msd_mapping_sha256"] and mm["lastfm_sha256"]==cold["lastfm_sha256"],"Cold lineage mismatch")
    for f in graph["files"]:
        path=Path("data/processed/neptune_v1/csv")/f["file"]
        require(path.is_file() and path.stat().st_size==f["bytes"] and file_hash(path)==f["sha256"],"Graph export mismatch: "+f["file"])
    checks.append({"check":"Graph export integrity","passed":True})
    hash_seconds=perf_counter()-start
    print("Reconstruct behavioral corpus and tag features",flush=True);start=perf_counter()
    c=load_corpus(archive,1000000,450,endpoint_catalog_size=2500);n=len(c.songs)
    ph=hashlib.sha256(json.dumps(c.validation).encode()).hexdigest()
    require(ph==prev["panel_sha256"]==cold["original_panel_sha256"],"Development panel mismatch")
    require(c.summary["validation_start"]==graph["training_cutoff"],"Cutoff mismatch")
    frame=pd.read_csv(cp,dtype={"song_id":str,"track_id":str,"artist_id":str},keep_default_na=False)
    require(frame.song_id.tolist()==c.songs and frame.song_id.is_unique,"Catalog identity/order mismatch")
    require(np.array_equal(frame.behavior_rank.to_numpy(),np.arange(1,n+1)),"Rank mismatch")
    require(np.array_equal(frame.playlist_count.to_numpy(),c.popularity),"Membership count mismatch")
    require(frame.fallback_artist.tolist()==c.artists and frame.fallback_text.tolist()==c.documents,"Fallback metadata mismatch")
    degree=np.diff(c.edges.indptr)+np.diff(c.edges.tocsc().indptr)
    require(np.array_equal(frame.transition_degree.to_numpy(),degree),"Degree mismatch")
    strict=frame.track_id!="";require(frame.loc[strict,"track_id"].is_unique and strict.sum()==84758,"Strict identity mismatch")
    for raw,count in zip(frame.tags_json,frame.tag_count):
        doc=json.loads(raw)
        require(isinstance(doc,dict) and len(doc)==count,"Tag count mismatch")
        require(all(isinstance(k,str) and k.strip() and isinstance(v,(int,float)) and np.isfinite(v) and v>0 for k,v in doc.items()),"Invalid tag record")
    checks.append({"check":"Training IDs, counts, degree and tag records","passed":True})
    with threadpool_limits(limits=1):
        matrices,tagdiag=tag_indexes(frame.tags_json);tags=matrices["tags_df3"];del matrices
    require(tagdiag["vocab_df3"]==65629 and tagdiag["tracks_with_tags_df3"]==67083,"Tag support mismatch")
    norms=np.asarray(tags.multiply(tags).sum(axis=1)).ravel();support=np.diff(tags.indptr)>0
    require(np.allclose(norms[support],1,rtol=1e-5,atol=1e-5) and (norms[~support]==0).all(),"Tag normalization mismatch")
    mats={"interactions":c.interactions,"edges":c.edges,"skips":c.skips,"tags":tags}
    contracts={name:contract(x) for name,x in mats.items()}
    require(contracts["edges"]["nnz"]==graph["edges"]["NEXT_TRACK"] and contracts["skips"]["nnz"]==graph["edges"]["SKIP_TRACK"] and contracts["interactions"]["nnz"]==graph["edges"]["SELECTED"],"Graph support mismatch")
    rebuild_seconds=perf_counter()-start
    checks.append({"check":"Sparse feature support and numeric contracts","passed":True})
    original=ServingRetrieval(c,tags,HybridSnapshot(snap,mm["local_catalog_sha256"],args.device))
    env=environment();stage=Path(tempfile.mkdtemp(prefix=".staging-",dir=root))
    try:
        start=perf_counter();shutil.copyfile(cp,stage/"catalog.csv")
        np.save(stage/"popularity.npy",c.popularity,allow_pickle=False)
        for name,x in mats.items():save_npz(stage/(name+".npz"),x,compressed=True)
        (stage/"model").mkdir()
        for name in ("manifest.json","features.npy","mlp.pt"):shutil.copyfile(snap/name,stage/"model"/name)
        (stage/"environment.json").write_text(json.dumps(env,indent=2,sort_keys=True)+"\n")
        manifest=write_manifest(stage,{"kind":"provisional_warm_model_bundle","code_commit":commit,
            "catalog_rows":n,"catalog_sha256":mm["local_catalog_sha256"],"training_cutoff":c.summary["validation_start"],
            "training_lineage":lineage,"matrices":contracts,"tag_transform":"log1p; train DF>=3; TF-IDF L2",
            "model_training_commit":prev["commit"],"model_manifest_sha256":prev["snapshot_manifest_sha256"],
            "policy":{"retrieval":"mlp_aa_tags","candidate_budget":100,"pair_depth":100,"artist_mmr":.25,"status":"provisional"}})
        sha=file_hash(stage/"manifest.json");write_seconds=perf_counter()-start
        start=perf_counter();loaded,_=load_bundle(stage,sha,args.device);load_seconds=perf_counter()-start
        checks.append({"check":"Standalone bundle verified without source refit","passed":True})
        parity=0;max_error=0.
        artists=lambda corpus:[str(a).strip().casefold() or "unknown" for a in corpus.artists]
        with threadpool_limits(limits=1):
            for a,d in ((0,1),(0,100),(100,2500),(2500,10000),(10000,25000),(25000,50000)):
                x=original.snapshot.scores(a,d);y=loaded.snapshot.scores(a,d)
                max_error=max(max_error,float(np.max(np.abs(x-y))))
                require(np.allclose(x,y,rtol=1e-5,atol=1e-6),"Model score mismatch")
                for policy in ("popularity","opener","tags","aa_tags","mlp_aa_tags"):
                    for k in (100,500):
                        p=pools_for(original,a,d,k,policy);q=pools_for(loaded,a,d,k,policy)
                        require(all(np.array_equal(v,w) for v,w in zip(p,q)),"Candidate mismatch")
                        r=order_pairs(p);s=order_pairs(q);require(np.array_equal(r,s),"Pair mismatch")
                        if policy=="mlp_aa_tags":require(np.array_equal(artist_mmr(r,artists(c),.25),artist_mmr(s,artists(loaded.c),.25)),"MMR mismatch")
                        parity+=1
        require(not loaded.c.validation,"Unexpected validation labels")
        checks.append({"check":"60 candidate/pair parity cases; no served validation labels","passed":True})
        stage.rename(final)
    finally:
        if stage.exists():shutil.rmtree(stage)
    diag={"catalog_rows":n,"checks_passed":len(checks),"parity_cases":parity,"max_score_error":max_error,
          "input_bytes_audited":sum(v["bytes"] for v in lineage.values())+graph["total_csv_bytes"],
          "bundle_bytes":sum(v["bytes"] for v in manifest["files"].values())+(final/"manifest.json").stat().st_size,
          "source_integrity_seconds":hash_seconds,"feature_rebuild_seconds":rebuild_seconds,
          "bundle_write_seconds":write_seconds,"bundle_load_seconds":load_seconds}
    out.mkdir(parents=True)
    for name,obj in (("diagnostics",diag),("environment",env),("lineage",{"inputs":lineage,"matrices":contracts,"tag_support":tagdiag})):
        (out/(name+".json")).write_text(json.dumps(obj,indent=2)+"\n")
    pd.DataFrame(checks).to_csv(out/"checks.csv",index=False)
    (out/"REPORT.md").write_text("\n".join(["# P3b — Candidate model bundle and data lineage",table(pd.DataFrame(diag.items(),columns=["check","value"])),table(pd.DataFrame(checks)),
      "Warm behavioral reconstruction and refit of tags from hash-verified multimodal catalog; not a raw MSD/Last.fm join rebuild or SVD/MLP retrain. Verify input hashes, graph files, numeric contracts, private weights, standalone reload and candidate/rank parity. Environment inventory is not a lockfile. No quality scoring, final-test access, UI changes, promotion or cloud. Cold catalog/graph exports audited but not packaged."])+ "\n")
    (out/"run_metadata.json").write_text(json.dumps({"commit":commit,"catalog_sha256":mm["local_catalog_sha256"],
        "model_manifest_sha256":prev["snapshot_manifest_sha256"],"bundle_manifest_sha256":sha,
        "panel_sha256":ph,"device":args.device,"scope":"private provisional warm-model bundle"},indent=2)+"\n")
    print(json.dumps(diag,indent=2));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
