"""Translations (English / Vietnamese) shared by the web page and the desktop app.

To add a language: add an entry to LANGUAGES and a dict to MESSAGES.
Missing keys fall back to English, then to the key itself.
"""
from __future__ import annotations

from collections import defaultdict

from ..core.results import Issue

LANGUAGES = {"en": "English", "vi": "Tiếng Việt"}

_EN = {
    "app.title": "2D PLANAR TRUSS ANALYSIS",
    "app.caption": "Method of joints · pin-jointed trusses · statically determinate",
    # toolbar / generic UI
    "ui.language": "Language", "ui.template": "Example", "ui.load_template": "Load",
    "ui.open": "Open JSON", "ui.save": "Save JSON", "ui.back": "← Back (Esc)",
    "ui.delete": "Delete", "ui.add_row": "+ Add row", "ui.error": "Error",
    "ui.legend_tension": "Tension", "ui.legend_compression": "Compression", "ui.legend_zero": "Zero force",
    "ui.hint_overview": "Click a joint or member to isolate it.",
    "ui.hint_joint": "Free-body diagram of joint {name}. Press Esc to go back.",
    "ui.hint_member": "Forces on member {name}. Press Esc to go back.",
    # input tables
    "tab.points": "Points", "tab.members": "Members", "tab.materials": "Materials",
    "tab.loads": "Loads", "tab.supports": "Supports",
    "col.id": "ID", "col.name": "Name", "col.x": "X (m)", "col.y": "Y (m)",
    "col.start_point": "Start", "col.end_point": "End", "col.material": "Material",
    "col.A": "A (m²)", "col.E": "E (1e9 Pa)", "col.density": "ρ (kg/m³)",
    "col.point": "Point", "col.Fx": "Fx (N)", "col.Fy": "Fy (N)", "col.type": "Type",
    "support.pin": "Pin", "support.roller_y": "Roller Y", "support.roller_x": "Roller X",
    # examples
    "template.warren_example": "Warren truss (reference sketch)",
    "template.triangle": "Simple triangle",
    "template.warren_blank": "Warren truss, no loads",
    "template.cantilever_bracket": "Cantilever wall bracket",
    "template.pratt_example": "Pratt truss, 4 panels",
    "template.king_post_with_wind": "King-post roof truss with wind",
    # drawing (the page derives the target name from "<word> <name>")
    "title.overview": "Truss overview", "title.joint": "Joint {name}", "title.member": "Member {name}",
    "scene.member_force": "{name} = {value} N ({state})",
    "state.tension": "tension", "state.compression": "compression", "state.zero": "zero",
    # status
    "status.solved": "Solved: reactions and member forces computed.",
    "status.invalid_input": "Invalid input data.",
    "status.unstable_external": "Externally unstable: the supports cannot hold the truss.",
    "status.unstable_internal": "Internally unstable: the members form a mechanism.",
    "status.indeterminate": "Statically indeterminate (m + r > 2n): not solved by this method.",
    # issues
    "issue.blank_id": "Table {table}, row {row}: the id is empty.",
    "issue.duplicate_id": "Table {table}: duplicate id '{id}'.",
    "issue.no_points": "There are no points.",
    "issue.point_missing_value": "Point {id}: x or y is missing.",
    "issue.material_bad_value": "Material {id}: A and E must be positive and density ≥ 0.",
    "issue.no_members": "There are no members.",
    "issue.member_bad_point": "Member {id}: point '{point}' does not exist.",
    "issue.member_same_point": "Member {id}: start and end are the same point.",
    "issue.member_zero_length": "Member {id}: zero length.",
    "issue.member_bad_material": "Member {id}: material '{material}' does not exist.",
    "issue.member_duplicate": "Two members connect {a} and {b}.",
    "issue.point_isolated": "Point {id} is not connected to any member.",
    "issue.load_bad_point": "Load {id}: point '{point}' does not exist.",
    "issue.no_supports": "There are no supports.",
    "issue.support_bad_point": "Support {id}: point '{point}' does not exist.",
    "issue.support_duplicate_point": "More than one support at point {point}.",
    "issue.support_bad_type": "Support {id}: unknown type '{type}'.",
    "issue.status_unstable_external": "Reactions are not enough to restrain rigid-body motion.",
    "issue.status_unstable_internal": "The truss has {mechanisms} mechanism(s).",
    "issue.status_indeterminate": "Degree of indeterminacy: {degree}.",
    # result tables
    "panel.reactions": "Support reactions", "panel.members": "Member forces",
    "panel.joint": "Forces on the joint", "panel.member": "Member data",
    "panel.member_ends": "Forces applied on the member ends",
    "pcol.support": "Support", "pcol.point": "Point", "pcol.reaction": "Reaction",
    "pcol.value": "Value (N)", "pcol.angle": "Angle (°)", "pcol.member": "Member",
    "pcol.ends": "Ends", "pcol.length": "L (m)", "pcol.force": "N (N)", "pcol.state": "State",
    "pcol.force_name": "Force", "pcol.kind": "Kind", "pcol.fx": "Fx (N)", "pcol.fy": "Fy (N)",
    "pcol.magnitude": "|F| (N)", "pcol.from": "Applied by joint",
    "kind.member": "member", "kind.load": "load", "kind.reaction": "reaction",
    "info.length": "Length L (m)", "info.angle": "Direction angle (°)", "info.material": "Material",
    "info.area": "Area A (m²)", "info.modulus": "E (1e9 Pa)", "info.force": "Axial force N (N)",
    "info.state": "State", "info.stress": "Stress σ (MPa)",
    "note.balanced": "Equilibrium OK: ΣFx = {fx}, ΣFy = {fy}",
    "note.unbalanced": "Not in equilibrium: ΣFx = {fx}, ΣFy = {fy}",
    "sum": "Sum",
}

