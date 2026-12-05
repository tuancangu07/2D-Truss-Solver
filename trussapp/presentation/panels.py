"""Result tables, independent of the front end (the web page and the desktop app draw them).

    PanelPresenter.present(truss, analysis, selection, t) -> [Table, ...]

Overview: support reactions + member forces.  Joint: all forces on the joint and the
equilibrium check.  Member: member data + the forces applied on its two ends.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

from ..core.domain import Truss
from ..core.results import AnalysisResult, ForceVector, JointView, MemberView
from .i18n import Translator
from .scene import fmt_number
from .selection import Selection, ViewMode


@dataclass
class Table:
    title: str
    columns: list  # header texts; all "" -> no header row
    rows: list  # list of lists of strings
    note: str = ""
    note_ok: bool = True

    def to_dict(self) -> dict:
        return asdict(self)


def _angle(value: float | None) -> str:
    return "—" if value is None else fmt_number(value)


class PanelPresenter:
    def present(self, truss: Truss, analysis: AnalysisResult, selection: Selection,
                t: Translator) -> list:
        if not analysis.solved:
            return []
        if selection.mode is ViewMode.JOINT:
            return self._joint(analysis.joint_views[selection.target_id], t)
        if selection.mode is ViewMode.MEMBER:
            return self._member(truss, analysis.member_views[selection.target_id], t)
        return self._overview(analysis, t)

    # ---- overview ----------------------------------------------------------
    def _overview(self, analysis: AnalysisResult, t: Translator) -> list:
        reactions = Table(
            t("panel.reactions"),
            [t("pcol.support"), t("pcol.point"), t("pcol.reaction"), t("pcol.value"), t("pcol.angle")],
            [[r.support_name, r.point_name, r.name, fmt_number(r.value), _angle(r.angle_deg)]
             for r in analysis.reactions])
        members = Table(
            t("panel.members"),
            [t("pcol.member"), t("pcol.ends"), t("pcol.length"), t("pcol.force"), t("pcol.state")],
            [[m.name, f"{m.start_point}–{m.end_point}", fmt_number(m.length), fmt_number(m.force),
              t(f"state.{m.state.value}")] for m in analysis.members])
        return [reactions, members]

    # ---- isolated joint ----------------------------------------------------
    def _joint(self, view: JointView, t: Translator) -> list:
        rows = [[f.name, t(f"kind.{f.kind.value}"), fmt_number(f.fx), fmt_number(f.fy),
                 fmt_number(f.magnitude), _angle(f.angle_deg)] for f in view.forces]
        rows.append([t("sum"), "", fmt_number(view.sum_fx), fmt_number(view.sum_fy), "", ""])
        key = "note.balanced" if view.balanced else "note.unbalanced"
        note = t(key, fx=fmt_number(view.sum_fx), fy=fmt_number(view.sum_fy))
        columns = [t("pcol.force_name"), t("pcol.kind"), t("pcol.fx"), t("pcol.fy"),
                   t("pcol.magnitude"), t("pcol.angle")]
        return [Table(t("panel.joint") + f" {view.point_name}", columns, rows, note, view.balanced)]

    # ---- isolated member ---------------------------------------------------
    def _member(self, truss: Truss, view: MemberView, t: Translator) -> list:
        m = view.member
        material = truss.material(m.material)
        stress = m.force / material.area / 1e6  # N / m^2 -> MPa
        info = Table(t("panel.member") + f" {m.name}", ["", ""], [
            [t("info.length"), fmt_number(m.length)],
            [t("info.angle"), fmt_number(m.angle_deg)],
            [t("info.material"), material.name or material.id],
            [t("info.area"), f"{material.area:g}"],
            [t("info.modulus"), f"{material.modulus:g}"],
            [t("info.force"), fmt_number(m.force)],
            [t("info.state"), t(f"state.{m.state.value}")],
            [t("info.stress"), fmt_number(stress)],
        ])
        ends = Table(t("panel.member_ends"),
                     [t("pcol.from"), t("pcol.fx"), t("pcol.fy"), t("pcol.magnitude"), t("pcol.angle")],
                     [self._end_row(f) for f in view.end_forces])
        return [info, ends]

    @staticmethod
    def _end_row(f: ForceVector) -> list:
        return [f.other_point_name, fmt_number(f.fx), fmt_number(f.fy), fmt_number(f.magnitude),
                _angle(f.angle_deg)]
