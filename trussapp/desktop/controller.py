"""Application controller of the desktop app (no widgets here, so it is easy to test).

It owns the truss, runs the shared core services in-process and exposes a ViewModel
(scene + tables + texts) that the widgets simply display.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from PySide6.QtCore import QObject, Signal

from ..core.analysis import TrussAnalysisService
from ..core.domain import Truss
from ..core.errors import InvalidSelectionError, UnknownEntityError
from ..core.results import AnalysisResult
from ..core.serialization import truss_from_dict, truss_to_dict
from ..core.templates import template_dict
from ..presentation.i18n import Translator
from ..presentation.panels import PanelPresenter
from ..presentation.scene import Scene, SceneBuilder
from ..presentation.selection import Selection, SelectionController, ViewMode

LOCAL_I18N: dict[str, dict[str, str]] = {
    "vi": {
        "cad.snap": "Lưới",
        "cad.auto": "Tự động (≤ 1)",
        "cad.guides": "Gióng",
        "cad.polar": "Góc",
        "cad.off": "Tắt",
        "cad.fit": "Vừa khung",
        "cad.blank_space": "Mặt phẳng trống (Blank space)",
        "cad.blank_hint": "Chuột phải lên lưới để thêm nút, lực và liên kết",
        "cad.empty_title": "Mặt phẳng ({x}, {y})",
        "cad.add_point": "＋ Thêm nút tại ({x}, {y})",
        "cad.select_all": "⬚ Chọn tất cả (Ctrl+A)",
        "cad.reset_view": "⌖ Đặt lại góc nhìn",
        "cad.back_overview": "← Quay lại toàn cảnh",
        "cad.node_title": "Nút {id} ({x}, {y})",
        "cad.connect_member": "╱ Nối thanh từ nút này...",
        "cad.connect_hint": "Chọn nút hoặc điểm lưới để nối từ {id} (ESC / Chuột phải để hủy)",
        "cad.create_angle": "∠ Tạo thanh theo góc...",
        "cad.angle_hint": "Di chuột dọc tia {deg}° để bắt giao điểm hoặc lưới từ {id} (ESC / Chuột phải để hủy)",
        "cad.add_load": "↓ Thêm lực tại nút này...",
        "cad.edit_load": "✎ Sửa lực {id}",
        "cad.del_load": "✕ Xóa lực {id}",
        "cad.support_label": "Liên kết tại nút",
        "cad.del_support": "✕ Xóa liên kết ({id})",
        "cad.edit_point": "✎ Sửa tọa độ nút...",
        "cad.inspect_node": "🔍 Xem phân tích nút",
        "cad.del_node": "🗑 Xóa nút {id}",
        "cad.member_title": "Thanh {id} ({a} – {b})",
        "cad.inspect_member": "🔍 Xem phân tích thanh",
        "cad.material_label": "Vật liệu",
        "cad.del_member": "🗑 Xóa thanh {id}",
        "cad.sel_summary": "Đã chọn: {n} nút, {m} thanh",
        "cad.sel_title": "Cụm đang chọn ({n} nút, {m} thanh)",
        "cad.copy_interactive": "⧉ Sao chép đặt trên lưới (Ctrl+D)",
        "cad.copy_offset": "⧉ Sao chép theo khoảng cách (Δx, Δy)...",
        "cad.copy_hint": "Click điểm đặt bản sao (có thể đặt nhiều lần — ESC / Chuột phải để xong)",
        "cad.mirror_v": "⇋ Đối xứng trục đứng (X)",
        "cad.mirror_h": "⇕ Đối xứng trục ngang (Y)",
        "cad.mirror_2pt": "⟋ Đối xứng qua 2 điểm...",
        "cad.mirror_v_hint": "Click vị trí trục đứng X để đối xứng (ESC / Chuột phải để hủy)",
        "cad.mirror_h_hint": "Click vị trí trục ngang Y để đối xứng (ESC / Chuột phải để hủy)",
        "cad.mirror_2pt_1": "Click điểm thứ 1 của trục đối xứng",
        "cad.mirror_2pt_2": "Click điểm thứ 2 của trục đối xứng",
        "cad.del_selected": "🗑 Xóa cụm đang chọn",
        "cad.clear_sel": "Bỏ chọn",
        "cad.modal_add_load": "Thêm lực tại nút {id}",
        "cad.modal_edit_load": "Sửa lực {id} (nút {point})",
        "cad.modal_edit_point": "Sửa nút {id}",
        "cad.modal_copy_offset": "Sao chép cụm giàn theo (Δx, Δy)",
        "cad.modal_create_angle": "Tạo thanh theo góc từ nút {id}",
        "cad.angle_deg": "Góc θ (độ, ngược chiều kim đồng hồ từ +X)",
        "cad.angle_len": "Chiều dài L (để trống = kéo chuột trên tia góc)",
        "cad.angle_len_placeholder": "Để trống để kéo & snap...",
        "cad.cancel": "Hủy",
        "cad.save": "Lưu",
    },
    "en": {
        "cad.snap": "Snap",
        "cad.auto": "Auto (≤ 1)",
        "cad.guides": "Guides",
        "cad.polar": "Polar",
        "cad.off": "Off",
        "cad.fit": "Fit",
        "cad.blank_space": "Blank space",
        "cad.blank_hint": "Right-click on the grid to add nodes, loads, and supports",
        "cad.empty_title": "Canvas ({x}, {y})",
        "cad.add_point": "＋ Add node at ({x}, {y})",
        "cad.select_all": "⬚ Select all (Ctrl+A)",
        "cad.reset_view": "⌖ Reset view",
        "cad.back_overview": "← Back to overview",
        "cad.node_title": "Node {id} ({x}, {y})",
        "cad.connect_member": "╱ Connect member from here...",
        "cad.connect_hint": "Click a node or grid point to connect from {id} (ESC / Right-click to cancel)",
        "cad.create_angle": "∠ Create member by angle...",
        "cad.angle_hint": "Move along {deg}° ray to snap to intersections or grid from {id} (ESC / Right-click to cancel)",
        "cad.add_load": "↓ Add load at node...",
        "cad.edit_load": "✎ Edit load {id}",
        "cad.del_load": "✕ Delete load {id}",
        "cad.support_label": "Support",
        "cad.del_support": "✕ Remove support ({id})",
        "cad.edit_point": "✎ Edit coordinates...",
        "cad.inspect_node": "🔍 Inspect joint",
        "cad.del_node": "🗑 Delete node {id}",
        "cad.member_title": "Member {id} ({a} – {b})",
        "cad.inspect_member": "🔍 Inspect member",
        "cad.material_label": "Material",
        "cad.del_member": "🗑 Delete member {id}",
        "cad.sel_summary": "Selected: {n} nodes, {m} members",
        "cad.sel_title": "Selection ({n} nodes, {m} members)",
        "cad.copy_interactive": "⧉ Copy & place on grid (Ctrl+D)",
        "cad.copy_offset": "⧉ Copy by offset (Δx, Δy)...",
        "cad.copy_hint": "Click to stamp copy on grid (repeat as needed — ESC / Right-click to finish)",
        "cad.mirror_v": "⇋ Mirror vertical axis (X)",
        "cad.mirror_h": "⇕ Mirror horizontal axis (Y)",
        "cad.mirror_2pt": "⟋ Mirror across 2-point line...",
        "cad.mirror_v_hint": "Click vertical mirror axis X (ESC / Right-click to cancel)",
        "cad.mirror_h_hint": "Click horizontal mirror axis Y (ESC / Right-click to cancel)",
        "cad.mirror_2pt_1": "Click 1st point of mirror axis",
        "cad.mirror_2pt_2": "Click 2nd point of mirror axis",
        "cad.del_selected": "🗑 Delete selected",
        "cad.clear_sel": "Clear selection",
        "cad.modal_add_load": "Add load at {id}",
        "cad.modal_edit_load": "Edit load {id} ({point})",
        "cad.modal_edit_point": "Edit node {id}",
        "cad.modal_copy_offset": "Copy selection by offset (Δx, Δy)",
        "cad.modal_create_angle": "Create member by angle from {id}",
        "cad.angle_deg": "Angle θ (deg, CCW from +X axis)",
        "cad.angle_len": "Length L (blank = pick along ray)",
        "cad.angle_len_placeholder": "Leave blank to pick & snap...",
        "cad.cancel": "Cancel",
        "cad.save": "Save",
    },
}


@dataclass
class ViewModel:
    scene: Scene
    tables: list
    status: str
    status_text: str
    issues: list = field(default_factory=list)
    mode: str = "overview"
    target: str | None = None
    solved: bool = False


class AppController(QObject):
    changed = Signal()  # the view model has to be redrawn

    def __init__(self, analysis: TrussAnalysisService | None = None,
                 scenes: SceneBuilder | None = None, panels: PanelPresenter | None = None):
        super().__init__()
        self._service = analysis or TrussAnalysisService()
        self._scenes = scenes or SceneBuilder()
        self._panels = panels or PanelPresenter()
        self.lang = "en"
        self.t = Translator(self.lang)
        self.truss = Truss()
        self.analysis: AnalysisResult = self._service.analyze(self.truss)
        self.selection = SelectionController(
            joint_ids=lambda: [p.id for p in self.truss.points],
            member_ids=lambda: [m.id for m in self.truss.members],
            on_change=lambda _selection: self._publish())
        self.view: ViewModel | None = None

    def cad_t(self, key: str, **params) -> str:
        """Translate CAD UI strings using backend Translator first, then LOCAL_I18N fallback."""
        translated = self.t(key, **params)
        if translated != key:
            return translated
        bucket = LOCAL_I18N["vi" if self.lang.startswith("vi") else "en"]
        text = bucket.get(key, LOCAL_I18N["en"].get(key, key))
        for k, v in params.items():
            text = text.replace(f"{{{k}}}", str(v))
        return text

    # ---- model ---------------------------------------------------------------
    def load_dict(self, data: dict) -> None:
        self.truss = truss_from_dict(data)
        self.selection.reset()
        self._recompute()

    def load_template(self, key: str) -> None:
        self.load_dict(template_dict(key))

    def to_dict(self) -> dict:
        return truss_to_dict(self.truss)

    # ---- selection (one joint OR one member at a time) -----------------------
    def select_joint(self, point_id: str) -> None:
        self._guard(lambda: self.selection.select_joint(point_id))

    def select_member(self, member_id: str) -> None:
        self._guard(lambda: self.selection.select_member(member_id))

    def select(self, kind: str, target_id: str) -> None:
        (self.select_joint if kind == "joint" else self.select_member)(target_id)

    def back(self) -> None:
        self.selection.back()

    def set_language(self, lang: str) -> None:
        self.lang, self.t = lang, Translator(lang)
        self._publish()

    # ---- internals -----------------------------------------------------------
    def _guard(self, action) -> None:
        try:
            action()
        except (InvalidSelectionError, UnknownEntityError):
            pass  # ignored: e.g. clicking while another target is isolated

    def _recompute(self) -> None:
        self.analysis = self._service.analyze(self.truss)
        self._publish()

    def _publish(self) -> None:
        selection = self.selection.selection
        if selection.mode is not ViewMode.OVERVIEW and not self.analysis.solved:
            self.selection.reset()
            selection = Selection()
        t, a = self.t, self.analysis
        status = a.status.value
        self.view = ViewModel(
            scene=self._scenes.build(self.truss, a, selection, t),
            tables=self._panels.present(self.truss, a, selection, t),
            status=status, status_text=t(f"status.{status}"),
            issues=[t.issue(i) for i in a.issues], mode=selection.mode.value,
            target=selection.target_id, solved=a.solved)
        self.changed.emit()
