import math
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Tuple, Any

@dataclass
class Point:
    id: str
    name: str
    x: float
    y: float

@dataclass
class Material:
    id: str
    name: str
    A: float          # Diện tích mặt cắt ngang (m²)
    E: float          # Mô-đun đàn hồi (10⁹ Pa / GPa)
    density: float    # Khối lượng riêng (kg/m³)

@dataclass
class Member:
    id: str
    name: str
    start_point: str
    end_point: str
    material: str

@dataclass
class Load:
    id: str
    name: str
    point: str
    Fx: float         # Lực theo x (N)
    Fy: float         # Lực theo y (N)

@dataclass
class Support:
    id: str
    name: str
    point: str
    type: str         # 'pin', 'roller_y', 'roller_x'

@dataclass
class TrussModel:
    points: Dict[str, Point] = field(default_factory=dict)
    members: Dict[str, Member] = field(default_factory=dict)
    materials: Dict[str, Material] = field(default_factory=dict)
    loads: Dict[str, Load] = field(default_factory=dict)
    supports: Dict[str, Support] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "points": [asdict(p) for p in self.points.values()],
            "members": [asdict(m) for m in self.members.values()],
            "materials": [asdict(mat) for mat in self.materials.values()],
            "loads": [asdict(l) for l in self.loads.values()],
            "supports": [asdict(s) for s in self.supports.values()],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TrussModel":
        model = cls()
        for p in data.get("points", []):
            model.points[p["id"]] = Point(**p)
        for mat in data.get("materials", []):
            model.materials[mat["id"]] = Material(**mat)
        for m in data.get("members", []):
            model.members[m["id"]] = Member(**m)
        for l in data.get("loads", []):
            model.loads[l["id"]] = Load(**l)
        for s in data.get("supports", []):
            model.supports[s["id"]] = Support(**s)
        return model
