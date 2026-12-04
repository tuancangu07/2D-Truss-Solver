"""Result tables shown next to the drawing (renderer-independent, no Qt here).

PanelPresenter turns (truss, analysis, selection) into plain `Table` objects. The
web page and the desktop app both just display them.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

from ..core.domain import Truss
from ..core.results import AnalysisResult, ForceVector
from .i18n import Translator
from .scene import fmt_number
from .selection import Selection, ViewMode


@dataclass
class Table:
    key: str
    title: str
    columns: list
    rows: list  # list of lists of strings
    row_roles: list = field(default_factory=list)  # optional colour role per row
    note: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def _angle(value: float | None) -> str:
    return "—" if value is None else f"{fmt_number(value)}°"


def _name(truss: Truss, point_id: str) -> str:
    point = truss.point(point_id)
    return point.name or point.id


class PanelPresenter:
    def present(self, truss: Truss, analysis: AnalysisResult, selection: Selection,
                t: Translator) -> list:
        if not analysis.solved:
            return []
        if selection.mode is ViewMode.JOINT:
            return self._joint(analysis, selection.target_id, t)
        if selection.mode is ViewMode.MEMBER:
            return self._member(truss, analysis, selection.target_id, t)
        return self._overview(truss, analysis, t)

    # ---- overview ---------------------------------------------------------
    def _overview(self, truss: Truss, analysis: AnalysisResult, t: Translator) -> list:
        reactions = Table(
            "reactions", t("panel.reactions"),
            [t("col.support"), t("col.point"), t("col.component"), t("col.value"), t("col.angle")],
            [[r.support_name, r.point_name, r.name, fmt_number(r.value), _angle(r.angle_deg)]
             for r in analysis.reactions],
            ["reaction"] * len(analysis.reactions))
        members = Table(
            "members", t("panel.members"),
            [t("col.member"), t("col.ends"), t("col.length"), t("col.axial"), t("col.state")],
            [[m.name, f"{_name(truss, m.start_point)}–{_name(truss, m.end_point)}",
              fmt_number(m.length), fmt_number(m.force), t(f"state.{m.state.value}")]
             for m in analysis.members],
            [m.state.value for m in analysis.members])
        return [reactions, members]

    # ---- isolated joint ---------------------------------------------------
    def _joint(self, analysis: AnalysisResult, joint_id: str, t: Translator) -> list:
        view = analysis.joint_views[joint_id]

        def role(f: ForceVector) -> str:
            return f.state.value if f.state else f.kind.value

        forces = Table(
            "joint_forces", t("panel.joint_forces"),
            [t("col.force"), t("col.kind"), t("col.fx"), t("col.fy"),
             t("col.magnitude"), t("col.angle")],
            [[f.name, t(f"kind.{f.kind.value}"), fmt_number(f.fx), fmt_number(f.fy),
              fmt_number(f.magnitude), _angle(f.angle_deg)] for f in view.forces],
            [role(f) for f in view.forces])
        check = Table(
            "equilibrium", t("panel.equilibrium"), [t("col.quantity"), t("col.value")],
            [["ΣFx", fmt_number(view.sum_fx)], ["ΣFy", fmt_number(view.sum_fy)],
             [t("col.state"), t("equilibrium.ok" if view.balanced else "equilibrium.fail")]],
            [None, None, "zero" if view.balanced else "reaction"])
        return [forces, check]

    # ---- isolated member --------------------------------------------------
    def _member(self, truss: Truss, analysis: AnalysisResult, member_id: str,
                t: Translator) -> list:
        view = analysis.member_views[member_id]
        m = view.member
        material = truss.material(m.material)
        stress = m.force / material.area / 1e6 if material.area else 0.0
        rows = [
            [t("prop.ends"), f"{view.start_name}–{view.end_name}"],
            [t("prop.length"), fmt_number(m.length)],
            [t("prop.angle"), _angle(m.angle_deg)],
            [t("prop.material"), material.name or material.id],
            [t("prop.area"), f"{material.area:g}"],
            [t("prop.modulus"), f"{material.modulus:g}"],
            [t("prop.axial"), f"{fmt_number(m.force)} ({t(f'state.{m.state.value}')})"],
            [t("prop.stress"), fmt_number(stress)],
        ]
        roles = [None] * (len(rows) - 2) + [m.state.value] * 2
        return [Table("member_info", t("panel.member_info"),
                      [t("col.property"), t("col.value")], rows, roles)]
