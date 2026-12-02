"""Input validation: a list of small independent rules (open/closed).

Each rule inspects the truss and yields `Issue`s. Add a rule class and append
it to DEFAULT_RULES to extend the validation without touching the others.
"""
import math
from typing import Tuple
from trussapp.core.domain import TrussModel

def validate_truss(model: TrussModel) -> Tuple[bool, str]:
    """Kiểm tra điều kiện hình học và tính ổn định của hệ giàn."""
    n = len(model.points)
    m = len(model.members)

    if n < 2 or m < 1:
        return False, "invalid_input"

    for mem in model.members.values():
        if mem.start_point not in model.points or mem.end_point not in model.points:
            return False, "invalid_input"
        p1 = model.points[mem.start_point]
        p2 = model.points[mem.end_point]
        if math.hypot(p2.x - p1.x, p2.y - p1.y) < 1e-6:
            return False, "invalid_input"

    for load in model.loads.values():
        if load.point not in model.points:
            return False, "invalid_input"

    for supp in model.supports.values():
        if supp.point not in model.points:
            return False, "invalid_input"

    r = 0
    for supp in model.supports.values():
        if supp.type == "pin":
            r += 2
        elif supp.type in ("roller_y", "roller_x"):
            r += 1
            
    if r < 3:
        return False, "unstable_external"

    total_unknowns = m + r
    total_eqs = 2 * n

    if total_unknowns > total_eqs:
        return False, "indeterminate"
    elif total_unknowns < total_eqs:
        return False, "unstable_internal"

    return True, "valid"
