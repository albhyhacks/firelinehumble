"""v4, experimental: a probabilistic fire state from timestamped, fallible sensor readings (PROTOCOL_STATE.md).

In each direction from the ignition the front's distance over time is a hidden Markov chain: it stays, or moves one or two
cells a step. A cell beyond it is unburned, one within the burning band is burning, one behind the band is burned. Every
source reads the three with its own unknown rates. The rates, the speed in each direction and the band's depth are
estimated from the packets that had arrived. Forward-backward is exact per direction; expectation-maximisation fits it.
Spot fires are outside this model.
"""
import numpy as np

N = 64
SECTORS, FAR = 16, 70
DEPTHS = np.array([1, 2, 3, 5, 8])                  # cells burning behind the front: the uncertain burn duration
MOVE = np.array([0.85, 0.13, 0.02])                 # prior chance of 0, 1, 2 cells a step
RATES = np.array([0.05, 0.5, 0.08])                 # prior chance of a hot reading: unburned, burning, burned
WEIGHT = 40.0                                       # pseudo-readings behind RATES, per source
HOT = 0.7
ROUNDS = 6


def _classes():
    """[depth, front distance, cell distance] -> 0 unburned, 1 burning, 2 burned."""
    w, r, d = DEPTHS[:, None, None], np.arange(FAR)[None, :, None], np.arange(FAR)[None, None, :]
    return np.where(d > r, 0, np.where(d > r - w, 1, 2))


def _chain(like, move):
    """like [depth, sector, step, distance] as logs, move [sector, 3]. Posterior of the distance, and each depth's chance."""
    depths, sectors, steps, _ = like.shape
    top = like.max(3)
    seen = np.exp(like - top[..., None])
    m = move.T[:, None, :, None]
    forward = np.zeros((depths, sectors, steps, FAR))
    forward[:, :, 0, 0] = 1
    total = np.zeros((depths, sectors))
    for t in range(1, steps):
        before = forward[:, :, t - 1]
        now = before * m[0]
        now[..., 1:] += before[..., :-1] * m[1]
        now[..., 2:] += before[..., :-2] * m[2]
        now *= seen[:, :, t]
        norm = now.sum(-1)
        forward[:, :, t] = now / norm[..., None]
        total += np.log(norm) + top[:, :, t]
    back = np.ones((depths, sectors, steps, FAR))
    moved = np.zeros((sectors, 3, depths))
    for t in range(steps - 2, -1, -1):
        after = back[:, :, t + 1] * seen[:, :, t + 1]
        ways = np.zeros((3, depths, sectors, FAR))
        ways[0] = after * m[0]
        ways[1, ..., :-1] = after[..., 1:] * m[1]
        ways[2, ..., :-2] = after[..., 2:] * m[2]
        now = ways.sum(0)
        joint = forward[:, :, t] * ways                                  # [move, depth, sector, from]
        moved += (joint.sum(3) / joint.sum((0, 3)).clip(1e-300)).transpose(2, 0, 1)
        back[:, :, t] = now / now.sum(-1, keepdims=True).clip(1e-300)
    post = forward * back
    post /= post.sum(-1, keepdims=True).clip(1e-300)
    depth = np.exp(total - total.max(0))
    depth /= depth.sum(0)
    return post, depth, (moved * depth.T[:, None, :]).sum(2)


