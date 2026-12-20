def optimize(t, visit, score, budget, back=False):
    """Bitmask DP. Node 0 is the start. Best score within budget, then least time."""
    n = len(t) - 1
    dp = [[float("inf")] * n for _ in range(1 << n)]
    par = [[-1] * n for _ in range(1 << n)]
    for i in range(n):
        dp[1 << i][i] = t[0][i + 1]
    best = (0, 0, 0, -1)
    for mask in range(1, 1 << n):
        inside = [i for i in range(n) if mask >> i & 1]
        stay = sum(visit[i] for i in inside)
        value = sum(score[i] for i in inside)
        for last in inside:
            cur = dp[mask][last]
            total = cur + stay + (t[last + 1][0] if back else 0)
            if total <= budget and (value, -total) > best[:2]:
                best = (value, -total, mask, last)
            for nxt in range(n):
                if not mask >> nxt & 1:
                    m, c = mask | 1 << nxt, cur + t[last + 1][nxt + 1]
                    if c < dp[m][nxt]:
                        dp[m][nxt], par[m][nxt] = c, last
    _, neg, mask, last = best
    order = []
    while last >= 0:
        order.append(last)
        mask, last = mask ^ (1 << last), par[mask][last]
    return order[::-1], -neg
