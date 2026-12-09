import sqlite3
from data_pipeline.multimodal import clean_audio,read_tags

def test_audio_sanity():
    assert clean_audio("tempo",120)==120
    assert clean_audio("tempo",0) is None
    assert clean_audio("key",0)==0
    assert clean_audio("key",-1) is None
    assert clean_audio("mode",0)==0
    assert clean_audio("energy",0) is None

def test_tags_rowid_join(tmp_path):
    p=tmp_path/"tags.db"
    with sqlite3.connect(p) as db:
        db.executescript("CREATE TABLE tids(tid TEXT); CREATE TABLE tags(tag TEXT); CREATE TABLE tid_tag(tid INTEGER,tag INTEGER,val REAL); INSERT INTO tids VALUES ('T1'),('T2'); INSERT INTO tags VALUES (' Rock '),('rock'); INSERT INTO tid_tag VALUES (1,1,50),(1,2,75),(2,1,10);")
    values,counts,_=read_tags(p,{"T1"})
    assert values=={"T1":{"rock":75.}}
    assert counts["target_associations"]==2 and counts["tracks_with_positive_tags"]==1

def test_hdf5_track_song_crosscheck(tmp_path):
    import pytest
    h5py=pytest.importorskip("h5py")
    import numpy as np
    from data_pipeline.multimodal import read_summary
    path=tmp_path/"summary.h5"
    with h5py.File(path,"w") as f:
        f.create_dataset("analysis/songs",data=np.array([(b"T1",120.),(b"T2",100.)],dtype=[("track_id","S18"),("tempo","f8")]))
        f.create_dataset("metadata/songs",data=np.array([(b"S1",),(b"SX",)],dtype=[("song_id","S18")]))
    values,fields,counts,_=read_summary(path,{"T1":"S1","T2":"S2"},chunk=1)
    assert values=={"T1":{"tempo":120.}}
    assert counts["quarantined_track_ids"]==1 and fields==["tempo"]