_VI = {
    "app.title": "PHÂN TÍCH HỆ GIÀN PHẲNG 2D",
    "app.caption": "Phương pháp tách nút · giàn khớp · hệ tĩnh định",
    "ui.language": "Ngôn ngữ", "ui.template": "Ví dụ", "ui.load_template": "Nạp",
    "ui.open": "Mở JSON", "ui.save": "Lưu JSON", "ui.back": "← Quay lại (Esc)",
    "ui.delete": "Xóa", "ui.add_row": "+ Thêm dòng", "ui.error": "Lỗi",
    "ui.legend_tension": "Kéo", "ui.legend_compression": "Nén", "ui.legend_zero": "Thanh 0",
    "ui.hint_overview": "Nhấp vào nút hoặc thanh để xem riêng.",
    "ui.hint_joint": "Sơ đồ tách nút {name}. Nhấn Esc để quay lại.",
    "ui.hint_member": "Lực tác dụng lên thanh {name}. Nhấn Esc để quay lại.",
    "tab.points": "Nút", "tab.members": "Thanh", "tab.materials": "Vật liệu",
    "tab.loads": "Tải trọng", "tab.supports": "Gối tựa",
    "col.id": "Mã", "col.name": "Tên", "col.x": "X (m)", "col.y": "Y (m)",
    "col.start_point": "Nút đầu", "col.end_point": "Nút cuối", "col.material": "Vật liệu",
    "col.A": "A (m²)", "col.E": "E (1e9 Pa)", "col.density": "ρ (kg/m³)",
    "col.point": "Nút", "col.Fx": "Fx (N)", "col.Fy": "Fy (N)", "col.type": "Loại",
    "support.pin": "Khớp", "support.roller_y": "Con lăn Y", "support.roller_x": "Con lăn X",
    "template.warren_example": "Giàn Warren (sơ đồ tham khảo)",
    "template.triangle": "Tam giác đơn giản",
    "template.warren_blank": "Giàn Warren, không tải",
    "template.cantilever_bracket": "Giá đỡ treo tường",
    "template.pratt_example": "Giàn Pratt 4 khoang",
    "template.king_post_with_wind": "Giàn mái king-post có gió",
    "title.overview": "Toàn hệ giàn", "title.joint": "Nút {name}", "title.member": "Thanh {name}",
    "scene.member_force": "{name} = {value} N ({state})",
    "state.tension": "kéo", "state.compression": "nén", "state.zero": "thanh 0",
    "status.solved": "Đã giải: có phản lực và ứng lực trong thanh.",
    "status.invalid_input": "Dữ liệu đầu vào không hợp lệ.",
    "status.unstable_external": "Mất ổn định ngoài: liên kết gối không giữ được hệ.",
    "status.unstable_internal": "Mất ổn định trong: các thanh tạo thành cơ cấu.",
    "status.indeterminate": "Hệ siêu tĩnh (m + r > 2n): chưa giải bằng phương pháp này.",
    "issue.blank_id": "Bảng {table}, dòng {row}: mã đang trống.",
    "issue.duplicate_id": "Bảng {table}: trùng mã '{id}'.",
    "issue.no_points": "Chưa có nút nào.",
    "issue.point_missing_value": "Nút {id}: thiếu tọa độ x hoặc y.",
    "issue.material_bad_value": "Vật liệu {id}: A, E phải dương và khối lượng riêng ≥ 0.",
    "issue.no_members": "Chưa có thanh nào.",
    "issue.member_bad_point": "Thanh {id}: nút '{point}' không tồn tại.",
    "issue.member_same_point": "Thanh {id}: nút đầu và nút cuối trùng nhau.",
    "issue.member_zero_length": "Thanh {id}: chiều dài bằng 0.",
    "issue.member_bad_material": "Thanh {id}: vật liệu '{material}' không tồn tại.",
    "issue.member_duplicate": "Có hai thanh cùng nối {a} và {b}.",
    "issue.point_isolated": "Nút {id} không nối với thanh nào.",
    "issue.load_bad_point": "Tải {id}: nút '{point}' không tồn tại.",
    "issue.no_supports": "Chưa có gối tựa nào.",
    "issue.support_bad_point": "Gối {id}: nút '{point}' không tồn tại.",
    "issue.support_duplicate_point": "Có nhiều hơn một gối tại nút {point}.",
    "issue.support_bad_type": "Gối {id}: loại '{type}' không hợp lệ.",
    "issue.status_unstable_external": "Phản lực không đủ để chống chuyển động vật rắn.",
    "issue.status_unstable_internal": "Hệ có {mechanisms} cơ cấu.",
    "issue.status_indeterminate": "Bậc siêu tĩnh: {degree}.",
    "panel.reactions": "Phản lực tại gối", "panel.members": "Ứng lực trong thanh",
    "panel.joint": "Các lực tác dụng lên nút", "panel.member": "Thông tin thanh",
    "panel.member_ends": "Lực tác dụng lên hai đầu thanh",
    "pcol.support": "Gối", "pcol.point": "Nút", "pcol.reaction": "Phản lực",
    "pcol.value": "Giá trị (N)", "pcol.angle": "Góc (°)", "pcol.member": "Thanh",
    "pcol.ends": "Hai đầu", "pcol.length": "L (m)", "pcol.force": "N (N)", "pcol.state": "Trạng thái",
    "pcol.force_name": "Lực", "pcol.kind": "Loại", "pcol.fx": "Fx (N)", "pcol.fy": "Fy (N)",
    "pcol.magnitude": "|F| (N)", "pcol.from": "Do nút",
    "kind.member": "thanh", "kind.load": "tải", "kind.reaction": "phản lực",
    "info.length": "Chiều dài L (m)", "info.angle": "Góc phương (°)", "info.material": "Vật liệu",
    "info.area": "Diện tích A (m²)", "info.modulus": "E (1e9 Pa)", "info.force": "Lực dọc N (N)",
    "info.state": "Trạng thái", "info.stress": "Ứng suất σ (MPa)",
    "note.balanced": "Cân bằng: ΣFx = {fx}, ΣFy = {fy}",
    "note.unbalanced": "Không cân bằng: ΣFx = {fx}, ΣFy = {fy}",
    "sum": "Tổng",
}

MESSAGES = {"en": _EN, "vi": _VI}


class Translator:
    """t("key", name=...) -> text in the chosen language."""

    def __init__(self, lang: str = "en"):
        self.lang = lang if lang in MESSAGES else "en"

    def __call__(self, key: str, **params) -> str:
        text = MESSAGES[self.lang].get(key) or _EN.get(key, key)
        return text.format_map(defaultdict(str, params)) if params else text

    def issue(self, issue: Issue) -> str:
        return self(f"issue.{issue.code}", **issue.params)

    def bundle(self) -> dict:
        """All messages of the language (English fills the gaps) for the web page."""
        return {**_EN, **MESSAGES[self.lang]}
