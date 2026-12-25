"""Conservative cost ordering for competing optional raw ASR retries."""


def preferred_cost_index(items, routes, residual, fits, check, context_cost=None):
    """Prefer a same-route candidate with >= target and <= half decoder cost.

    No speech validity inference, no extra decoding, no budget expansion.
    Unknown routes and incomparable candidates retain acoustic ordering.
    """
    if not items:
        return 0
    head = items[0]
    route = routes.get((head[0], head[1]))
    if not route or not fits(head):
        return 0
    def target(item):
        return sum(b-a for a,b in residual(item[2], minimum=200))
    baseline = target(head)
    if not baseline:
        return 0
    cost_of = context_cost or (lambda item: item[1]-item[0])
    cost = cost_of(head)
    if cost is None or cost <= 0:
        return 0
    best, best_gain, best_cost = 0, baseline, cost
    for i, item in enumerate(items):
        if not i:
            continue
        check()
        lo, hi = item[:2]
        if routes.get((lo,hi)) != route:
            continue
        duration = cost_of(item)
        if duration is None or duration <= 0 or duration*2 > cost or not fits(item):
            continue
        gain = target(item)
        if gain >= baseline and (not best or gain*best_cost > best_gain*duration):
            best, best_gain, best_cost = i, gain, duration
    return best
