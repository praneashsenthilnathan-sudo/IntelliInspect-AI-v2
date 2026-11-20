"""
IntelliInspect AI - Intelligent Evidence Selection Engine
Ranks and selects the most valuable additional sensor measurements
given current model uncertainty and inspection budget (INR).
"""

import math

INSPECTION_METHODS = [
    {
        "id": "visual",
        "name": "Visual Inspection",
        "description": "Basic external condition, wiring, and visible damage check.",
        "cost": 20,
        "base_info_gain": 0.22,
        "devices": ["electric_motor", "engine", "electronics"],
    },
    {
        "id": "oil",
        "name": "Oil / Lubricant Analysis",
        "description": "Lubricant condition screening for bearing or mechanical wear.",
        "cost": 50,
        "base_info_gain": 0.45,
        "devices": ["electric_motor", "engine"],
    },
    {
        "id": "thermal",
        "name": "Thermal Inspection",
        "description": "Thermal imaging for winding hotspots, overheating, or PCB shorts.",
        "cost": 60,
        "base_info_gain": 0.62,
        "devices": ["electric_motor", "engine", "electronics"],
    },
    {
        "id": "vibration",
        "name": "Vibration Analysis",
        "description": "High-frequency vibration screening for rotating shaft/bearing faults.",
        "cost": 80,
        "base_info_gain": 0.78,
        "devices": ["electric_motor", "engine"],
    },
    {
        "id": "oscilloscope",
        "name": "Signal / Voltage Ripple Check",
        "description": "Oscilloscope waveform check for electronic power stage faults.",
        "cost": 40,
        "base_info_gain": 0.58,
        "devices": ["electronics", "electric_motor"],
    },
]


def binary_entropy(p: float) -> float:
    """Compute Shannon entropy (uncertainty) for a binary fault probability."""
    p = max(1e-6, min(1.0 - 1e-6, p))
    return -(p * math.log2(p) + (1 - p) * math.log2(1 - p))


def select_optimal_evidence(budget: float, failure_probability: float, device_type: str = "electric_motor"):
    """
    Selects the best subset of inspection methods within budget by maximizing
    expected information value per rupee spent (Value / Cost).
    """
    uncertainty = binary_entropy(failure_probability)
    applicable = [m for m in INSPECTION_METHODS if device_type in m["devices"]]

    scored = []
    for method in applicable:
        expected_gain = round(method["base_info_gain"] * (0.5 + 0.5 * uncertainty), 4)
        value_per_rupee = round(expected_gain / method["cost"], 5)
        scored.append({
            **method,
            "expected_info_gain": expected_gain,
            "value_per_rupee": value_per_rupee,
        })

    # Greedy selection by highest information value per cost within budget
    scored.sort(key=lambda x: x["value_per_rupee"], reverse=True)

    selected = []
    total_cost = 0
    combined_coverage = 0.0

    for item in scored:
        if total_cost + item["cost"] <= budget:
            selected.append(item)
            total_cost += item["cost"]
            # Diminishing returns combination: 1 - prod(1 - gain)
            combined_coverage = 1.0 - (1.0 - combined_coverage) * (1.0 - item["expected_info_gain"])

    return {
        "device_type": device_type,
        "budget": budget,
        "failure_probability": failure_probability,
        "uncertainty_score": round(uncertainty, 4),
        "total_cost": total_cost,
        "remaining_budget": round(budget - total_cost, 2),
        "expected_confidence_gain_pct": round(combined_coverage * 100, 2),
        "recommended_methods": selected,
    }
