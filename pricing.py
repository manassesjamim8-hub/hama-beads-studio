def calculate_price(total_beads, cost_per_1000, extras_cost, minutes_worked, hourly_rate, profit_margin_pct):
    beads_cost = (total_beads / 1000.0) * cost_per_1000
    labor_cost = (minutes_worked / 60.0) * hourly_rate
    base_cost = beads_cost + extras_cost + labor_cost
    final_price = base_cost * (1 + (profit_margin_pct / 100.0))

    return {
        "beads_cost": round(beads_cost, 2),
        "labor_cost": round(labor_cost, 2),
        "base_cost": round(base_cost, 2),
        "final_price": round(final_price, 2)
    }