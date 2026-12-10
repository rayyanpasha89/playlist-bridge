"""Build a portable, presentation-ready HTML evidence pack from completed runs.

No network, no external JS, no generated metrics. Run from repository root:
    .venv/bin/python -m experiments.dashboard
"""
import base64
import html
import json
from pathlib import Path
import re

import pandas as pd
from experiments import report

ROOT = Path("experiments/results")
OUT = Path("experiments/presentation")
CSS = """
:root{font-family:system-ui,-apple-system,sans-serif;color:#192b3a;background:#f4f6f8}
body{max-width:1120px;margin:auto;padding:32px}header{padding:30px;background:#18354b;color:white;border-radius:12px}
h1{font-size:32px;margin:0 0 8px}h2{margin-top:28px;color:#18354b}h3{margin-top:24px}
header p{color:#dce7ee}nav{margin:20px 0;line-height:1.9}a{color:#176a85}
section{background:white;padding:24px;margin:24px 0;border:1px solid #dce3e8;border-radius:10px}
p,li{line-height:1.55}img{max-width:100%;height:auto;display:block;margin:18px auto}
figure{margin:20px 0}figcaption{font-size:13px;color:#536778}
.scroll{overflow:auto}table{border-collapse:collapse;width:100%;font-size:13px;margin:12px 0}
th,td{text-align:left;padding:8px;border-bottom:1px solid #e0e7ec;white-space:nowrap}
th{background:#e7eef3}tbody tr:nth-child(even){background:#f6f8fa}
.note{border-left:4px solid #ba8138;background:#fbf5eb;padding:12px;color:#5d482c}
code{overflow-wrap:anywhere}footer{font-size:13px;color:#536778}
@media print{body{padding:0;background:white}section{break-before:page;border:0}img{max-height:150mm;object-fit:contain}table{font-size:9px}nav{display:none}}
"""

def e(x):
    return html.escape(str(x))

def image(path, caption):
    if not path.is_file():
        return "<p>Figure unavailable: "+e(path.name)+"</p>"
    encoded=base64.b64encode(path.read_bytes()).decode("ascii")
    return f'<figure><img alt="{e(caption)}" src="data:image/png;base64,{encoded}"><figcaption>{e(caption)}</figcaption></figure>'

def render_markdown(lines, path):
    # Only the fixed report generator's limited Markdown is expected.
    chunks=[]; pending=[]; in_list=False
    def flush():
        nonlocal pending
        if pending:
            # Use original Markdown rows, preserving their measured values.
            rows=[r.strip().strip("|").split("|") for r in pending]
            headers=rows[0]
            chunks.append('<div class="scroll"><table><thead><tr>'+''.join("<th>"+e(x.strip())+"</th>" for x in headers)+"</tr></thead><tbody>")
            for row in rows[2:]:
                chunks.append("<tr>"+''.join("<td>"+e(x.strip())+"</td>" for x in row)+"</tr>")
            chunks.append("</tbody></table></div>")
            pending=[]
    def inline(s):
        return re.sub(r"\[([^\]]+)\]\((https://github\.com/[^\s)]+)\)",r'<a href="\2">\1</a>',re.sub(r"\*\*(.+?)\*\*",r"<strong>\1</strong>",e(s)))
    for line in lines:
        if line.startswith("|"):
            if in_list: chunks.append("</ul>");in_list=False
            pending.append(line);continue
        flush()
        if not line.startswith("- ") and in_list:
            chunks.append("</ul>");in_list=False
        match=re.fullmatch(r"!\[(.*?)\]\(([^)]+)\)",line)
        if match:
            chunks.append(image(path/Path(match.group(2)).name,match.group(1)))
        elif line.startswith("## "): chunks.append("<h3>"+e(line[3:])+"</h3>")
        elif line.startswith("# "): chunks.append("<h2>"+e(line[2:])+"</h2>")
        elif line.startswith("- "):
            if not in_list: chunks.append("<ul>");in_list=True
            chunks.append("<li>"+inline(line[2:])+"</li>")
        elif line.strip(): chunks.append("<p>"+inline(line)+"</p>")
    flush()
    if in_list: chunks.append("</ul>")
    return "\n".join(chunks)

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    completed=[]; incomplete=[]
    for path in sorted(ROOT.glob("*")):
        if not path.is_dir(): continue
        try:
            if path.name=="day6_tradeoffs":
                if not (path/"run_metadata.json").is_file(): raise FileNotFoundError("run metadata missing")
                lines=report.day6(path)
            elif path.name.startswith(("catalog_fusion_","sprint_journey_","day8_graph_","foundation_audit_","metadata_join_","data_quality_","multimodal_","modality_ablation_","retrieval_controls_","joint_bridge_","supervised_bridge_","graph_export_","behavioral_validity_","neural_bridge_","playlist_context_","cohort_design_","cross_cohort_","compute_backend_","masked_bridge_","unseen_catalog_","cold_retrieval_","cold_quota_","serving_rank_","charter_eval_","app_integration_","app_ui_regression_","temporal_drift_","pipeline_bundle_","raw_rebuild_","objective_tournament_","pair_ranker_robustness_","cold_transfer_exposure_","data_utilization_","release_freeze_","protected_evaluation_")):
                lines=(path/"REPORT.md").read_text(encoding="utf-8").splitlines()
            elif path.name.startswith("retrieval_"):
                lines=report.retrieval(path)
            else: continue
            (path/"REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
            completed.append((path.name,render_markdown(lines,path)))
        except (FileNotFoundError,KeyError,ValueError) as exc:
            incomplete.append((path.name,str(exc)))
    registry=pd.read_csv("experiments/registry.csv",keep_default_na=False)
    nav=" · ".join(f'<a href="#run{i}">{e(name)}</a>' for i,(name,_) in enumerate(completed))
    body=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Playlist Bridge | Research evidence</title><style>'+CSS+'</style></head><body>',
          '<header><h1>Playlist Bridge</h1><p>Research evidence and architecture decisions · Rayyan Pasha</p></header>',
          f'<p>{len(completed)} readable experiment reports. Results are generated from saved run artifacts, not invented values.</p>',
          '<nav><a href="#discoveries">Key discoveries</a> · '+nav+' · <a href="#registry">Research registry</a></nav>',
          '<p class="note">Historical test panels, validation runs, synthetic scaling workloads and deployed measurements are different evidence types. Read each report’s scope before making comparisons.</p>']
    findings=Path("docs/presentation_discoveries.md")
    if findings.is_file():
        body.append('<section id="discoveries">'+render_markdown(findings.read_text(encoding="utf-8").splitlines(),findings.parent)+'</section>')
    if not completed: body.append("<p>No completed local runs detected. Run the experiment commands first.</p>")
    for i,(name,content) in enumerate(completed):
        body.append(f'<section id="run{i}">{content}</section>')
    if incomplete:
        body.append("<section><h2>Incomplete runs</h2><ul>"+''.join("<li>"+e(name)+": "+e(err)+"</li>" for name,err in incomplete)+"</ul></section>")
    body.append('<section id="registry"><h2>Experiment roadmap</h2><p>Registry status describes implementation readiness, not proof that a new run succeeded.</p><div class="scroll">'+registry.to_html(index=False,escape=True,border=0)+'</div></section>')
    body.append('<footer>Portable report · embedded figures · print from your browser if required.</footer></body></html>')
    target=OUT/"index.html"
    target.write_text("\n".join(body),encoding="utf-8")
    print(f"Presentation: {target} ({len(completed)} completed reports; {len(incomplete)} incomplete)")
    if incomplete or not completed: raise SystemExit(1)

if __name__=="__main__":
    main()
