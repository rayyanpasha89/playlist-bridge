"""Local baseline demo; current research challenger not yet served."""
import json
from pathlib import Path
import pandas as pd
import streamlit as st
from threadpoolctl import threadpool_limits
from data_pipeline.aotm import get_archive,load_corpus,file_hash
from experiments.retrieval_controls import tag_indexes
from retrieval.demo_service import DemoService

st.set_page_config(page_title="Playlist Bridge",page_icon="🎵",layout="wide")
st.title("Playlist Bridge")
st.caption("Local research prototype · Curator Adamic–Adar + weighted tags · independent pair decoder")
st.info("Historical candidate retrieval, not a validated musical-coherence predictor. No AWS or listener feedback connected.")

@st.cache_resource
def load():
    cp=Path("data/processed/multimodal_catalog_v1.csv")
    meta=json.loads(Path("experiments/results/multimodal_training/run_metadata.json").read_text())
    if file_hash(cp)!=meta["local_catalog_sha256"]:raise ValueError("Catalog checksum mismatch")
    c=load_corpus(get_archive(),1000000,450,endpoint_catalog_size=2500)
    frame=pd.read_csv(cp,dtype={"song_id":str})
    if frame.song_id.tolist()!=c.songs:raise ValueError("Catalog order mismatch")
    with threadpool_limits(limits=1):tags=tag_indexes(frame.tags_json.fillna("{}"))[0]["tags_df3"]
    labels=[]
    for i,row in enumerate(frame.itertuples(index=False)):
        title=getattr(row,"title",None);artist=getattr(row,"artist_name",None)
        labels.append(f"{title} — {artist}" if pd.notna(title) and pd.notna(artist) else c.documents[i])
    return DemoService(c,tags),labels,[s.casefold() for s in labels]
try:
    with st.spinner("Loading local training catalog and sparse indexes"):service,labels,search=load()
except (FileNotFoundError,ValueError) as exc:
    st.error(str(exc));st.stop()

def choose(label,key):
    text=st.text_input(label,key=key+"_query",placeholder="Type song or artist")
    words=text.casefold().split()
    if not words or len(text.strip())<2:return None
    matches=[i for i,s in enumerate(search) if all(w in s for w in words)][:30]
    if not matches:st.caption("No matching training-catalog tracks.");return None
    return st.selectbox("Select track",matches,format_func=lambda i:f"{labels[i]} · #{i+1}",key=key+"_select")

left,right=st.columns(2)
with left:a=choose("Opening track","a")
with right:d=choose("Destination track","d")
if st.button("Generate bridges",disabled=a is None or d is None):
    if a==d:st.warning("Select two distinct tracks.")
    else:
        with threadpool_limits(limits=1):out=service.recommend(a,d)
        st.metric("Local retrieval + pair decoding",f"{out['local_ms']:.1f} ms")
        st.caption(f"Candidates per slot: {out['candidate_counts']}. Excludes initial index load and UI/network.")
        if not out["bridges"]:st.warning("Insufficient positive evidence for a distinct bridge.")
        for i,r in enumerate(out["bridges"],1):
            st.subheader(f"Alternative {i}")
            st.write(" → ".join(labels[x] for x in r["tracks"]))
            st.caption("Observed directed training transition counts: "+" / ".join(map(str,r["observed_transition_counts"]))+". Zero means not observed, not incompatible.")
st.caption("Prototype uses the evaluated classical policy; MLP fusion, cold-item search, diversity controls and deployed services remain separate work.")
