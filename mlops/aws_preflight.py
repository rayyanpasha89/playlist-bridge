"""Read-only SageMaker control-plane probes; never print IDs or credentials."""
import argparse
import json
import os
import re
import subprocess

PROBES=(
    ("identity",["sts","get-caller-identity"]),
    ("pipeline_list",["sagemaker","list-pipelines","--max-results","1","--no-paginate"]),
    ("model_registry_list",["sagemaker","list-model-package-groups","--max-results","1","--no-paginate"]),
    ("training_job_list",["sagemaker","list-training-jobs","--max-results","1","--no-paginate"]),
    ("processing_job_list",["sagemaker","list-processing-jobs","--max-results","1","--no-paginate"]),
)

def probe(profile,region,args):
    env=dict(os.environ,AWS_PAGER="",AWS_CLI_AUTO_PROMPT="off",AWS_MAX_ATTEMPTS="1")
    try:
        p=subprocess.run(["aws","--profile",profile,"--region",region,"--output","json","--no-cli-pager",
                          "--cli-connect-timeout","10","--cli-read-timeout","15",*args],
                         capture_output=True,text=True,timeout=30,env=env)
    except FileNotFoundError:return "cli_missing"
    except subprocess.TimeoutExpired:return "timeout"
    if p.returncode==0:return "read_ok"
    # Only a restricted category is returned; never echo raw stderr or stdout.
    s=p.stderr.lower()
    if any(x in s for x in ("accessdenied","unauthorized","not authorized","forbidden")):return "permission_denied"
    if any(x in s for x in ("expiredtoken","invalidclienttokenid","unrecognizedclient","unable to locate credentials","sso session","signaturedoesnotmatch")):return "authentication_error"
    if "could not connect" in s or "endpoint connection" in s:return "connection_error"
    return "other_error"

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--profile",required=True,help="Use only the approved educational AWS profile")
    ap.add_argument("--region",required=True,choices=["ap-south-1"])
    args=ap.parse_args()
    results={}
    for name,cmd in PROBES:
        if name!="identity" and results["identity"]!="read_ok":
            results[name]="not_attempted"
        else:results[name]=probe(args.profile,args.region,cmd)
    print(json.dumps({"region":args.region,"scope":"read-only control-plane probes; no writes",
                      "checks":results,"create_permissions_verified":False,
                      "credits_verified":False,"data_upload_authorized":False},indent=2))
    if results["identity"]!="read_ok":raise SystemExit(1)
if __name__=="__main__":main()
