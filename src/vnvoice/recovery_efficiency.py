"""Task-local raw retry efficiency: advisory, never a speech classifier."""
class RecoveryEfficiency:
    def __init__(self):
        self.routes = {}

    def observe(self, route, target_ms, context_ms, gain_ms):
        if not route or target_ms <= 0 or context_ms <= 0:
            return
        s = self.routes.setdefault(route, [0, 0, 0, 0, 0])
        gain = max(0, min(target_ms, gain_ms))
        s[0] += 1
        s[1] += target_ms
        s[2] += context_ms
        s[3] += gain
        s[4] += int(gain == 0)

    def preferred_index(self, items, routes, residual, fits, check, context_cost=None):
        # Require one fresh sample per route, comparable target and no higher
        # context cost. Never use reviewed/cache hits as timed decode evidence.
        if not items:
            return 0
        head = items[0]
        base = self.routes.get(routes.get(tuple(head[:2])))
        if not base or base[0] < 1 or not fits(head):
            return 0
        target = sum(b-a for a,b in residual(head[2], minimum=200))
        if not target:
            return 0
        cost_of = context_cost or (lambda item: item[1]-item[0])
        base_cost = cost_of(head)
        if base_cost is None or base_cost <= 0:
            return 0
        best, score = 0, base[3]/base[2]
        for i, item in enumerate(items):
            if not i:
                continue
            check()
            s = self.routes.get(routes.get(tuple(item[:2])))
            if not s or s[0] < 1 or not fits(item):
                continue
            cost = cost_of(item)
            if cost is None or cost <= 0 or cost > base_cost:
                continue
            if sum(b-a for a,b in residual(item[2], minimum=200)) < target:
                continue
            rate = s[3]/s[2]
            if s[3]/s[1] >= base[3]/base[1] and rate >= 2*base[3]/base[2] and rate > score:
                best, score = i, rate
        return best

    def report(self):
        return {r: dict(attempts=n, target_ms=t, context_ms=c, gain_ms=g,
                        no_gain_attempts=z, gain_per_audio_second_ms=1000*g/c)
                for r,(n,t,c,g,z) in self.routes.items()}
