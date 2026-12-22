"""七组 LoRA 梯度诊断，单进程、无分片参数，依赖 PyTorch。
用法见 README.md。直接运行做自测，--demo DIR 运行 7×149 合成实验。
probe() 是通用接口，run_seven() 自动做固定划分、重复测量、汇总。
"""
import argparse
import json
import csv
import itertools
import math
import random
import statistics as stats
from pathlib import Path

import torch


def _write(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _ci(values, seed):
    if len(values) < 2:
        return None, None
    rng = random.Random(seed)
    samples = sorted(stats.fmean(rng.choices(values, k=len(values))) for _ in range(2000))
    return samples[49], samples[1949]


def _vector(params, batches, loss_fn, t_seeds, noise_seeds):
    # Average equal-sized microbatch gradients in CPU FP32, with fixed parameter offsets.
    flat = torch.zeros(sum(p.numel() for p in params), dtype=torch.float32, device="cpu")
    for ts, ns in zip(t_seeds, noise_seeds):
        try:
            batch = next(batches)
        except StopIteration as exc:
            raise ValueError("数据不足，每个 loader 至少需要 2*blocks*accumulate 个微批次") from exc
        with torch.enable_grad():
            loss = loss_fn(batch, ts, ns)
            if loss.ndim != 0 or not torch.isfinite(loss).item() or not loss.requires_grad:
                raise ValueError("loss 必须是有限、可微的标量")
            gradients = torch.autograd.grad(loss, params, allow_unused=True)
        pos = 0
        for param, grad in zip(params, gradients):
            size = param.numel()
            if grad is not None:
                flat[pos:pos+size].add_(grad.detach().reshape(-1).to("cpu", torch.float32))
            pos += size
        del gradients, grad, loss, batch
    flat.div_(len(t_seeds))
    norm = torch.linalg.vector_norm(flat).item()
    if not math.isfinite(norm):
        raise FloatingPointError("梯度出现 NaN/Inf，请检查精度或训练损失")
    if norm == 0:
        return None, 0.0
    return flat.div_(norm), norm


def probe(params, loaders, loss_fn, out_dir, *, blocks=16, accumulate=1, seed=1729):
    """参数顺序固定。loaders 为 {任务名: iterable}，loss_fn(batch, t_seed, noise_seed) 返回标量。"""
    params = tuple(params)
    if not params or not all(p.requires_grad for p in params):
        raise ValueError("只传入需要计算梯度的共享可训练参数")
    if len(set(map(id, params))) != len(params):
        raise ValueError("参数重复")
    if len(loaders) < 2 or blocks < 1 or accumulate < 1:
        raise ValueError("至少两个任务，blocks 和 accumulate 必须为正整数")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    names = list(loaders)
    iters = {name: iter(loader) for name, loader in loaders.items()}
    pairs = list(itertools.combinations_with_replacement(names, 2))
    rng = random.Random(seed)
    raw, summaries, norms = [], [], []
    for block in range(blocks):
        ts = [rng.randrange(2**31) for _ in range(accumulate)]
        gs = {}
        for name in names:
            for half in (0, 1):
                ns = [rng.randrange(2**31) for _ in range(accumulate)]
                key = name, half
                gs[key], norm = _vector(params, iters[name], loss_fn, ts, ns)
                norms.append(dict(block=block, task=name, half=half, norm=norm,
                                  t_seeds=str(ts), noise_seeds=str(ns)))
        for a, b in pairs:
            # Two matched cross-task comparisons, or one within-task comparison per block.
            for i, j in ([(0, 1)] if a == b else [(0, 0), (1, 1)]):
                x, y = gs[a, i], gs[b, j]
                cos = None if x is None or y is None else torch.dot(x, y).clamp(-1, 1).item()
                raw.append(dict(block=block, task_a=a, task_b=b, half_a=i, half_b=j, cosine=cos))
        del x, y, gs
        print(f"{out.name}: {block+1}/{blocks} blocks", flush=True)
    for a, b in pairs:
        rows = [r for r in raw if (r["task_a"], r["task_b"]) == (a, b)]
        valid = [r for r in rows if r["cosine"] is not None]
        vals = [r["cosine"] for r in valid]
        groups = [[r["cosine"] for r in valid if r["block"] == k] for k in range(blocks)]
        means = [stats.fmean(g) for g in groups if g]
        low, high = _ci(means, seed)
        summaries.append(dict(task_a=a, task_b=b, valid=len(vals), skipped=len(rows)-len(vals),
                              valid_blocks=len(means), mean_cos=stats.fmean(means) if means else None,
                              ci_low=low, ci_high=high,
                              neg_rate=stats.fmean(v < 0 for v in vals) if vals else None))
    task_rows = []
    for name in names:
        vals = [r["norm"] for r in norms if r["task"] == name]
        task_rows.append(dict(task=name, mean_norm=stats.fmean(vals), median_norm=stats.median(vals),
                              zero_grads=vals.count(0.0), batches=len(vals)))
    _write(out / "summary.csv", summaries)
    _write(out / "task_norms.csv", task_rows)
    _write(out / "pairs.csv", raw)
    _write(out / "batches.csv", norms)
    return summaries


def _self_test():
    import tempfile
    # Linear rank-1 LoRA, B initialized at zero. A and an unused parameter have zero gradients.
    a = torch.nn.Parameter(torch.tensor([[1., 0.]]))
    b = torch.nn.Parameter(torch.zeros(2, 1))
    unused = torch.nn.Parameter(torch.ones(1))
    params = [a, b, unused]
    saved = [p.detach().clone() for p in params]
    def loss_fn(target, t_seed, noise_seed):
        pred = b @ a @ torch.tensor([1., 0.])
        return (pred - target).square().mean()
    loaders = {k: [torch.tensor(v)] * 12 for k, v in
               dict(A=[1., 0.], B=[-1., 0.], C=[0., 2.], Z=[0., 0.]).items()}
    with tempfile.TemporaryDirectory() as directory:
        rows = probe(params, loaders, loss_fn, directory, blocks=3, accumulate=2)
        pairs = {(r["task_a"], r["task_b"]): r for r in rows}
        assert pairs["A", "A"]["mean_cos"] == 1
        assert pairs["A", "B"]["mean_cos"] == -1
        assert pairs["A", "B"]["neg_rate"] == 1
        assert pairs["A", "C"]["mean_cos"] == 0
        assert pairs["A", "Z"]["skipped"] == 6
        assert all(torch.equal(p, q) and p.grad is None for p, q in zip(params, saved))
        with (Path(directory) / "task_norms.csv").open() as f:
            assert [float(r["mean_norm"]) for r in csv.DictReader(f)] == [1, 1, 2, 0]
    print("PASS: synthetic LoRA only, aligned +1 / opposite -1 / orthogonal 0 / zero skipped / weights unchanged")


def _aggregate(out, names, reports):
    rows = []
    for group in zip(*reports):
        a, b = group[0]["task_a"], group[0]["task_b"]
        vals = [r["mean_cos"] for r in group if r["mean_cos"] is not None]
        valid = sum(r["valid"] for r in group)
        negative = sum(r["valid"] * (r["neg_rate"] or 0) for r in group)
        rows.append(dict(task_a=a, task_b=b, valid_seeds=len(vals),
                         negative_mean_seeds=sum(c < 0 for c in vals),
                         mean_cos=stats.fmean(vals) if vals else None,
                         min_cos=min(vals, default=None), max_cos=max(vals, default=None),
                         neg_rate=negative / valid if valid else None,
                         skipped=sum(r["skipped"] for r in group)))
    _write(out / "aggregate.csv", rows)
    for field in ("mean_cos", "neg_rate"):
        matrix = {}
        for row in rows:
            a, b = row["task_a"], row["task_b"]
            matrix[a, b] = matrix[b, a] = row[field]
        _write(out / (field + "_matrix.csv"),
               [{"dataset": a, **{b: matrix[a, b] for b in names}} for a in names])
    return rows


def run_seven(params, datasets, loss_fn, out_dir, *, collate_fn=None,
              seeds=(1729, 1730, 1731), split_seed=2026, n_probe=128,
              micro_batch=1, shuffle_split=True):
    """Each dataset has 149 stable integer indices. collate_fn receives a list of samples.
    Set shuffle_split=False for a prearranged split (probe first, holdout last).
    The caller controls all randomness inside __getitem__, collate_fn and loss_fn.
    """
    if len(datasets) != 7 or any(len(ds) != 149 for ds in datasets.values()):
        raise ValueError("需要 7 个可按整数索引的 dataset，每个恰好 149 条")
    if any(not isinstance(k, str) or not k.strip() or k == "dataset" for k in datasets):
        raise ValueError("请使用非空字符串作为任务名，保留名称 dataset 除外")
    if n_probe not in (128, 144) or micro_batch not in (1, 2, 4):
        raise ValueError("n_probe 选 128 或 144，micro_batch 选 1、2 或 4")
    seeds = tuple(seeds)
    if not seeds or not all(isinstance(x, int) for x in seeds) or len(set(seeds)) != len(seeds):
        raise ValueError("seeds 应为互不重复的整数")
    params = tuple(params)
    names = sorted(datasets)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise FileExistsError("请选择空目录，避免覆盖已有结果")
    config = dict(tasks=names, seeds=seeds, split_seed=split_seed, shuffle_split=shuffle_split,
                  n_probe=n_probe, n_holdout=149-n_probe, micro_batch=micro_batch,
                  blocks=n_probe//8, trainable_numel=sum(p.numel() for p in params),
                  torch_version=str(torch.__version__))
    (out / "config.json").write_text(json.dumps(config, ensure_ascii=False, indent=2),
                                    encoding="utf-8")
    rng = random.Random(split_seed)
    selected, split = {}, []
    for name in names:
        ids = list(range(149))
        if shuffle_split:
            rng.shuffle(ids)
        selected[name] = ids[:n_probe]
        split.extend(dict(task=name, index=i, subset="probe" if pos < n_probe else "holdout")
                     for pos, i in enumerate(ids))
    _write(out / "split.csv", split)
    reports = []
    for seed in seeds:
        rng = random.Random(seed)
        loaders, order = {}, []
        for name in names:
            ids = selected[name].copy()
            rng.shuffle(ids)
            order.extend(dict(task=name, index=i, block=pos//8, half=(pos//4)%2,
                              micro=(pos%4)//micro_batch) for pos, i in enumerate(ids))
            loaders[name] = torch.utils.data.DataLoader(
                torch.utils.data.Subset(datasets[name], ids), batch_size=micro_batch,
                shuffle=False, num_workers=0, collate_fn=collate_fn,
                generator=torch.Generator().manual_seed(seed))
        folder = out / f"seed_{seed}"
        folder.mkdir()
        _write(folder / "order.csv", order)
        reports.append(probe(params, loaders, loss_fn, folder, blocks=n_probe//8,
                             accumulate=4//micro_batch, seed=seed))
    return _aggregate(out, names, reports)


def _demo(out, n_probe):
    # No user images or checkpoints. Two synthetic tasks push in opposite directions.
    torch.manual_seed(0)
    a = torch.nn.Parameter(torch.tensor([[1., 0.]]))
    b = torch.nn.Parameter(torch.zeros(2, 1))
    params = [a, b]
    targets = [(1, 0), (-1, 0), (0, 1), (1, 1), (1, -1), (-1, 1), (0, -1)]
    datasets = {f"D{i+1}": torch.tensor(t).float() + .05 * torch.randn(149, 2)
                for i, t in enumerate(targets)}

    def loss_fn(batch, t_seed, noise_seed):
        t = torch.rand(len(batch), 1, generator=torch.Generator().manual_seed(t_seed))
        noise = torch.randn(batch.shape, generator=torch.Generator().manual_seed(noise_seed))
        pred = b @ a @ torch.tensor([1., 0.])
        return ((pred - batch - .01 * noise).square() * (1 + t)).mean()

    rows = run_seven(params, datasets, loss_fn, out, n_probe=n_probe)
    assert len(rows) == 28 and rows[1]["mean_cos"] < -.95
    print("PASS: synthetic data only. Results in", out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", metavar="DIR", help="在空目录中运行七组合成数据测试")
    parser.add_argument("--n-probe", type=int, choices=(128, 144), default=128)
    args = parser.parse_args()
    if args.demo:
        _demo(args.demo, args.n_probe)
    else:
        _self_test()
