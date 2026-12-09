from data_pipeline.msd_metadata import resolve,name_key,read_mapping

def test_exact_and_ambiguity():
    rows=[{"track_id":"T1"}]
    assert resolve("S",rows,{"T1"})==("exact_agreement",rows[0])
    assert resolve("S",rows,{"T2"})[0]=="source_disagreement"
    assert resolve("S",rows+[{"track_id":"T2"}],{"T1","T2"})[0]=="one_to_many"
    assert resolve("S",[],{"T1"})[0]=="missing_in_db"

def test_mapping_and_normalization(tmp_path):
    path=tmp_path/"map.txt"
    path.write_bytes(b"T1<SEP>S1<SEP>artist<SEP>title\ninvalid\n\xff\n")
    ids,c=read_mapping(path,{"S1"})
    assert ids["S1"]=={"T1"} and c["malformed"]==1 and c["invalid_utf8"]==1
    assert name_key(" A  B "," SONG ")==("a b","song")
