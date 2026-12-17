"""EXP-117. Full-gap softmax over natural alternatives, trained on prefix data only."""

import json
import resource
from pathlib import Path
from time import perf_counter

import numpy as np
import torch
from threadpoolctl import threadpool_limits
from torch import nn

from data_pipeline.aotm import file_hash
from deployment.quality import context, music_encoder, music_fit
from deployment.quality.candidates import FEATURES
from deployment.quality.report import OUT
from mlops.bundle import require

ROOT = Path("artifacts/quality/listwise_v1")
PROTOCOL = Path("docs/listwise_protocol.md")
RESULT = OUT / "listwise.json"
SEEDS = (42, 43, 44)
COLUMNS = FEATURES + context.EXTRA + music_encoder.WALKS
MULTIPLIER = np.array(
    [
        10000
        if k in music_encoder.WALKS
        else 200
        if k.startswith("rr_") or k.endswith("_rank")
        else 1
        for k in COLUMNS
    ],
    np.float32,
)


def binding():
    return {
        p.name: file_hash(p)
        for p in (
            Path(__file__),
            Path(music_encoder.__file__),
            Path(music_fit.__file__),
            PROTOCOL,
            music_fit.BASE,
        )
    }


def candidates(ctx, graph, a, d):
    slots = list(ctx.u.generate(a, d))
    steps = graph.steps(a, d)
    for j, (idx, old, x) in enumerate(ctx.expand(a, d, slots)):
        ids = idx[old]
        require(np.array_equal(ids, slots[j][0]), "Changed union")
        raw = np.column_stack((x[old], graph.features(steps, j, ids)))
        yield ids, np.arcsinh(raw * MULTIPLIER)


def network():
    return nn.Sequential(
        nn.Linear(len(COLUMNS), 64),
        nn.SiLU(),
        nn.Dropout(0.1),
        nn.Linear(64, 32),
        nn.SiLU(),
        nn.Linear(32, 1),
    )


def scale(x, mean, std):
    return np.clip((x - mean) / std, -8, 8)


def pack(groups, labels):
    n = len(labels)
    require(
        n == len(groups) > 0
        and all(0 <= j < len(x) for j, x in zip(labels, groups, strict=True)),
        "Bad slot",
    )
    width = max(map(len, groups))
    count = sum(map(len, groups))
    sums = np.zeros(len(COLUMNS), float)
    squares = np.zeros_like(sums)
    for g in groups:
        sums += g.sum(axis=0, dtype=np.float64)
        squares += np.square(g, dtype=np.float64).sum(axis=0)
    mean = sums / count
    std = np.sqrt(np.maximum(squares / count - mean**2, 1e-10))
    mean, std = mean.astype(np.float32), std.astype(np.float32)
    data = np.zeros((n, width, len(COLUMNS)), dtype=np.float32)
    mask = np.full((n, width), -np.inf, dtype=np.float32)
    for i, g in enumerate(groups):
        data[i, : len(g)] = scale(g, mean, std)
        mask[i, : len(g)] = 0
    require(np.isfinite(data).all(), "Nonfinite normalization")
    return (
        (
            torch.from_numpy(data),
            torch.from_numpy(mask),
            torch.tensor(labels, dtype=torch.long),
        ),
        mean,
        std,
        count,
    )


def prepare(ctx, train, prior):
    graph = music_encoder.Walks(ctx.u.play)
    groups, labels = [], []
    total = 0
    for i, (a, b, c, d) in enumerate(train, 1):
        for (ids, x), t in zip(candidates(ctx, graph, a, d), (b, c), strict=True):
            total += len(ids)
            position = np.flatnonzero(ids == t)
            if len(position):
                require(len(position) == 1 and t >= 0, "Ambiguous target")
                groups.append(x)
                labels.append(int(position[0]))
        if i % 500 == 0:
            print(i, "supervision sources", flush=True)
    old = prior["fit"]["control"]
    require(
        total == old["candidates"] and len(groups) == old["hits"], "Changed supervision"
    )
    return pack(groups, labels)


def train_one(seed, tensors, device):
    torch.manual_seed(seed)
    model = network().to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.002, weight_decay=0.01)
    data, mask, labels = tensors
    rng = np.random.default_rng(seed)
    losses = []
    for _ in range(8):
        parts = []
        for ids in torch.tensor(rng.permutation(len(labels)), device=device).split(32):
            x = data.index_select(0, ids)
            logits = model(x).squeeze(-1) + mask.index_select(0, ids)
            loss = nn.functional.cross_entropy(logits, labels.index_select(0, ids))
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
            parts.append(loss.detach())
        losses.append(float(torch.stack(parts).mean().item()))
    require(np.isfinite(losses).all(), "Nonfinite fit")
    return model.cpu().eval(), losses


def fit():
    require(not ROOT.exists() and not RESULT.exists(), "Preserve EX117")
    start = perf_counter()
    sources = binding()
    ctx, train, _, prior = music_fit.inputs()
    tensors, mean, std, count = prepare(ctx, train, prior)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    prep = perf_counter() - start
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=False)
    with (ROOT / "scale.npz").open("xb") as f:
        np.savez(f, mean=mean, std=std)
    info: dict = {
        "binding": sources,
        "device": device,
        "torch": str(torch.__version__),
        "rows": count,
        "slots": len(tensors[2]),
        "features": len(COLUMNS),
        "prepare_s": prep,
        "scale": file_hash(ROOT / "scale.npz"),
        "train": prior["fit"]["config"]["train_digest"],
        "models": {},
    }
    print("training on", device, count, "alternatives", flush=True)
    loaded = [t.to(device) for t in tensors]
    del tensors
    for seed in SEEDS:
        before = perf_counter()
        model, loss = train_one(seed, loaded, device)
        path = ROOT / f"model-{seed}.pt"
        with path.open("xb") as f:
            torch.save(model.state_dict(), f)
        info["models"][str(seed)] = {
            "hash": file_hash(path),
            "training_loss": loss,
            "seconds": perf_counter() - before,
        }
        print("seed", seed, "last loss", loss[-1], flush=True)
    require(binding() == sources, "Source drift")
    info.update(
        total_s=perf_counter() - start,
        peak_mac_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    with (ROOT / "fit.json").open("x") as f:
        print(json.dumps(info, indent=2, allow_nan=False), file=f)


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        fit()
