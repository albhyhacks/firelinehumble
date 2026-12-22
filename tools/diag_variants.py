"""DIAGNOSTIC COPY of arrival51.py with switches for ablation (docs/v5/DIAG_PROTOCOL.md). Defaults reproduce v5.1. Not a candidate.

v5.1, experimental (docs/v5/PROTOCOL_V51.md): v5 with a sign flag and outlier floor per source, barrier-aware reading tolerance,
cluster-based spot proposals, a fused numba posterior, and an area-error step. v5 (tools/arrival.py) is kept unchanged.

v5 text follows.

A particle is one complete story of the fire: when and where it started (plus up to three extra origins, for spot fires),
how fast it travels over burnable ground (wind, slope, fuel, a smooth irregularity field), how long each fuel burns, and
each source's clock offset. Fire reaches a cell by the quickest path over burnable cells, so barriers block it. Each source
has its own table of how often it reads each intensity in unburned, burning and burned cells. Particles are weighted by
the arrived, timestamped readings (tempered sequential Monte Carlo); the tables are refitted from the weighted particles.
Forecasts come out of the same particles: the front keeps travelling at the wind last known.
"""
import heapq

import numpy as np
from numba import njit
from scipy.ndimage import gaussian_filter

N = 64
GRID = 6                                    # irregularity field: GRID x GRID values, interpolated
SPOTS = 4
EDGES = np.array([0.15, 0.30, 0.45, 0.60, 0.75])
BINS = 6
START = np.array([[0.55, 0.25, 0.10, 0.05, 0.03, 0.02],        # unburned
                  [0.08, 0.10, 0.12, 0.18, 0.26, 0.26],        # burning
                  [0.45, 0.27, 0.13, 0.07, 0.05, 0.03]])       # burned, still warm (hardly different from unburned)
WEIGHT = 10.0
ESS = 0.30                                  # share of particles the temperature step keeps
A0, G, HS, FS, LD, T0, CL = 0, 1, 2, 3, 6, 9, 10
EPS = 0.03                                  # outlier floor: share of a source's readings that follow no pattern
FLIP0 = 0.25                                # initial share of particles that read a source upside down (the prior is 0.1)
MEAN = {A0: np.log(0.3), G: 0.1, HS: 2.0}
SD = {A0: 0.8, G: 0.1, HS: 1.5}


def layout(sources):
    spot = CL + 2 * sources                    # clock offsets, then a flip flag per source
    return spot, spot + 4 * SPOTS, spot + 4 * SPOTS + GRID * GRID


@njit(cache=True)
def field(theta, sources, ignition, ok, fuel, elevation, wind_u, wind_v, horizon, k0=1e9, shift=0.0):
    """Arrival time of every cell (inf when not reached before `horizon`), by quickest path over burnable cells."""
    spot = 10 + 2 * sources
    noise = np.empty(N * N)
    base = spot + 4 * SPOTS
    for y in range(N):
        for x in range(N):
            fy, fx = y / (N - 1) * (GRID - 1), x / (N - 1) * (GRID - 1)
            y0, x0 = min(int(fy), GRID - 2), min(int(fx), GRID - 2)
            wy, wx = fy - y0, fx - x0
            noise[y * N + x] = ((1 - wy) * ((1 - wx) * theta[base + y0 * GRID + x0] + wx * theta[base + y0 * GRID + x0 + 1])
                                + wy * ((1 - wx) * theta[base + (y0 + 1) * GRID + x0] + wx * theta[base + (y0 + 1) * GRID + x0 + 1]))
    arrival = np.full(N * N, np.inf)
    best = np.full(N * N, np.inf)
    heap = [(theta[9], ignition)]
    best[ignition] = theta[9]
    for j in range(SPOTS):
        if theta[spot + 4 * j] > 0.5:
            cell = int(round(theta[spot + 4 * j + 1])) * N + int(round(theta[spot + 4 * j + 2]))
            if 0 <= cell < N * N and ok[cell] and theta[spot + 4 * j + 3] < best[cell]:
                best[cell] = theta[spot + 4 * j + 3]
                heapq.heappush(heap, (best[cell], cell))
    last = len(wind_u) - 1
    while len(heap) > 0:
        t, a = heapq.heappop(heap)
        if t > horizon:
            break
        if t >= arrival[a]:
            continue
        arrival[a] = t
        ya, xa = a // N, a % N
        ti = min(max(int(t), 0), last)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy == 0 and dx == 0:
                    continue
                yb, xb = ya + dy, xa + dx
                if yb < 0 or yb >= N or xb < 0 or xb >= N:
                    continue
                b = yb * N + xb
                if not ok[b] or arrival[b] < np.inf:
                    continue
                d = np.sqrt(dy * dy + dx * dx)
                along = (wind_u[ti] * dx + wind_v[ti] * dy) / d
                climb = (elevation[b] - elevation[a]) / (100.0 * d)
                lv = theta[0] + noise[b] + theta[1] * along + theta[2] * climb + theta[3 + fuel[b] - 1]
                if t >= k0:
                    lv += shift                      # the future is less certain than the past: speed may differ after the issue time
                speed = min(max(np.exp(lv), 0.03), 4.0)
                nt = t + d / speed
                if nt < best[b]:
                    best[b] = nt
                    heapq.heappush(heap, (nt, b))
    return arrival


