"""Streamlit 비전검사 PoC 화면."""
from datetime import datetime
from hashlib import sha256
from io import BytesIO

import streamlit as st
from PIL import Image, ImageOps, UnidentifiedImageError

from inspection import BrightnessInspector, BrightnessSettings, ROI, roi_preview

st.set_page_config(page_title="비전검사 PoC", layout="wide")
st.title("비전검사 PoC")
st.caption("ROI의 평균 밝기를 기준으로 검사합니다. 기본 기준은 현장 합격 기준이 아닌 예시입니다.")

if "results" not in st.session_state:
    st.session_state.results = []

uploaded = st.file_uploader("검사 이미지 업로드", type=["png", "jpg", "jpeg"])
if uploaded is None:
    st.session_state.pop("image_id", None)
    st.info("PNG 또는 JPG 이미지를 업로드해 주세요.")
else:
    data = uploaded.getvalue()
    try:
        with Image.open(BytesIO(data)) as opened:
            opened.load()
            image = ImageOps.exif_transpose(opened).convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        st.error("이미지를 읽을 수 없습니다. 올바른 PNG 또는 JPG 파일을 선택해 주세요.")
    else:
        image_id = (uploaded.name, sha256(data).hexdigest())
        if st.session_state.get("image_id") != image_id:
            st.session_state.image_id = image_id
            st.session_state.roi_x = 0
            st.session_state.roi_y = 0
            st.session_state.roi_width = image.width
            st.session_state.roi_height = image.height

        st.write(f"이미지 크기: {image.width} × {image.height} 픽셀")
        st.subheader("관심 영역 (ROI)")
        st.caption("좌상단이 (0, 0)입니다. x는 오른쪽, y는 아래쪽으로 증가합니다.")
        cols = st.columns(4)
        x = cols[0].number_input("시작 x", min_value=0, step=1, key="roi_x")
        y = cols[1].number_input("시작 y", min_value=0, step=1, key="roi_y")
        width = cols[2].number_input("너비", min_value=1, step=1, key="roi_width")
        height = cols[3].number_input("높이", min_value=1, step=1, key="roi_height")
        roi = ROI(x, y, width, height)
        try:
            roi.validate(image)
            roi_error = None
        except ValueError as exc:
            roi_error = str(exc)
            st.error(roi_error)

        left, right = st.columns(2)
        left.image(image, caption="원본 이미지", use_container_width=True)
        if roi_error is None:
            right.image(roi_preview(image, roi), caption="ROI 미리보기", use_container_width=True)

        st.subheader("밝기 판정 기준")
        cols = st.columns(2)
        minimum = cols[0].number_input("최소 밝기", min_value=0, max_value=255, value=80, step=1)
        maximum = cols[1].number_input("최대 밝기", min_value=0, max_value=255, value=180, step=1)
        settings = BrightnessSettings(minimum, maximum)
        try:
            settings.validate()
            settings_error = None
        except ValueError as exc:
            settings_error = str(exc)
            st.error(settings_error)

        if st.button("검사하기", type="primary", disabled=bool(roi_error or settings_error)):
            result = BrightnessInspector().inspect(image, roi, settings)
            st.session_state.results.append({
                "검사 시각": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "파일명": uploaded.name,
                "이미지 크기": f"{image.width} × {image.height}",
                "ROI (x, y, 너비, 높이)": f"{x}, {y}, {width}, {height}",
                "밝기 기준": f"{minimum}~{maximum}",
                "평균 밝기": round(result.measurements["mean_brightness"], 2),
                "밝기 점수": round(result.score, 1),
                "판정": result.verdict,
            })

st.subheader("검사 결과")
st.caption("밝기 점수는 밝기를 0~100으로 환산한 값이며 양품 확률이나 신뢰도가 아닙니다. 결과는 현재 세션에서만 유지됩니다.")
if st.session_state.results:
    latest = st.session_state.results[-1]
    st.write(f"최근 판정: **{latest['판정']}** | 평균 밝기: **{latest['평균 밝기']:.2f}** | 밝기 점수: **{latest['밝기 점수']:.1f}**")
    st.dataframe(st.session_state.results, hide_index=True, use_container_width=True)
else:
    st.info("아직 검사 결과가 없습니다.")
