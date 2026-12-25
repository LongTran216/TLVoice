"""Task-local advisory evidence for ordering optional raw retries.

No speech labels, no budget expansion, no persistent learning from unreviewed text.
"""
class StrategyMemory:
    def __init__(self):
        self.routes = {}

    def observe(self, route, target_ms, gain_ms):
        if not route or target_ms <= 0:
            return
        stats = self.routes.setdefault(route, [0, 0, 0])
        stats[0] += 1
        stats[1] += target_ms
        stats[2] += max(0, min(target_ms, gain_ms))

    def preferred_index(self, routes, *, min_observations=1):
        """Change baseline only with an observation on both competing routes.

        Require a 50 percentage-point advantage in proposal coverage. Unknown
        routes retain their baseline priority; no candidate is removed.
        """
        if not routes:
            return 0
        baseline = self.routes.get(routes[0])
        if not baseline or baseline[0] < min_observations:
            return 0
        best = 0
        best_rate = baseline[2] / baseline[1]
        for index, route in enumerate(routes[1:], 1):
            stats = self.routes.get(route)
            if not stats or stats[0] < min_observations:
                continue
            rate = stats[2] / stats[1]
            if rate >= baseline[2] / baseline[1] + .50 and rate > best_rate:
                best, best_rate = index, rate
        return best

    def report(self):
        return {route: dict(attempts=n, target_ms=target, gain_ms=gain)
                for route, (n, target, gain) in self.routes.items()}


class StrategyDirector:
    """Compare live evidence first; reviewed history is a cold-start hint only.

    Reviewed proposals are positive-selected, so do not pool them with live
    attempts (including failures). Neither source determines speech validity.
    """
    def __init__(self):
        self.live=StrategyMemory()
        self.reviewed=StrategyMemory()
        self.replayed=StrategyMemory()
        self._replayed_ids=set()
        self._live_ids=set()
        self._reviewed_ids=set()
        self.last_source='baseline'
        self.last_incomparable=0

    @property
    def routes(self):
        return self.live.routes.keys() | self.reviewed.routes.keys() | self.replayed.routes.keys()

    def observe(self, observation_id, route, target_ms, gain_ms, *, reviewed=False, replayed=False):
        if not route or target_ms<=0:
            return
        if reviewed and replayed:
            raise ValueError("ambiguous evidence origin")
        seen=self._reviewed_ids if reviewed else self._replayed_ids if replayed else self._live_ids
        if observation_id in seen:
            return
        seen.add(observation_id)
        (self.reviewed if reviewed else self.replayed if replayed else self.live).observe(route,target_ms,gain_ms)

    def preferred_index(self, routes):
        self.last_source='baseline'
        if not routes or not routes[0]:
            return 0
        # A current observation on any eligible route makes historical
        # positive-only comparisons unsafe. Keep baseline if not comparable.
        if any(route in self.live.routes for route in routes):
            choice=self.live.preferred_index(routes)
            if choice: self.last_source='live'
            return choice
        if any(route in self.replayed.routes for route in routes):
            choice=self.replayed.preferred_index(routes)
            if choice: self.last_source='replayed'
            return choice
        choice=self.reviewed.preferred_index(routes,min_observations=2)
        if choice: self.last_source='reviewed'
        return choice


    def preferred_candidate_index(self, items, routes, residual, context_cost, check):
        """Apply route history only to comparable, affordable residual work.

        A higher historical coverage ratio alone does not justify spending a
        scarce call on less target speech or a longer decoder context. These
        are scheduling gates, not speech-validity gates; all items remain queued.
        """
        self.last_source = 'baseline'
        self.last_incomparable = 0
        if not items:
            return 0
        head = items[0]
        baseline = routes.get(tuple(head[:2]))
        observed = self.routes
        if not baseline or baseline not in observed:
            return 0
        cost = context_cost(head)
        target = sum(b-a for a,b in residual(head[2], minimum=200))
        if cost is None or cost <= 0 or target <= 0:
            return 0
        eligible = [baseline]
        for i, item in enumerate(items):
            if not i:
                continue
            check()
            route = routes.get(tuple(item[:2]))
            if not route or route == baseline or route not in observed:
                eligible.append(None)
                continue
            # Reject smaller remaining targets before checking possibly costly
            # silent-padding evidence. No changes to the queue or budget.
            remaining = sum(b-a for a,b in residual(item[2], minimum=200))
            if remaining < target:
                self.last_incomparable += 1
                eligible.append(None)
                continue
            candidate_cost = context_cost(item)
            if candidate_cost is None or candidate_cost <= 0 or candidate_cost > cost:
                self.last_incomparable += 1
                eligible.append(None)
                continue
            eligible.append(route)
        return self.preferred_index(eligible)
