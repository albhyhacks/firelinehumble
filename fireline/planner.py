"""Choose between keeping the plan, attacking the fire directly and cutting a line further out."""
import re
from dataclasses import replace

import numpy as np
from scipy.ndimage import binary_dilation, binary_fill_holes, distance_transform_edt, gaussian_filter, label
from scipy.optimize import linear_sum_assignment

from . import CONFIG
from .policies import nearest
from .rollout import Forecast
from .snapshot import N, STEP, wind_by_step
from .units import IDLE, TRAVELLING, C, can_finish, route

P = CONFIG["planner"]
FAR = 1e6  # minutes, stands in for "cannot get there"


def lines(obs):
    """Every arc and full ring around the fire: name -> cells to cut, in order along the line."""
    lit = obs.ignition < np.inf
    away = distance_transform_edt(~lit)
    middle = np.argwhere(lit).mean(axis=0)
    rows, cols = np.mgrid[:N, :N]
    bearing = np.degrees(np.arctan2(cols - middle[1], middle[0] - rows)) % 360  # clockwise from north
    todo = obs.snap.burnable & (obs.cut_time == np.inf) & ~lit
    out, seen = {}, set()
    for off in P["stand_off"]:
        inside = binary_fill_holes(away <= off - 1)
        ring = binary_dilation(inside, np.ones((3, 3))) & ~inside  # 4-connected, so diagonals cannot leak
        arcs = [(f"ring {off}", ring, 0.0)]
        for h in range(P["headings"]):
            heading = h * 360 / P["headings"]
            turn = np.abs((bearing - heading + 180) % 360 - 180)
            for width in P["half_width"]:
                parts, count = label(ring & (turn <= width))  # 4-neighbour connection by default
                if count:
                    sizes = np.bincount(parts.ravel())[1:]
                    arcs.append((f"line {heading:.0f} deg, {off} out, {width} wide",
                                 parts == 1 + sizes.argmax(), heading))
        for name, cells, heading in arcs:
            cells = np.argwhere(cells & todo)
            key = cells.tobytes()
            if len(cells) and key not in seen:
                seen.add(key)
                angle = (bearing[cells[:, 0], cells[:, 1]] - heading + 180) % 360
                out[name] = cells[np.argsort(angle, kind="stable")]
    return out


class Crews:
    """When each crew could reach and cut cells, if fire stays out of the way."""

    def __init__(self, obs, cut_min):
        self.now, self.cut_min = obs.now, cut_min.reshape(N, N)
        self.arrive = [route(obs.snap, obs.danger, u.cell, obs.now)[0] for u in obs.units]
        self.free = [u.rest_left + (self.cut_min[u.target] - u.worked if u.worked > 0 else 0.0) for u in obs.units]
        self.since = [u.since_rest + (u.worked > 0) for u in obs.units]

    def split(self, cells):
        """Share a line out: (cells per crew, planned finishing minute for each of them)."""
        parts = np.array_split(cells, min(len(self.arrive), len(cells)))
        ends = np.array([[p[0], p[-1]] for p in parts])
        reach = np.array([a[ends[:, :, 0], ends[:, :, 1]] + f for a, f in zip(self.arrive, self.free)])
        reach = np.where(np.isfinite(reach), reach, FAR)
        work = np.array([self.cut_min[p[:, 0], p[:, 1]].sum() for p in parts])
        who, which = linear_sum_assignment(reach.min(axis=2) + work)
        share = [np.empty((0, 2), int) for _ in self.arrive]
        done = [np.empty(0) for _ in self.arrive]
        for i, j in zip(who, which):
            share[i] = parts[j] if reach[i, j, 0] <= reach[i, j, 1] else parts[j][::-1]
            done[i] = self._finish(share[i], reach[i, j].min(), self.since[i])
        return share, done

    def _finish(self, cells, start, since):
        minutes = self.cut_min[cells[:, 0], cells[:, 1]]
        hop = np.hypot(*np.diff(cells, axis=0, prepend=cells[:1]).T) * 100 / C["travel_m_per_min"]
        t, out = start, []
        for need, walk in zip(minutes, hop * minutes / C["cut_min"]):
            t += walk + need
            out.append(t)
            since += 1
            if since >= C["cells_before_rest"]:
                t, since = t + C["rest_min"], 0
            t = np.ceil(t / STEP) * STEP  # the next order comes at the next decision step
        return np.array(out)


def on_time(share, done, fire_arrival):
    """Is every cell of the line cut before the forecast fire gets there?"""
    return all((d < fire_arrival[c[:, 0], c[:, 1]]).all() for c, d in zip(share, done) if len(c))


DIRECT = "direct attack"


def turned(wind, degrees, factor):
    """Wind vector turned clockwise and scaled."""
    a = np.radians(degrees)
    u, v = wind
    return factor * np.array([u * np.cos(a) + v * np.sin(a), v * np.cos(a) - u * np.sin(a)])


