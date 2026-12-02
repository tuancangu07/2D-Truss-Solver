"""Statics of a pin-jointed truss (method of joints, written as one linear system).

Unknowns:  member axial forces N_k (+ = tension) and support reactions r.
Equations: for every joint, sum Fx = 0 and sum Fy = 0:

    G x = -P          x = [N_1 .. N_m, r_1 .. r_q]

A tension member pulls each of its joints toward the other end. Deformations
are ignored, so only statically determinate trusses (m + q = 2n) are solved.

Three small collaborators:
    EquilibriumAssembler  builds G and P from a Truss
    StabilityAnalyzer     decides stable / mechanism / indeterminate from G
    EquilibriumSolver     solves G x = -P
"""
import math
import numpy as np
from typing import Dict, Any
from trussapp.core.domain import TrussModel
from trussapp.core.validation import validate_truss

def solve_statics(model: TrussModel) -> Dict[str, Any]:
    """Giải ma trận cân bằng tĩnh học A * X = b cho hệ giàn 2D."""
    is_valid, status = validate_truss(model)
    if not is_valid:
        return {"status": status, "reactions": {}, "members": {}}

    node_ids = list(model.points.keys())
    member_ids = list(model.members.keys())
    n = len(node_ids)
    m = len(member_ids)
    node_idx = {p_id: i for i, p_id in enumerate(node_ids)}

    reactions_info = []
    for supp in model.supports.values():
        if supp.point in node_idx:
            if supp.type == "pin":
                reactions_info.append((supp.point, 'x'))
                reactions_info.append((supp.point, 'y'))
            elif supp.type == "roller_y":
                reactions_info.append((supp.point, 'y'))
            elif supp.type == "roller_x":
                reactions_info.append((supp.point, 'x'))

    r = len(reactions_info)
    total_unknowns = m + r
    total_eqs = 2 * n

    A = np.zeros((total_eqs, total_unknowns))
    b = np.zeros(total_eqs)

    for m_idx, m_id in enumerate(member_ids):
        mem = model.members[m_id]
        p1 = model.points[mem.start_point]
        p2 = model.points[mem.end_point]
        dx = p2.x - p1.x
        dy = p2.y - p1.y
        L = math.hypot(dx, dy)
        cos_t = dx / L
        sin_t = dy / L

        idx1 = node_idx[mem.start_point]
        idx2 = node_idx[mem.end_point]

        A[2 * idx1, m_idx] += cos_t
        A[2 * idx1 + 1, m_idx] += sin_t
        A[2 * idx2, m_idx] -= cos_t
        A[2 * idx2 + 1, m_idx] -= sin_t

    for r_idx, (p_id, comp) in enumerate(reactions_info):
        col = m + r_idx
        n_i = node_idx[p_id]
        if comp == 'x':
            A[2 * n_i, col] = 1.0
        else:
            A[2 * n_i + 1, col] = 1.0

    for load in model.loads.values():
        if load.point in node_idx:
            n_i = node_idx[load.point]
            b[2 * n_i] -= load.Fx
            b[2 * n_i + 1] -= load.Fy

    try:
        rank_A = np.linalg.matrix_rank(A)
        if rank_A < total_unknowns:
            return {"status": "unstable_internal", "reactions": {}, "members": {}}
        x_sol = np.linalg.solve(A, b)
    except np.linalg.LinAlgError:
        return {"status": "unstable_internal", "reactions": {}, "members": {}}

    forces = {m_id: float(x_sol[i]) for i, m_id in enumerate(member_ids)}
    
    reactions = {p_id: [0.0, 0.0] for p_id in node_ids}
    for r_idx, (p_id, comp) in enumerate(reactions_info):
        val = float(x_sol[m + r_idx])
        if comp == 'x':
            reactions[p_id][0] += val
        else:
            reactions[p_id][1] += val

    reactions_dict = {p_id: (vals[0], vals[1]) for p_id, vals in reactions.items()}

    return {
        "status": "solved",
        "reactions": reactions_dict,
        "members": forces
    }