@njit(cache=True)
def loglik(arrival, theta, sources, ok, fuel, cell, step, source, bin_, ptable, eps, barrier_tol):
    """Log probability of the arrived readings given one particle's arrival field. A reading may belong to its cell or to a
    burnable neighbour (positions and fronts are not exact); a barrier cell never stands in for the cell, so fire is not
    explained across a barrier. A source may be read upside down (flip flag); a floor of EPS keeps a few wild readings
    from deciding the fit."""
    length = np.exp(theta[6:9])
    total = 0.0
    for i in range(len(cell)):
        c = cell[i]
        y, x = c // N, c % N
        t = step[i] - theta[10 + source[i]]
        b = bin_[i]
        if theta[10 + sources + source[i]] > 0.5:
            b = BINS - 1 - b
        mix, count = 0.0, 0
        for j in range(5):
            yy, xx = y, x
            if j == 1:
                yy = min(y + 1, N - 1)
            elif j == 2:
                yy = max(y - 1, 0)
            elif j == 3:
                xx = min(x + 1, N - 1)
            elif j == 4:
                xx = max(x - 1, 0)
            q = yy * N + xx
            if j > 0 and barrier_tol and not ok[q]:
                continue
            a = arrival[q]
            if t < a:
                state = 0
            elif t < a + length[fuel[q] - 1]:
                state = 1
            else:
                state = 2
            mix += ptable[source[i], state, b]
            count += 1
        mix = mix / count
        total += np.log((1 - eps) * mix + eps / BINS)
    return total


@njit(cache=True)
def prior(theta, sources, kmax):
    spot = CL + 2 * sources
    base = spot + 4 * SPOTS
    end = base + GRID * GRID
    lp = -0.5 * ((theta[A0] - np.log(0.3)) / 0.8) ** 2 - 0.5 * ((theta[G] - 0.1) / 0.1) ** 2 - 0.5 * ((theta[HS] - 2.0) / 1.5) ** 2
    lp += -0.5 * np.sum((theta[FS:FS + 3] / 0.5) ** 2) - 0.5 * np.sum(((theta[LD:LD + 3] - np.log(8)) / 0.8) ** 2)
    lp += -0.5 * (theta[T0] / 2.0) ** 2 - 0.5 * np.sum((theta[CL:CL + sources] / 1.5) ** 2)
    lp += -0.5 * np.sum((theta[base:end] / 0.45) ** 2)
    for j in range(sources):
        lp += np.log(0.1) if theta[CL + sources + j] > 0.5 else np.log(0.9)
    for j in range(SPOTS):
        s = spot + 4 * j
        lp += np.log(0.15) if theta[s] > 0.5 else np.log(0.85)
        if theta[s] > 0.5 and not (0 <= theta[s + 1] < N and 0 <= theta[s + 2] < N and 0 <= theta[s + 3] <= kmax):
            return -np.inf
    low, high = theta[LD:LD + 3].min(), theta[LD:LD + 3].max()
    if not (np.log(0.8) < low and high < np.log(60)) or abs(theta[T0]) > 8:
        return -np.inf
    return lp