class Superseded(Exception):
    """What the plan was being made for has changed. The planner is left as it was."""


def describe(name):
    """(ATTACK or FALL BACK, the choice in plain words)."""
    if name == DIRECT:
        return "ATTACK", "Attack the fire edge directly"
    if name == "present line":
        return "FALL BACK", "Keep cutting the present line"
    numbers = [int(x) for x in re.findall(r"\d+", name)]
    off = numbers[0] if name.startswith("ring") else numbers[1]
    if name.startswith("ring"):
        where = "all round the fire"
    else:
        sides = ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"]
        where = f"on the {sides[round(numbers[0] / 45) % 8]} side"
    if off == 1:
        return "ATTACK", f"Cut along the fire edge {where}"
    return "FALL BACK", f"Fall back and cut a line {off * 100:.0f} m out, {where}"


class Planner:
    """A policy with memory: its present plan, and why it was chosen."""

    def __init__(self, ignition=None, only=None, each=map):
        self.each = each  # runs the forecasts of the seeds; a thread pool's map gives the same results sooner
        self.only = only  # "ATTACK" or "FALL BACK" leaves the other kind out, to test what choosing is worth
        self.ignition, self.posts = ignition, None  # chance of a new fire per cell, and where crews wait for one
        self.name, self.queues = None, None  # queues: cells still to cut per crew, None for direct attack
        self.planned_at, self.wind = None, None
        self.decisions = []
        self.stale = lambda: False  # asked while deciding; True gives up, a new decision is coming

    def _go_on(self):
        if self.stale():
            raise Superseded

    def __call__(self, obs):
        if not np.isfinite(obs.danger).any():
            return {}  # nothing can ignite any more
        switched = self.due(obs) and self.decide(obs)
        return self.orders(obs, switched)

    def waits(self, obs):
        """Once the fire is contained: a waiting place per crew, near likely new fires and valuable land."""
        if self.ignition is None or self.posts is not None:
            return {}
        open_land = obs.snap.burnable & (obs.ignition == np.inf) & (obs.cut_time == np.inf)
        worth = gaussian_filter(np.where(open_land, self.ignition * obs.snap.value, 0.0), 2, mode="constant")
        worth[obs.snap.blocked] = 0
        rows, cols = np.mgrid[:N, :N]
        posts = []
        while len(posts) < len(obs.units) and worth.max() > 0:
            r, c = (int(x) for x in np.unravel_index(worth.argmax(), worth.shape))
            posts.append((r, c))
            worth[np.hypot(rows - r, cols - c) < CONFIG["ai"]["post_gap_cells"]] = 0
        far = np.array([[np.hypot(u.row - r, u.col - c) for r, c in posts] for u in obs.units]).reshape(-1, len(posts))
        self.posts = {obs.units[i].id: posts[j] for i, j in zip(*linear_sum_assignment(far))}
        return self.posts

    def due(self, obs):
        if self.planned_at is None or obs.now - self.planned_at >= P["replan_min"]:
            return True
        if np.hypot(*(obs.snap.wind_uv[-1] - self.wind)) > P["wind_change"]:
            return True
        return bool(self.queues) and not any(self._left(obs)) and all(u.state == IDLE for u in obs.units)

    def _left(self, obs):
        """The present line without cells that are cut or burned."""
        return [[c for c in q if obs.cut_time[c] == np.inf and obs.ignition[c] == np.inf] for q in self.queues]

    def decide(self, obs):
        """Score every choice on the same random fires. Returns True if the plan changed."""
        f = Forecast(obs, wind_by_step(obs.snap, obs.now + 1), P["horizon_min"], P["danger_min"])
        seeds = [P["forecast_seed"] + k for k in range(P["fires"])]
        value = obs.snap.value / obs.snap.value.mean()
        weight = (1 - P["value_weight"] + P["value_weight"] * value).ravel() * (f.lit == np.inf)

        def cost(lit, cut):
            return weight[lit < np.inf].sum() + P["cut_cost"] * ((cut < np.inf) & (f.cut == np.inf)).sum()

        def mean_ha(fires):
            return float(np.mean([(lit < np.inf).sum() for lit, *_ in fires]))

        idle = list(self.each(f.play, seeds))
        arrival = np.quantile([lit for lit, *_ in idle], P["late_quantile"], axis=0, method="lower").reshape(N, N)
        crews, screened = Crews(obs, f.cut_min), []
        for name, cells in lines(obs).items():
            self._go_on()
            if self.only and describe(name)[0] != self.only:
                continue
            share, done = crews.split(cells)
            if on_time(share, done, arrival):
                cut = np.full(N * N, np.inf)
                for c, d in zip(share, done):
                    cut[c[:, 0] * N + c[:, 1]] = d
                played = self.each(lambda s: f.play(s, cut=cut), seeds)
                screened.append((np.mean([cost(*x[:2]) for x in played]), name, share))
        screened.sort(key=lambda x: x[0])

        options = {DIRECT: None}
        for _, name, share in screened[:P["shortlist"]]:
            options[name] = [[(int(r), int(c)) for r, c in part] for part in share]
        present = DIRECT if self.queues is None else "present line"
        if self.planned_at is not None and self.queues is not None:
            options[present] = self._left(obs)
        if self.only == "FALL BACK" and len(options) > 1:
            del options[DIRECT]  # without any line to cut in time, attacking is all that is left

        def play(f, name):
            self._go_on()
            queues = options[name] or [[] for _ in obs.units]
            flat = [[r * N + c for r, c in q] for q in queues]
            return list(self.each(lambda s: f.play(s, flat, keep_targets=name in (DIRECT, "present line")), seeds))

        fires = {name: play(f, name) for name in options}
        score = {name: float(np.mean([cost(lit, cut) for lit, cut, _ in x])) for name, x in fires.items()}
        self._go_on()  # the last chance: from here on the planner changes
        order = sorted(score, key=score.get)
        best = order[0]
        if self.planned_at is not None and present in score and score[best] > (1 - P["switch_gain"]) * score[present]:
            best = present
        switched = self.planned_at is None or best != present
        other = next((n for n in order if n != best), None)

        self._last = (f, options, best, seeds)
        self.options = {n: {"forecast_ha": mean_ha(fires[n]), "held_share": float(np.mean([h for *_, h in fires[n]])),
                            "cells": sorted({c for q in options[n] or [] for c in q})} for n in order}
        self.before = (self.name, self.queues)
        if switched:
            self.name, self.queues = best, options[best]
        elif self.queues is not None:
            self.queues = options[present]
        self.planned_at, self.wind = obs.now, obs.snap.wind_uv[-1]
        self.decisions.append({
            "now": obs.now, "choice": self.name, "switched": switched, "runner_up": other,
            "choices_scored": len(screened) + 1 + (present in options and present != DIRECT),
            "forecast_ha": mean_ha(fires[best]), "runner_up_ha": mean_ha(fires[other]) if other else None,
            "no_action_ha": mean_ha(idle), "saved_ha": mean_ha(idle) - mean_ha(fires[best]),
            "held_share": float(np.mean([held for *_, held in fires[best]]))})
        return switched

    def choose(self, name):
        """A person picks another scored choice in place of the recommended one."""
        self._last = (*self._last[:2], name, self._last[3])
        self.name, self.queues = (self.before[0] if name == "present line" else name), self._last[1][name]
        d, other = self.decisions[-1], self.options[name]
        d.update(choice=self.name, switched=True, chosen_by_person=True, held_share=other["held_share"],
                 forecast_ha=other["forecast_ha"], saved_ha=d["no_action_ha"] - other["forecast_ha"],
                 runner_up=None, runner_up_ha=None)

    def explain(self):
        """The latest decision in words, with a wind check that shows confidence and changes nothing."""
        d = dict(self.decisions[-1])
        f, options, best, seeds = self._last
        wind = f.wind
        variants = [f.with_wind(turned(wind, t, s)) for t in (-P["check_turn_deg"], 0, P["check_turn_deg"])
                    for s in (1 - P["check_speed"], 1, 1 + P["check_speed"])]
        queues = [[r * N + c for r, c in q] for q in options[best] or [[] for _ in f.obs.units]]
        keep = best in (DIRECT, "present line")
        held = list(self.each(lambda k, seed: variants[k % len(variants)].play(seed, queues, keep)[2], range(len(seeds)), seeds))
        d["held_share_varied_wind"] = float(np.mean(held))
        d["headline"], what = describe(d["choice"])
        d["text"] = (f"{what}: about {d['forecast_ha']:.0f} ha burned after {P['horizon_min'] // 60} hours, "
                     f"against {d['no_action_ha']:.0f} ha with no action.")
        if d["runner_up"]:
            d["runner_up_text"] = f"{describe(d['runner_up'])[1]}, {d['runner_up_ha']:.0f} ha"
        return d

    def orders(self, obs, switched):
        if self.queues is None:
            return nearest(obs)
        orders, units, left = {}, [], self._left(obs)
        taken = {u.target for u in obs.units if u.target and not (switched and u.state == TRAVELLING)}
        for u, queue in zip(obs.units, left):
            if u.state == IDLE or (switched and u.state == TRAVELLING):
                arrive, _ = route(obs.snap, obs.danger, u.cell, obs.now)
                cell = next((c for c in queue if c not in taken and can_finish(obs.snap, obs.danger, c, arrive[c])), None)
                if cell:
                    orders[u.id] = cell
                    taken.add(cell)
                    u = replace(u, state=TRAVELLING, target=cell)
            units.append(u)
        # Crews with nothing left to do on the line attack directly.
        return {**nearest(replace(obs, units=tuple(units))), **orders}
