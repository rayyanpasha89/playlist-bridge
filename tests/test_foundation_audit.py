import numpy as np
from scipy.sparse import csr_matrix
from experiments.foundation_audit import canonical,inject,candidate_pair

def test_canonical_and_oracle_injection():
    assert canonical("  A  B ")=="a b"
    assert inject(np.array([1,2,3]),4,3).tolist()==[1,2,4]
    assert inject(np.array([1,2]),-1,2).tolist()==[1,2]

def test_decoder_excludes_identical_tracks():
    pairs=candidate_pair(np.array([0,1]),np.array([0,2]),csr_matrix((3,3)),2)
    assert len(pairs)==3 and all(a!=b for a,b in pairs)