def estimate(t, scenario, k, ignition, burnable, rounds=ROUNDS):
    """Chances at step k of burning and affected, arrival steps and what carry() needs. Uses arrived packets only."""
    d = t[(t["scenario_id"] == scenario) & (t["available_step"] <= k) & (t["event_step"] <= k) & (t["event_step"] >= 0)]
    names, source = np.unique(d["source_id"].to_numpy(), return_inverse=True)
    sources = max(len(names), 1)
    step, cell = d["event_step"].to_numpy().astype(int), d["cell"].to_numpy().astype(int)
    hot = (d["value"].to_numpy() >= HOT).astype(int)
    y0, x0 = divmod(ignition, N)
    can = np.asarray(burnable, bool).reshape(N, N).copy()
    can[y0, x0] = True
    yy, xx = np.mgrid[0:N, 0:N]
    away = np.ceil(np.hypot(yy - y0, xx - x0)).astype(int).ravel()
    turn = (np.arctan2(yy - y0, xx - x0).ravel() / (2 * np.pi) * SECTORS) % SECTORS
    counts = np.zeros((SECTORS, k + 1, FAR, sources, 2))
    low = np.floor(turn[cell]).astype(int)
    for shift, weight in ((-1, 0.25), (0, 0.5), (1, 0.25)):             # neighbouring directions share readings
        np.add.at(counts, ((low + shift) % SECTORS, step, away[cell], source, hot), weight)
    classes = _classes()
    member = np.stack([classes == c for c in range(3)], -1).astype(float)              # [depth, front, cell, class]
    rates, move = np.tile(RATES, (sources, 1)), np.tile(MOVE, (SECTORS, 1))
    flat = counts.reshape(SECTORS * (k + 1), -1)
    for _ in range(rounds):
        table = np.stack([np.log(1 - rates), np.log(rates)], -1)                       # [source, class, hot]
        like = np.stack([(flat @ table.transpose(1, 0, 2)[classes[w]].transpose(1, 2, 3, 0).reshape(-1, FAR)) for w in range(len(DEPTHS))])
        post, depth, moved = _chain(like.reshape(len(DEPTHS), SECTORS, k + 1, FAR), move)
        move = (moved + 60 * MOVE) / (moved.sum(1, keepdims=True) + 60)
        mixed = post * depth[:, :, None, None]
        share = sum(np.einsum("str,rdc->stdc", mixed[w], member[w], optimize=True) for w in range(len(DEPTHS)))
        heard = np.einsum("ntdso,ntdc->sco", counts, share, optimize=True)             # [source, class, hot]
        rates = (heard[..., 1] + WEIGHT * RATES) / (heard.sum(-1) + WEIGHT)
        rates[:, 1] = np.maximum(rates[:, 1], rates[:, 0] + 0.05)
    last = mixed[:, :, k]                                                              # [depth, sector, front]
    low = np.floor(turn - 0.5).astype(int) % SECTORS
    part = (turn - 0.5 - np.floor(turn - 0.5))

    def onto_cells(per_sector):                                                        # [sector, distance] -> grid
        value = (1 - part) * per_sector[low, away] + part * per_sector[(low + 1) % SECTORS, away]
        return value.reshape(N, N)

    affected = onto_cells(sum(last[w] @ member[w][..., 1:].sum(-1) for w in range(len(DEPTHS))))
    burning = onto_cells(sum(last[w] @ member[w][..., 1] for w in range(len(DEPTHS))))
    affected, burning = affected.clip(0, 1) * can, burning.clip(0, 1) * can
    affected[y0, x0] = 1.0
    reach = np.stack([onto_cells(np.cumsum(mixed[:, :, s].sum(0)[:, ::-1], 1)[:, ::-1]) for s in range(k + 1)]) >= 0.5
    return {"burning": np.minimum(burning, affected), "affected": affected,
            "arrival": np.where(reach.any(0), reach.argmax(0), -1), "front": last.sum(0), "move": move,
            "can": can, "away": away, "turn": turn, "depth": (depth * DEPTHS[:, None]).sum(0),
            "rates": {str(n): [round(float(v), 3) for v in rates[i]] for i, n in enumerate(names)}}


def carry(made, steps=(3, 6)):
    """Front velocity: each direction's front run on at its estimated speed. Chance of being newly affected."""
    away, turn = made["away"], made["turn"]
    low = np.floor(turn - 0.5).astype(int) % SECTORS
    part = turn - 0.5 - np.floor(turn - 0.5)

    def reached(front):
        tail = np.cumsum(front[:, ::-1], 1)[:, ::-1]
        return ((1 - part) * tail[low, away] + part * tail[(low + 1) % SECTORS, away]).reshape(N, N)

    front, move = made["front"].copy(), made["move"].T[:, :, None]
    start, out = reached(front), []
    for s in range(1, max(steps) + 1):
        now = front * move[0]
        now[:, 1:] += front[:, :-1] * move[1]
        now[:, 2:] += front[:, :-2] * move[2]
        front = now
        if s in steps:
            out.append((reached(front) - start).clip(0, 1) * made["can"])
    return out
