"""화면과 독립적인 이미지 검사 및 공통 결과 형식."""
from dataclasses import dataclass
from typing import Protocol

from PIL import Image, ImageDraw, ImageStat


@dataclass(frozen=True)
class ROI:
    x: int
    y: int
    width: int
    height: int

    def validate(self, image: Image.Image) -> None:
        if self.x < 0 or self.y < 0 or self.width < 1 or self.height < 1:
            raise ValueError("ROI 좌표는 0 이상, 너비와 높이는 1 이상이어야 합니다.")
        if self.x + self.width > image.width or self.y + self.height > image.height:
            raise ValueError("ROI가 이미지 범위를 벗어났습니다. 좌표와 크기를 확인하세요.")


@dataclass(frozen=True)
class BrightnessSettings:
    minimum: int = 80
    maximum: int = 180

    def validate(self) -> None:
        if not 0 <= self.minimum <= self.maximum <= 255:
            raise ValueError("밝기 기준은 0~255이며 최소값이 최대값보다 클 수 없습니다.")


@dataclass(frozen=True)
class InspectionResult:
    verdict: str
    score: float
    score_meaning: str
    measurements: dict[str, float]
    method: str


class Inspector(Protocol):
    def inspect(self, image: Image.Image, roi: ROI, settings: BrightnessSettings) -> InspectionResult:
        """이미지와 설정을 검사하고 공통 결과를 반환한다."""
        ...


class BrightnessInspector:
    def inspect(self, image: Image.Image, roi: ROI, settings: BrightnessSettings) -> InspectionResult:
        roi.validate(image)
        settings.validate()
        area = image.crop((roi.x, roi.y, roi.x + roi.width, roi.y + roi.height))
        mean = ImageStat.Stat(area.convert("L")).mean[0]
        return InspectionResult(
            verdict="OK" if settings.minimum <= mean <= settings.maximum else "NG",
            score=mean / 255 * 100,
            score_meaning="밝기 점수 (0~100, 높을수록 밝음)",
            measurements={"mean_brightness": mean},
            method="brightness_rule",
        )


def roi_preview(image: Image.Image, roi: ROI) -> Image.Image:
    roi.validate(image)
    preview = image.convert("RGB").copy()
    draw = ImageDraw.Draw(preview)
    line_width = max(1, min(image.size) // 200)
    draw.rectangle((roi.x, roi.y, roi.x + roi.width - 1, roi.y + roi.height - 1),
                   outline="red", width=line_width)
    return preview
