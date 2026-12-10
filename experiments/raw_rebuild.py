"""P3c: isolated raw-to-feature replay, no cloud, no model training or final evaluation."""
import hashlib
import importlib.metadata as im
import json
import os
import platform
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from time import perf_counter
import pandas as pd
from threadpoolctl import threadpool_limits
from data_pipeline.aotm import load_corpus,file_hash
from experiments.unseen_catalog import build_catalog
from experiments.retrieval_controls import tag_indexes
from experiments.report import table
from mlops.bundle import require,contract

REFERENCE=Path("experiments/results/pipeline_bundle_v1_772dbdc9_mps")
SOURCES={"aotm":"data/raw/aotm2011_playlists.json.gz",
         "msd_metadata":"data/raw/msd/track_metadata.db",
         "msd_mapping":"data/raw/msd/unique_tracks.txt",
         "msd_audio_summary":"data/raw/msd/msd_summary_file.h5",
         "lastfm":"data/raw/lastfm/lastfm_tags.db"}

def read(p):return json.loads(Path(p).read_text())

def check_hash(path,expected,label):
    require(path.is_file(),"Missing "+label)
    actual=file_hash(path)
    require(actual==expected,label+" checksum mismatch; expected "+expected+", got "+actual)
    return actual

def main():
    repo=Path(__file__).resolve().parents[1]
    require(Path.cwd().resolve()==repo,"Run from repository root")
    commit=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    require(not subprocess.check_output(["git","status","--porcelain","--untracked-files=no"],text=True).strip(),"Commit tracked changes first")
    lineage=read(REFERENCE/"lineage.json");prior=read(REFERENCE/"run_metadata.json")
    reference_env=read(REFERENCE/"environment.json")
    for key,value in (("python",platform.python_version()),("architecture",platform.machine()),("platform",platform.system())):
        require(reference_env[key]==value,"Environment mismatch: "+key)
    for name in ("numpy","scipy","pandas","scikit-learn","ijson","h5py","threadpoolctl","matplotlib"):
        require(im.version(name)==reference_env["packages"][name],"Dependency mismatch: "+name)
    root=repo/"data/processed/rebuilds";root.mkdir(parents=True,exist_ok=True)
    final=root/("raw_v1_"+commit[:12])
    out=repo/("experiments/results/raw_rebuild_v1_"+commit[:8])
    require(not final.exists() and not out.exists(),"Preserve completed run")
    sources={name:(repo/path).resolve() for name,path in SOURCES.items()}
    if os.environ.get("AOTM_ARCHIVE"):sources["aotm"]=Path(os.environ["AOTM_ARCHIVE"]).resolve()
    records=[];hashes={};matrices={};st=perf_counter()
    def stage(name,fn):
        print("START:",name,flush=True);start=perf_counter()
        fn();records.append({"stage":name,"seconds":perf_counter()-start,"status":"passed"})
        print("PASS:",name,flush=True)
    def check_sources():
        for name,path in sources.items():
            hashes[name]=check_hash(path,lineage["inputs"][name]["sha256"],name)
    stage("raw_source_integrity",check_sources)
    workspace=Path(tempfile.mkdtemp(prefix=".staging-",dir=root))
    processed=workspace/"data/processed";processed.mkdir(parents=True)
    env=dict(os.environ,PYTHONPATH=str(repo),AOTM_ARCHIVE=str(sources["aotm"]),
             GIT_DIR=subprocess.check_output(["git","rev-parse","--absolute-git-dir"],text=True).strip(),
             GIT_WORK_TREE=str(repo),MPLCONFIGDIR=str(workspace/"mplconfig"))
    def run(module,*args):
        subprocess.run([sys.executable,"-m",module,*map(str,args)],cwd=workspace,env=env,check=True)
    try:
        def strict():
            run("experiments.metadata_join","--metadata",sources["msd_metadata"],"--mapping",sources["msd_mapping"])
            hashes["strict_catalog"]=check_hash(processed/"msd_exact_catalog.csv",lineage["inputs"]["strict_catalog"]["sha256"],"Strict catalog")
        stage("strict_identity_rebuild",strict)
        def multimodal():
            run("experiments.multimodal_catalog","--summary",sources["msd_audio_summary"],"--tags",sources["lastfm"])
            hashes["multimodal_catalog"]=check_hash(processed/"multimodal_catalog_v1.csv",prior["catalog_sha256"],"Multimodal catalog")
        stage("multimodal_rebuild",multimodal)
        c=load_corpus(sources["aotm"],1000000,450,endpoint_catalog_size=2500)
        require(hashlib.sha256(json.dumps(c.validation).encode()).hexdigest()==prior["panel_sha256"],"Development panel changed")
        def cold():
            dest=processed/"cold";dest.mkdir()
            counts,path=build_catalog(sources["msd_metadata"],sources["msd_mapping"],c.songs,dest)
            require(counts["metadata_only_song_ids"]==913402,"Cold universe size mismatch")
            hashes["cold_identity_catalog"]=check_hash(path,lineage["inputs"]["cold_identity_catalog"]["sha256"],"Cold identities")
        stage("independent_cold_catalog_rebuild",cold)
        def features():
            frame=pd.read_csv(processed/"multimodal_catalog_v1.csv",dtype={"song_id":str})
            require(frame.song_id.tolist()==c.songs,"Item order mismatch")
            with threadpool_limits(limits=1):
                indexes,support=tag_indexes(frame.tags_json.fillna("{}"))
            require(support==lineage["tag_support"],"Semantic support mismatch")
            for name,x in (("interactions",c.interactions),("edges",c.edges),("skips",c.skips),("tags",indexes["tags_df3"])):
                matrices[name]=contract(x)
                require(matrices[name]==lineage["matrices"][name],"Sparse feature mismatch: "+name)
        stage("feature_fingerprint_replay",features)
        stage("raw_source_integrity_after_rebuild",check_sources)
        # Retain only rebuilt private catalogs; temporary reports and SQLite work tables are disposable.
        publish=workspace/"publish";publish.mkdir()
        for src,name in ((processed/"msd_exact_catalog.csv","msd_exact_catalog.csv"),
                         (processed/"multimodal_catalog_v1.csv","multimodal_catalog_v1.csv"),
                         (processed/"cold/metadata_only_ids.csv","metadata_only_ids.csv")):
            shutil.move(src,publish/name)
        meta={"commit":commit,"reference_commit":prior["commit"],"source_and_catalog_sha256":hashes,
              "matrices":matrices,"panel_sha256":prior["panel_sha256"],
              "scope":"same-platform isolated raw-to-catalog and sparse feature replay; no model retraining"}
        (publish/"manifest.json").write_text(json.dumps(meta,indent=2)+"\n")
        publish.rename(final)
    finally:shutil.rmtree(workspace)
    out.mkdir(parents=True)
    pd.DataFrame(records).to_csv(out/"stages.csv",index=False)
    diag={"raw_sources_verified":len(sources),"catalog_hash_matches":3,"matrix_fingerprint_matches":len(matrices),
          "catalog_rows":len(c.songs),"cold_catalog_rows":913402,"wall_seconds":perf_counter()-st,"stages_passed":len(records)}
    (out/"diagnostics.json").write_text(json.dumps(diag,indent=2)+"\n")
    (out/"run_metadata.json").write_text(json.dumps(meta,indent=2)+"\n")
    (out/"REPORT.md").write_text("\n".join(["# P3c — Isolated raw preprocessing reproducibility",table(pd.DataFrame(diag.items(),columns=["check","value"])),table(pd.DataFrame(records)),
       "Re-execute original strict and multimodal joins in an isolated working directory; rebuild the independent cold identity catalog; compare byte-level catalog hashes and four semantic sparse fingerprints against P3b. Existing private artifacts untouched. Same observed package versions and platform required, not a portable dependency lock. Legacy multimodal audit replays existing development metadata coverage, no new model scores or final evaluation. No model retraining, AWS or deployment."])+ "\n")
    print(json.dumps(diag,indent=2));print("SUCCESS:",out,flush=True)
if __name__=="__main__":main()