@njit(cache=True)
def post(theta, sources, kmax, ignition, ok, fuel, elevation, wind_u, wind_v, horizon, cell, step, source, bin_, ptable, eps, barrier_tol):
    """Prior, log likelihood and arrival field in one call (profile: dispatch and Python overhead were a quarter of the time)."""
    lp = prior(theta, sources, kmax)
    if not np.isfinite(lp):
        return -np.inf, -np.inf, np.zeros(N * N)
    arrival = field(theta, sources, ignition, ok, fuel, elevation, wind_u, wind_v, horizon)
    return lp, loglik(arrival, theta, sources, ok, fuel, cell, step, source, bin_, ptable, eps, barrier_tol), arrival


def start(rng, sources, count):
    spot, base, end = layout(sources)
    theta = np.zeros((count, end))
    theta[:, A0] = rng.normal(MEAN[A0], SD[A0], count)
    theta[:, G] = rng.normal(MEAN[G], SD[G], count)
    theta[:, HS] = rng.normal(MEAN[HS], SD[HS], count)
    theta[:, FS:FS + 3] = rng.normal(0, 0.5, (count, 3))
    theta[:, LD:LD + 3] = rng.normal(np.log(8), 0.8, (count, 3)).clip(0.0, 4.0)
    theta[:, T0] = rng.normal(0, 1.0, count).clip(-6, 6)
    theta[:, CL:CL + sources] = rng.normal(0, 1.5, (count, sources))
    theta[:, CL + sources:CL + 2 * sources] = (rng.random((count, sources)) < FLIP0).astype(float)
    theta[:, base:end] = rng.normal(0, 0.45, (count, GRID * GRID))
    return theta


FUTURE_SD = 0.5                             # spread of the speed shift after the issue time
BLUR, SCALE = 3.0, 0.7                      # front position uncertainty (cells) and reliability of the forecast: set on
#                                             development seeds 12-23 of SIM2 by new-area Brier skill, before the test seeds
DRAWS = 4


