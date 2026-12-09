"""Bidirectional masked encoder and matched endpoint MLP, frozen feature inputs."""
import torch
from torch import nn
import torch.nn.functional as F

class Block(nn.Module):
    def __init__(self,d=128,heads=4):
        super().__init__()
        if d%heads:raise ValueError("Dimension must divide heads")
        self.heads=heads;self.width=d//heads
        self.norm=nn.LayerNorm(d);self.qkv=nn.Linear(d,3*d);self.out=nn.Linear(d,d)
        self.norm2=nn.LayerNorm(d);self.ff=nn.Sequential(nn.Linear(d,2*d),nn.GELU(),nn.Linear(2*d,d))
    def forward(self,x):
        b,l,d=x.shape
        q,k,v=self.qkv(self.norm(x)).reshape(b,l,3,self.heads,self.width).permute(2,0,3,1,4).unbind(0)
        p=torch.softmax((q@k.transpose(-1,-2))/(self.width**.5),dim=-1)
        x=x+self.out((p@v).transpose(1,2).reshape(b,l,d))
        return x+self.ff(self.norm2(x))

class Bridge(nn.Module):
    def __init__(self,features,kind,d=128):
        super().__init__()
        if kind not in ("mlp","transformer"):raise ValueError(kind)
        self.kind=kind;self.register_buffer("features",features)
        self.anchor=nn.Linear(features.shape[1],d,bias=False)
        self.item=nn.Linear(features.shape[1],d,bias=False)
        if kind=="mlp":
            self.encoder=nn.Sequential(nn.Linear(2*d,2*d),nn.GELU(),nn.Linear(2*d,2*d))
        else:
            self.mask=nn.Parameter(torch.randn(2,d)*.02)
            self.pos=nn.Parameter(torch.randn(4,d)*.02)
            self.encoder=nn.Sequential(Block(d),Block(d),nn.LayerNorm(d))
        self.d=d
    def queries(self,a,d):
        left=self.anchor(self.features[a]);right=self.anchor(self.features[d])
        if self.kind=="mlp":q=self.encoder(torch.cat((left,right),dim=-1)).reshape(-1,2,self.d)
        else:
            x=torch.cat((left[:,None,:],self.mask[None,:,:].expand(len(a),-1,-1),right[:,None,:]),dim=1)
            q=self.encoder(x+self.pos[None,:,:])[:,1:3,:]
        return F.normalize(q,dim=-1)
    def items(self,ids):
        return F.normalize(self.item(self.features[ids]),dim=-1)
    def forward(self,a,d,ids):
        return (self.queries(a,d)@self.items(ids).T)/.07
