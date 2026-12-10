"""Run AppTest regression cases and publish aggregate-only evidence."""
import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--real",action="store_true",help="Also test actual private catalog and neural snapshot")
    ap.add_argument("--device",choices=("cpu","mps"),default="mps")
    args=ap.parse_args()
    try:version=importlib.metadata.version("streamlit")
    except importlib.metadata.PackageNotFoundError:ap.error("Install requirements-ui.txt first")
    commit=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    mode="real_"+args.device if args.real else "fixture"
    out=Path(f"experiments/results/app_ui_regression_{mode}_{commit[:8]}")
    if (out/"run_metadata.json").exists():
        raise FileExistsError("Completed result exists; preserve prior evidence")
    env=dict(os.environ,PLAYLIST_BRIDGE_UI_REAL="1" if args.real else "0",PLAYLIST_BRIDGE_UI_DEVICE=args.device)
    tests=["tests/test_streamlit_app.py"]
    if args.real:tests.append("tests/test_streamlit_real.py")
    with tempfile.TemporaryDirectory() as tmp:
        xml=Path(tmp)/"junit.xml"
        proc=subprocess.run([sys.executable,"-m","pytest","-q",*tests,"--junitxml",str(xml)],env=env)
        if not xml.is_file():raise SystemExit("No test report generated")
        rows=[]
        for case in ET.parse(xml).getroot().iter("testcase"):
            status=next((x for x in ("failure","error","skipped") if case.find(x) is not None),"passed")
            rows.append({"case":case.attrib["name"],"status":status,"seconds":float(case.get("time","0"))})
    expected=10 if args.real else 9
    counts={key:sum(r["status"]==key for r in rows) for key in ("passed","failure","error","skipped")}
    if proc.returncode or len(rows)!=expected or counts["passed"]!=expected:
        print("Regression gate failed:",counts,"expected",expected,file=sys.stderr)
        raise SystemExit(1)
    out.mkdir(parents=True,exist_ok=True)
    meta={"commit":commit,"streamlit_version":version,"scope":mode,"tests":len(rows),**counts,
          "browser_rendering_tested":False,"cloud_tested":False}
    if args.real:
        from data_pipeline.aotm import file_hash
        meta["catalog_sha256"]=file_hash(Path("data/processed/multimodal_catalog_v1.csv"))
        meta["snapshot_manifest_sha256"]=file_hash(Path("data/processed/serving_v1/e10_s86_mps_b512/manifest.json"))
    (out/"run_metadata.json").write_text(json.dumps(meta,indent=2)+"\n")
    (out/"cases.json").write_text(json.dumps(rows,indent=2)+"\n")
    lines=["# P2 — Automated Streamlit regression","AppTest executes the actual UI script and simulates widget interactions. No browser rendering, network or cloud tests.","",
           f"Passed {counts['passed']}/{expected} cases; scope: {mode}; Streamlit {version}.","",
           "| Case | Status | Seconds |","|---|---|---:|"]
    lines.extend(f"| {r['case']} | {r['status']} | {r['seconds']:.3f} |" for r in rows)
    lines+=["","Synthetic tests use real sparse retrieval and deterministic substitute neural scores. The opt-in real case uses the verified actual catalog/model across seven configurations. Only aggregate test evidence is written; raw JUnit XML and failure details stay local. This is functional regression testing, not independent model quality or visual browser verification."]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
    print("SUCCESS:",out,counts,flush=True)
if __name__=="__main__":main()
