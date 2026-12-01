def calculate_price(total_beads, cost_per_1000, extras_cost, minutes_worked, hourly_rate, profit_margin_pct):
    total_beads = max(0, int(total_beads or 0))
    cost_per_1000 = max(0.0, float(cost_per_1000 or 0.0))
    extras_cost = max(0.0, float(extras_cost or 0.0))
    minutes_worked = max(0.0, float(minutes_worked or 0.0))
    hourly_rate = max(0.0, float(hourly_rate or 0.0))
    profit_margin_pct = max(0.0, float(profit_margin_pct or 0.0))

    beads_cost = (total_beads / 1000.0) * cost_per_1000
    labor_cost = (minutes_worked / 60.0) * hourly_rate
    base_cost = beads_cost + extras_cost + labor_cost
    final_price = base_cost * (1.0 + (profit_margin_pct / 100.0))
    estimated_profit = final_price - base_cost

    return {
        "beads_cost": round(beads_cost, 2),
        "extras_cost": round(extras_cost, 2),
        "labor_cost": round(labor_cost, 2),
        "base_cost": round(base_cost, 2),
        "final_price": round(final_price, 2),
        "estimated_profit": round(estimated_profit, 2),
    }