def run(readings, k, ignition, burnable, fuel, elevation, wind_u, wind_v, particles=64, sweeps=2, seed=0, rounds=3, future_sd=None, eps=EPS, barrier_tol=True, flip=True, cluster=True, spots=SPOTS, particles_flip0=FLIP0, v5_spot=False):
    """Chances at step k, arrival statistics and forecasts, from readings that had arrived by k."""
    rng = np.random.default_rng(seed)
    d = readings[(readings["available_step"] <= k) & (readings["event_step"] >= 0)]
    d = d.drop_duplicates(["source_id", "cell", "event_step", "value"])
    names, source = np.unique(d["source_id"].to_numpy(), return_inverse=True)
    sources = max(len(names), 1)
    cell, step = d["cell"].to_numpy().astype(np.int64), d["event_step"].to_numpy().astype(np.float64)
    bins = np.digitize(d["value"].to_numpy(), EDGES).astype(np.int64)
    source = source.astype(np.int64)
    ok = np.asarray(burnable, bool).ravel().copy()
    ok[ignition] = True
    f1 = np.clip(np.asarray(fuel).ravel().astype(np.int64), 1, 3)
    el = np.asarray(elevation, float).ravel()
    wu, wv = np.asarray(wind_u, float)[:k + 1], np.asarray(wind_v, float)[:k + 1]
    horizon = k + 8.0
    counts = np.tile(WEIGHT * START, (sources, 1, 1))
    logtable = counts / counts.sum(2, keepdims=True)                              # (probabilities, despite the name)
    kmax = float(k)
    ignition = int(ignition)
    high, low = d["value"].to_numpy() > 0.6, d["value"].to_numpy() < 0.4

    def posterior(theta, table, beta):
        lp, ll, arrival = post(theta, sources, kmax, ignition, ok, f1, el, wu, wv, horizon, cell, step, source, bins, table, eps, barrier_tol)
        if not np.isfinite(lp):
            return -np.inf, -np.inf, None
        return lp + beta * ll, ll, arrival

    pop = start(rng, sources, particles)
    pop[:, CL + sources:CL + 2 * sources] = (rng.random((particles, sources)) < particles_flip0).astype(float) if flip else 0.0
    spot_first, base_first, end_first = layout(sources)
    pop[:, base_first:end_first] = 0.0                                              # phase A: a smooth fire, no irregularity yet
    stats = [posterior(t, logtable, 0.0) for t in pop]
    ll = np.array([s[1] for s in stats])
    spot0, base, end = layout(sources)

    def move(theta, beta, table, ll_now, scale):
        """One round of block moves on one particle."""
        for block in range(5):
            new = theta.copy()
            if block == 1 and phase_a:
                continue
            if block == 2 and phase_a:
                continue
            if block == 0:
                new[:CL + sources] += rng.normal(0, 1, CL + sources) * scale[:CL + sources]
                new[T0] = np.clip(new[T0], -7.9, 7.9)
            elif block == 1:
                pick = rng.random(GRID * GRID) < 0.4
                new[base:end][pick] += rng.normal(0, 0.18, pick.sum())
            elif block == 2:
                j = rng.integers(spots)
                s = spot0 + 4 * j
                if theta[s] > 0.5 and rng.random() < 0.4:
                    new[s] = 0.0
                elif rng.random() < 0.7:
                    flipped = theta[CL + sources:CL + 2 * sources][source] > 0.5
                    now = field(theta, sources, ignition, ok, f1, el, wu, wv, horizon)
                    lone = np.flatnonzero(np.where(flipped, low, high) & (step - theta[CL + source] < now[cell] - 1))   # hot, unexplained
                    if len(lone):
                        r = lone[rng.integers(len(lone))]
                        near = lone[(np.abs(cell[lone] // N - cell[r] // N) <= 3) & (np.abs(cell[lone] % N - cell[r] % N) <= 3) & (np.abs(step[lone] - step[r]) <= 4)]
                        if not cluster or len(near) >= 2 or rng.random() < 0.15:      # a single hot reading is weak evidence
                            new[s:s + 4] = (1.0, (cell[near] // N).mean() + rng.normal(0, 0.7), (cell[near] % N).mean() + rng.normal(0, 0.7),
                                            (step[near] - theta[CL + source[near]]).min() - rng.uniform(0, 3))
                elif theta[s] > 0.5:
                    new[s + 1:s + 4] += rng.normal(0, [1.5, 1.5, 1.0])
            elif block == 3:
                if rng.random() < 0.5:
                    new[LD:LD + 3] += rng.normal(0, 0.15, 3)
                else:
                    new[A0] += rng.normal(0, 0.06)
                    new[FS:FS + 3] += rng.normal(0, 0.1, 3)
            elif not flip:
                continue
            else:
                j = CL + sources + rng.integers(sources)               # read one source upside down, or the right way up
                new[j] = 1.0 - new[j]
            if np.array_equal(new, theta):
                continue                                            # nothing was proposed: no evaluation
            lp_old = prior(theta, sources, kmax) + beta * ll_now
            lp_new, ll_new, _ = posterior(new, table, beta)
            if np.isfinite(lp_new) and np.log(rng.random()) < lp_new - lp_old:
                theta, ll_now = new, ll_new
        return theta, ll_now

    beta, stages, phase_a = 0.0, 0, True
    scale = np.concatenate([[0.12, 0.04, 0.4], np.full(3, 0.12), np.full(3, 0.12), [0.5], np.full(sources, 0.5)])
    for stage in range(rounds):
        while beta < 1.0:
            def ess_at(b2):
                w = np.exp((b2 - beta) * (ll - ll.max()))
                return w.sum() ** 2 / (w ** 2).sum()
            if ess_at(1.0) >= particles * ESS:
                new_beta = 1.0
            else:
                lo, hi = beta, 1.0
                for _ in range(40):                                # the temperature step that keeps half the particles
                    mid = (lo + hi) / 2
                    lo, hi = (mid, hi) if ess_at(mid) >= particles * ESS else (lo, mid)
                new_beta = max(lo, beta + 1e-4)
            stages += 1
            w = np.exp((new_beta - beta) * (ll - ll.max()))
            w /= w.sum()
            keep = rng.choice(particles, particles, p=w)
            pop, ll = pop[keep], ll[keep]
            beta = new_beta
            spread = pop.std(0)[:CL + sources]
            scale = np.maximum(0.5 * spread, 1e-3)
            for _ in range(sweeps):
                for i in range(particles):
                    pop[i], ll[i] = move(pop[i], beta, logtable, ll[i], scale)
        if phase_a:                                                                   # phase B: now the irregularity and the spot fires
            phase_a = False
            pop[:, base_first:end_first] = rng.normal(0, 0.45, (particles, GRID * GRID))
            stats = [posterior(t, logtable, 0.0) for t in pop]
            ll = np.array([s_[1] for s_ in stats])
            beta = 0.0
            continue
        arrivals = [field(t, sources, ignition, ok, f1, el, wu, wv, horizon) for t in pop]
        if stage + 1 == rounds:
            break
        counts = np.tile(WEIGHT * START, (sources, 1, 1))                         # refit each source's reading table
        for t, a in zip(pop, arrivals):
            time = step - t[CL + source]
            b_ = np.where(t[CL + sources:CL + 2 * sources][source] > 0.5, BINS - 1 - bins, bins)
            state = np.where(time < a[cell], 0, np.where(time < a[cell] + np.exp(t[LD + f1[cell] - 1]), 1, 2))
            np.add.at(counts, (source, state, b_), 1.0 / particles)
        logtable = counts / counts.sum(2, keepdims=True)
        stats = [posterior(t, logtable, 1.0) for t in pop]
        ll = np.array([s[1] for s in stats])
        for _ in range(3):
            for i in range(particles):
                pop[i], ll[i] = move(pop[i], 1.0, logtable, ll[i], scale)
        beta = 1.0
    arrivals = np.array([field(t, sources, ignition, ok, f1, el, wu, wv, horizon) for t in pop])
    length = np.exp(pop[:, LD:LD + 3])[:, f1 - 1].T if False else np.exp(pop[:, LD:LD + 3])
    burn = length[:, f1 - 1]                                                       # [particle, cell]
    affected = (arrivals <= k).mean(0).reshape(N, N)
    burning = ((arrivals <= k) & (arrivals + burn > k)).mean(0).reshape(N, N)
    sd = FUTURE_SD if future_sd is None else future_sd
    shifts = rng.normal(0, sd, (particles, DRAWS))
    ahead = np.array([field(pop[i], sources, ignition, ok, f1, el, wu, wv, horizon, float(k), shifts[i, j]) for i in range(particles) for j in range(DRAWS)])
    new = lambda h: ((ahead > k) & (ahead <= k + h)).mean(0).reshape(N, N)
    clean = np.where(np.isfinite(arrivals), arrivals, np.nan)
    with np.errstate(all="ignore"):
        mean_arrival = np.nanmedian(clean, axis=0).reshape(N, N)
    tables = {str(n): logtable[i].round(3).tolist() for i, n in enumerate(names)}
    free = ok.reshape(N, N) * (1 - affected)
    calibrated = lambda h: np.clip(gaussian_filter(new(h), BLUR) * SCALE, 0, 1) * free
    return {"affected": affected * ok.reshape(N, N), "burning": burning * ok.reshape(N, N), "new30": calibrated(3),
            "new60": calibrated(6), "new60_raw": new(6) * ok.reshape(N, N), "arrival": mean_arrival, "clock": dict(zip(map(str, names), pop[:, CL:CL + sources].mean(0).round(2))), "flipped": dict(zip(map(str, names), pop[:, CL + sources:CL + 2 * sources].mean(0).round(2))),
            "stages": stages, "ll_mean": float(ll.mean()), "ll_max": float(ll.max()), "spots_active": float((pop[:, spot0::4][:, :SPOTS] > 0.5).mean()), "tables": tables, "readings": len(cell)}
