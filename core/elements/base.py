"""Tüm betonarme yapı elemanı çizim üreticileri için soyut temel arayüz."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, Tuple

from core.drawing_ir import DrawingScene, TitleBlock
from core.tbdy_rules import ComplianceReport, evaluate_element


class BaseElementBuilder(ABC):
    """Her yapı elemanı (Kiriş, Kolon, Döşeme, Perde, Merdiven) bu arayüzü uygular."""

    element_type: str = ""
    element_type_tr: str = ""

    def validate(self, data: Dict[str, Any]) -> ComplianceReport:
        """TBDY 2018 & TS 500 uygunluk denetim raporunu döndürür."""
        return evaluate_element(self.element_type, data)

    def _base_title_block(
        self,
        data: Dict[str, Any],
        section_summary: str,
        report: ComplianceReport,
        scale_text: str = "1/50",
    ) -> TitleBlock:
        return TitleBlock(
            project_name=str(data.get("project_name") or "TBDY 2018 Betonarme Uygulama Projesi"),
            element_type_tr=self.element_type_tr,
            element_code=str(data.get("element_code") or self.element_type.upper()),
            section_summary=section_summary,
            concrete_class=str(data.get("concrete_class", "C30")),
            steel_class=str(data.get("steel_class", "B420C")),
            regulation="TBDY 2018 / TS 500",
            scale_text=scale_text,
            designer=str(data.get("designer") or "İnş. Müh."),
            sheet_no=str(data.get("sheet_no") or "S-01"),
            compliance_summary=report.summary_tr,
        )

    @abstractmethod
    def build_scene(self, data: Dict[str, Any], report: ComplianceReport) -> DrawingScene:
        """Elemanın vektörel DrawingScene gösterimini oluşturur."""

    def generate(self, data: Dict[str, Any]) -> Tuple[DrawingScene, ComplianceReport]:
        """Önce yönetmelik kontrolünü çalıştırır, ardından DrawingScene üretir."""
        report = self.validate(data)
        scene = self.build_scene(data, report)
        scene.metadata["compliance_report"] = report.to_dict()
        return scene, report
