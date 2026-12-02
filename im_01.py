import base64
from io import BytesIO
from pathlib import Path

import streamlit as st
import pandas as pd
from PIL import Image, ImageChops
import plotly.express as px

# st.logo("logo.png")

BASE_DIR = Path(__file__).parent
LOGO_PATH = BASE_DIR / "i3L.png"
HEADER_IMAGE_PATHS = (
    BASE_DIR / "SHL.png",
    BASE_DIR / "BT v1.png",
)
LOGO_HEIGHT_PX = 60  # display height of the i3L logo (smaller number = smaller logo)
HEADER_IMAGE_HEIGHT_PX = 70  # display height of the SHL and BT logos (smaller number = smaller logos)
HEADER_GAP_PX = 8  # vertical space between the i3L logo and the two logos below it
HEADER_ROW_GAP_PX = 16  # horizontal space between the SHL and BT logos (smaller number = closer)
INPUT_GRID = [0.3, 1, 1, 1, 1.]  # column widths: axis name, Start, Interval, Points, image size (bigger last number = narrower inputs)


def trim_border(img, tolerance=10):
    if img.mode in ("RGBA", "LA") or "transparency" in img.info:
        rgba = img.convert("RGBA")
        mask = rgba.getchannel("A").point(lambda a: 255 if a > tolerance else 0)
        bbox = mask.getbbox()
        if bbox:
            rgba = rgba.crop(bbox)
        img = rgba
    rgb_view = img.convert("RGB")
    background = Image.new("RGB", rgb_view.size, rgb_view.getpixel((0, 0)))
    diff = ImageChops.difference(rgb_view, background).convert("L")
    bbox = diff.point(lambda v: 255 if v > tolerance else 0).getbbox()
    if bbox:
        return img.crop(bbox)
    return img


@st.cache_data
def img_tag(path, height_px):
    img = trim_border(Image.open(path))
    target_height = 2 * height_px  # keep twice the display resolution so the logo stays sharp
    if img.height > target_height:
        target_width = round(img.width * target_height / img.height)
        img = img.resize((target_width, target_height), Image.LANCZOS)
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    data = base64.b64encode(buffer.getvalue()).decode()
    return (
        f"<img src='data:image/png;base64,{data}' "
        f"style='height:{height_px}px; width:auto; max-width:100%; object-fit:contain;'>"
    )


def render_header():
    logo_html = ""
    if LOGO_PATH.exists():
        logo_html = img_tag(str(LOGO_PATH), LOGO_HEIGHT_PX)

    row_html = ""
    for path in HEADER_IMAGE_PATHS:
        if path.exists():
            row_html += img_tag(str(path), HEADER_IMAGE_HEIGHT_PX)

    st.markdown(
        f"""
        <div style='display:flex; flex-direction:column; align-items:center; gap:{HEADER_GAP_PX}px;'>
            <div style='display:flex; justify-content:center;'>{logo_html}</div>
            <div style='display:flex; flex-wrap:wrap; justify-content:center; align-items:center; gap:{HEADER_ROW_GAP_PX}px;'>
                {row_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


render_header()

st.title("Pixel Grid Inspector")


uploaded_file = st.file_uploader("Upload image", type=["png", "jpg", "jpeg"])

if uploaded_file is not None:

    img = Image.open(uploaded_file).convert("RGB")
    width, height = img.size

    # Compact settings grid: one row per axis, one column per setting
    head = st.columns(INPUT_GRID)
    head[1].caption("Start")
    head[2].caption("Interval")
    head[3].caption("Points")
    # head[4].caption(f"Image size: {width} × {height} px")

    row = st.columns(INPUT_GRID, vertical_alignment="center")
    row[0].markdown("**X**")
    x0 = row[1].number_input("Start X", 0, width-1, 5, step=1, label_visibility="collapsed")
    dx = row[2].number_input("Interval X", 1, width, 50, step=1, label_visibility="collapsed")
    nx = row[3].number_input("Number of points in X direction", 1, 100, 1, label_visibility="collapsed")

    row = st.columns(INPUT_GRID, vertical_alignment="center")
    row[0].markdown("**Y**")
    y0 = row[1].number_input("Start Y", 0, height-1, 5, step=1, label_visibility="collapsed")
    dy = row[2].number_input("Interval Y", 1, height, 50, step=1, label_visibility="collapsed")
    ny = row[3].number_input("Number of points in Y direction", 1, 100, 1, label_visibility="collapsed")


    # # Base point
    # x0 = st.number_input("Start X", 0, width-1, 0, step=1)
    # y0 = st.number_input("Start Y", 0, height-1, 0, step=1)

    # # Interval
    # dx = st.number_input("Interval X (dx)", 1, width, 50, step=1)
    # dy = st.number_input("Interval Y (dy)", 1, height, 50, step=1)

    # # Number of points
    # nx = st.number_input("Number of points in X direction", 1, 100, 5)
    # ny = st.number_input("Number of points in Y direction", 1, 100, 5)

    points_x = []
    points_y = []
    marker_numbers = []
    rgb_values = []

    marker_id = 1

    for iy in range(ny):
        for ix in range(nx):

            x = x0 + ix * dx
            y = y0 + iy * dy

            if x < width and y < height:

                r, g, b = img.getpixel((x, y))

                points_x.append(x)
                points_y.append(y)
                marker_numbers.append(marker_id)

                rgb_values.append({
                    "Marker": marker_id,
                    "X": x,
                    "Y": y,
                    "R": r,
                    "G": g,
                    "B": b
                })

                marker_id += 1

    # Create DataFrame
    df = pd.DataFrame(rgb_values)

    # Show image
    fig = px.imshow(img)

    fig.add_scatter(
        x=points_x,
        y=points_y,
        mode="markers+text",
        marker=dict(size=2, color="red"),
        text=marker_numbers,
        textposition="top center",

        textfont=dict(
        color="rgb(255,15,0)",   # ← change number color here
        size=16,
        family="Arial"
        ),

        showlegend=False
    )

    fig.update_layout(
        width=1000,   # figure width in pixels
        height=800    # figure height in pixels
    )

    st.plotly_chart(fig, use_container_width=True)

    # Show table AFTER image
    st.subheader("RGB Values Table")
    st.dataframe(df, use_container_width=True)

    # Download button
    csv = df.to_csv(index=False).encode('utf-8')

    st.download_button(
        "Download CSV",
        csv,
        "rgb_values.csv",
        "text/csv"

    )
