import numpy as np
import pytest
torch=pytest.importorskip("torch")
from retrieval.training_objectives import observed_targets,negative_mask,select_negatives,slot_loss,swap_margin

def test_known_positive_exclusions():
    w=np.array([[0,1,2,3],[0,4,5,3]])
    known,_=observed_targets(w);ids=np.arange(8)
    mask=negative_mask(w[:1],ids,known)
    assert set(ids[mask[0,0]])=={0,1,2,3,4}
    assert set(ids[mask[0,1]])=={0,1,2,3,5}
    logits=torch.arange(8,dtype=torch.float32).expand(1,2,8)
    neg=select_negatives(logits,torch.from_numpy(mask),torch.zeros(8),2,True)
    assert neg.tolist()==[[[7,6],[7,6]]]

def test_losses_and_gradients():
    x=torch.tensor([[[0.,4.,1.,0.],[0.,1.,4.,0.]]],requires_grad=True)
    y=torch.tensor([[1,2]])
    n=torch.tensor([[[0,3],[0,3]]])
    ce=slot_loss(x,y,n)
    sw=swap_margin(x,y,torch.ones(1))
    assert ce.item()<.1 and sw.item()<.01
    assert swap_margin(x,y,torch.zeros(1)).item()==0
    (ce+sw).backward()
    assert torch.isfinite(x.grad).all()
