from experiments.retrieval_controls import explicit_fill,tag_indexes

def test_fill_keeps_evidence_and_unique():
    assert explicit_fill([4,2],[2,1,3,0],4).tolist()==[4,2,1,3]
    assert explicit_fill([4,2],[2,1,3,0],1).tolist()==[4]

def test_tag_filter():
    mats,d=tag_indexes(['{"rock":10,"rare":1}','{"rock":2}','{"rock":1}','{}'])
    assert d["vocab_all"]==2 and d["vocab_df3"]==1
    assert d["tracks_with_tags_df3"]==3
    assert mats["tags_binary_df3"].shape==(4,1)
