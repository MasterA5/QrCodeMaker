from __future__ import annotations

import base64
import json
import math
from io import BytesIO
from pathlib import Path

import qrcode
from flet import *
from flet_barcode_scanner import (
    BarcodeFormat,
    BarcodeScanner,
    CameraFacing,
    DetectionMode,
)
from flet_routing import FletRouter, Params
from PIL import Image as PILImage
from PIL import ImageDraw


def is_mobile_device(page_platform: PagePlatform):
    return page_platform in (
        PagePlatform.ANDROID,
        PagePlatform.IOS,
        PagePlatform.ANDROID_TV,
    )


class GeneratorButton(Container):
    def __init__(
        self,
        text: str | None = None,
        icon: IconValue | None = None,
        color: ColorValue | None = None,
        expanded_width: int | None = None,
        on_click: OptionalControlEventCallable = None,
    ):
        super().__init__()
        self.text = Text(text)
        self.content = Row(
            controls=[
                Icon(icon, color=Colors.WHITE),
                self.text,
            ],
            alignment=MainAxisAlignment.CENTER,
        )
        self.expanded_width = expanded_width
        self.alignment = alignment.center
        self.padding = 10
        self.border_radius = 20
        self.bgcolor = color
        self.on_click = on_click
        self.ink = True

    def did_mount(self):
        if not self.page:
            return

        if not is_mobile_device(self.page.platform):
            self.alignment = None
            self.expand = False
            self.open = False
            self.text.visible = False
            self.width = 45 if not self.open else self.expanded_width
            self.animate = Animation(300, AnimationCurve.DECELERATE)
            self.on_hover = self._on_hover
        self.update()

    def _on_hover(self, e: HoverEvent):
        if is_mobile_device(self.page.platform):
            return

        self.open = e.data == "true"
        self.text.visible = self.open
        self.width = 45 if not self.open else self.expanded_width
        self.border_radius = 10 if self.open else 20
        self.text.update()
        self.update()


class Home(View):
    def __init__(self, params: Params):
        super().__init__()
        self.params = params
        self.router: FletRouter = self.params.router
        self.scanner = BarcodeScanner(
            camera_facing=CameraFacing.BACK,
            detection_mode=DetectionMode.ONCE,
            formats=[BarcodeFormat.QR, BarcodeFormat.CODE128, BarcodeFormat.PDF417],
            torch=False,
            auto_close=True,
            overlay_title="Show the code to the camera",
            on_result=self.handle_sumbit,
        )
        self.export_mode: str = "png"  # "png" o "pdf"
        self.last_pdf_bytes: bytes | None = None
        self.navigation_bar = NavigationBar(
            destinations=[
                NavigationBarDestination(icon=Icons.HOME, label="Inicio"),
                NavigationBarDestination(icon=Icons.QR_CODE, label="Escanear QR"),
            ],
            selected_index=0,
            on_change=self._handle_navigation,
        )

        self.appbar = AppBar(
            leading=IconButton(
                Icons.ARROW_BACK,
                on_click=self.router.back(),
                visible=len(self.router.stack) > 1,
            ),
            title=Row(
                controls=[
                    Icon(
                        Icons.QR_CODE,
                        color=Colors.WHITE,
                    ),
                    Text("QR Maker"),
                ],
                vertical_alignment=CrossAxisAlignment.CENTER,
            ),
        )

        self.file_picker = FilePicker(on_result=self.on_save_result)
        self.data_field = TextField(
            value="https://google.com",
            label="Ingresa los datos para crear el QR",
            on_change=self.on_text_change,
            on_submit=self.on_text_change,
            autofocus=True,
            width=360,
        )
        self.grid_switch = Switch(
            label="Grilla X × Y",
            value=True,
            on_change=self.on_grid_change,
        )
        self.cols_field = TextField(
            value="4",
            label="Columnas (X)",
            width=110,
            keyboard_type=KeyboardType.NUMBER,
            on_change=self.on_grid_change,
            visible=True,
        )
        self.rows_field = TextField(
            value="4",
            label="Filas (Y)",
            width=110,
            keyboard_type=KeyboardType.NUMBER,
            on_change=self.on_grid_change,
            visible=True,
        )
        self.unique_switch = Switch(
            label="Valor Unico",
            value=False,
            on_change=self.on_grid_change,
        )
        self.unique_field = TextField(
            value="4",
            label="Valor X e Y",
            width=120,
            keyboard_type=KeyboardType.NUMBER,
            on_change=self.on_grid_change,
            visible=False,
        )

        self.qr_image = Image(
            width=260,
            height=260,
            fit=ImageFit.CONTAIN,
            visible=False,
        )
        self.status_text = Text(
            "Escribe algo para generar el código QR...",
            color=Colors.GREY_600,
        )
        self.save_png_button = ElevatedButton(
            "Guardar como PNG",
            icon=Icons.DOWNLOAD,
            disabled=True,
        )
        self.save_pdf_button = ElevatedButton(
            "Exportar como PDF",
            icon=Icons.PICTURE_AS_PDF,
            disabled=True,
        )

        self.home_content = self.__build_home_content()
        self.scanner_content = self.__build_qr_scanner_content()
        self.controls = [self.__build_home_content()]

    def __build_home_content(self):
        return Column(
            controls=[
                Container(
                    content=self.qr_image,
                    padding=12,
                    bgcolor=Colors.WHITE,
                    border_radius=12,
                ),
                self.data_field,
                Column(
                    controls=[
                        Row(
                            controls=[
                                self.grid_switch,
                                self.cols_field,
                                self.rows_field,
                            ],
                            alignment=MainAxisAlignment.CENTER,
                            spacing=12,
                            wrap=True,
                        ),
                        Row(
                            controls=[self.unique_switch, self.unique_field],
                            alignment=MainAxisAlignment.CENTER,
                            spacing=12,
                            wrap=True,
                        ),
                    ]
                ),
                Row(
                    controls=[
                        GeneratorButton(
                            text="Generar Link Para Whatsapp",
                            icon=Icons.CHAT,
                            color=Colors.GREEN_800,
                            on_click=lambda e: self._set_preset_data(
                                "https://wa.me/numero"
                            ),
                            expanded_width=235,
                        ),
                        GeneratorButton(
                            text="Generar Link",
                            icon=Icons.LINK,
                            color=Colors.BLUE,
                            on_click=lambda e: self._set_preset_data(
                                "https://google.com"
                            ),
                            expanded_width=135,
                        ),
                    ],
                    scroll="auto",
                    expand=True,
                    wrap=is_mobile_device(self.page.platform)
                    if self.page is not None
                    else True,
                ),
                Row(
                    controls=[
                        self.save_png_button,
                        self.save_pdf_button,
                    ],
                    alignment=MainAxisAlignment.CENTER,
                    spacing=12,
                    wrap=True,
                ),
                self.status_text,
            ],
            horizontal_alignment=CrossAxisAlignment.CENTER,
            spacing=16,
        )

    def __build_qr_scanner_content(self):
        return Column(
            controls=[
                Container(
                    content=Row(
                        controls=[
                            Icon(Icons.QR_CODE, color=Colors.WHITE),
                            Text("Escanear QR"),
                        ],
                        alignment=MainAxisAlignment.CENTER,
                    ),
                    padding=10,
                    bgcolor=Colors.BLUE_700,
                    border_radius=10,
                    ink=True,
                    on_click=self.open_scanner,
                ),
            ],
            expand=True,
            alignment=MainAxisAlignment.END,
        )

    def _set_preset_data(self, value: str):
        self.data_field.value = value
        self.data_field.update()
        self.render_qr(value)

    def _parse_grid_dimensions(self) -> tuple[int, int]:
        if self.unique_switch.value:
            try:
                size = max(1, min(64, int(self.unique_field.value or "1")))
            except ValueError:
                size = 1
            return size, size

        try:
            cols = max(1, min(64, int(self.cols_field.value or "1")))
        except ValueError:
            cols = 1

        try:
            rows = max(1, min(64, int(self.rows_field.value or "1")))
        except ValueError:
            rows = 1

        return cols, rows

    def _build_single_qr(
        self, texto: str, box_size: int = 8, border: int = 2
    ) -> PILImage.Image:
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=box_size,
            border=border,
        )
        qr.add_data(texto)
        qr.make(fit=True)
        return qr.make_image(fill_color="black", back_color="white").convert("RGB")

    def _build_grid_image(self, texto: str, cols: int, rows: int) -> PILImage.Image:
        total_cells = cols * rows
        if total_cells <= 25:
            cell_size = 180
            gap = 12
            box_size = 5
        elif total_cells <= 128:
            cell_size = 110
            gap = 8
            box_size = 3
        else:
            cell_size = 72
            gap = 4
            box_size = 2

        margin = gap * 2
        width = margin * 2 + cols * cell_size + max(0, cols - 1) * gap
        height = margin * 2 + rows * cell_size + max(0, rows - 1) * gap

        canvas = PILImage.new("RGB", (width, height), "white")
        draw = ImageDraw.Draw(canvas)

        base_qr = self._build_single_qr(texto, box_size=box_size, border=1)
        qr_inner_size = max(16, cell_size - 8)
        resized_qr = base_qr.resize(
            (qr_inner_size, qr_inner_size),
            PILImage.Resampling.NEAREST,
        )

        for r in range(rows):
            for c in range(cols):
                x0 = margin + c * (cell_size + gap)
                y0 = margin + r * (cell_size + gap)
                x1 = x0 + cell_size
                y1 = y0 + cell_size

                draw.rectangle([x0, y0, x1, y1], outline="#D0D7DE", width=1)
                paste_x = x0 + (cell_size - qr_inner_size) // 2
                paste_y = y0 + (cell_size - qr_inner_size) // 2
                canvas.paste(resized_qr, (paste_x, paste_y))

        return canvas

    def _build_pdf_bytes(self, grid_img: PILImage.Image, cols: int, rows: int) -> bytes:
        max_rows_per_page = 32
        pages: list[PILImage.Image] = []

        if rows <= max_rows_per_page:
            pages.append(grid_img)
        else:
            num_pages = math.ceil(rows / max_rows_per_page)
            row_height = grid_img.height / rows
            for p in range(num_pages):
                start_row = p * max_rows_per_page
                end_row = min(rows, (p + 1) * max_rows_per_page)
                top = int(start_row * row_height)
                bottom = int(end_row * row_height)
                cropped = grid_img.crop((0, top, grid_img.width, bottom))
                pages.append(cropped)

        pdf_buffer = BytesIO()
        first_page, *rest_pages = pages
        first_page.save(
            pdf_buffer,
            format="PDF",
            resolution=150.0,
            save_all=bool(rest_pages),
            append_images=rest_pages,
        )
        return pdf_buffer.getvalue()

    def render_qr(self, data: str):
        texto = data.strip()
        if not texto:
            self.qr_image.visible = False
            self.qr_image.src_base64 = None
            self.last_pdf_bytes = None
            self.save_png_button.disabled = True
            self.save_pdf_button.disabled = True
            self.status_text.value = "Escribe algo para generar el código QR..."
            if self.page is not None:
                self.page.update()
            return

        if self.grid_switch.value or self.unique_switch.value:
            cols, rows = self._parse_grid_dimensions()
            img = self._build_grid_image(texto, cols, rows)
            self.last_pdf_bytes = self._build_pdf_bytes(img, cols, rows)
            modo = "Valor Único" if self.unique_switch.value else "Grilla"
            desc = (
                f"{modo} {cols}×{rows} ({cols * rows} QRs) | Caracteres: {len(texto)}"
            )
        else:
            img = self._build_single_qr(texto, box_size=10, border=2)
            self.last_pdf_bytes = self._build_pdf_bytes(img, 1, 1)
            desc = f"QR individual | Caracteres: {len(texto)}"

        buffer = BytesIO()
        img.save(buffer, format="PNG")
        b64_data = base64.b64encode(buffer.getvalue()).decode("utf-8")

        self.qr_image.src_base64 = b64_data
        self.qr_image.visible = True
        self.save_png_button.disabled = False
        self.save_pdf_button.disabled = False
        self.status_text.value = desc
        if self.page is not None:
            self.page.update()

    def on_text_change(self, e: ControlEvent):
        self.render_qr(e.control.value or "")

    def _sync_switch_fields(self):
        self.cols_field.visible = self.grid_switch.value
        self.rows_field.visible = self.grid_switch.value
        self.unique_field.visible = self.unique_switch.value

        self.grid_switch.update()
        self.unique_switch.update()
        self.cols_field.update()
        self.rows_field.update()
        self.unique_field.update()

    def on_grid_change(self, e: ControlEvent):
        if not e.control.value:
            return

        if int(e.control.value) > 64:
            e.control.value = "64"

        e.control.update()

        if e.control is self.grid_switch and self.grid_switch.value:
            self.unique_switch.value = False
            self._sync_switch_fields()
        elif e.control is self.unique_switch and self.unique_switch.value:
            self.grid_switch.value = False
            self._sync_switch_fields()
        elif e.control in (self.grid_switch, self.unique_switch):
            self._sync_switch_fields()

        self.render_qr(self.data_field.value or "")

    def save_img(self, e: ControlEvent):
        if not self.qr_image.src_base64:
            return

        self.export_mode = "png"
        self.file_picker.save_file(
            dialog_title="Guardar código QR como PNG",
            file_name="codigo_qr.png",
            allowed_extensions=["png"],
        )

    def save_pdf(self, e: ControlEvent):
        if not self.last_pdf_bytes:
            return

        self.export_mode = "pdf"
        self.file_picker.save_file(
            dialog_title="Exportar código QR como PDF",
            file_name="codigo_qr.pdf",
            allowed_extensions=["pdf"],
        )

    def did_mount(self):
        if is_mobile_device(self.page.platform):
            self.page.overlay.append(self.scanner)
            self.page.update()

        self._handle_navigation(
            ControlEvent(
                "_none",
                "_none",
                "1",
                self.navigation_bar,
                self.page,
            )
        )
        self.save_png_button.on_click = self.save_img
        self.save_pdf_button.on_click = self.save_pdf

        if self.page is not None and self.file_picker not in self.page.overlay:
            self.page.overlay.append(self.file_picker)

        self.render_qr(self.data_field.value or "")

    def on_save_result(self, e: FilePickerResultEvent):
        if not e.path:
            return

        if self.export_mode == "pdf" and self.last_pdf_bytes:
            target_path = Path(e.path)
            if target_path.suffix.lower() != ".pdf":
                target_path = target_path.with_suffix(".pdf")
            target_path.write_bytes(self.last_pdf_bytes)
            self.status_text.value = f"PDF exportado en: {target_path}"
        elif self.qr_image.src_base64:
            target_path = Path(e.path)
            if target_path.suffix.lower() != ".png":
                target_path = target_path.with_suffix(".png")
            img_bytes = base64.b64decode(self.qr_image.src_base64)
            target_path.write_bytes(img_bytes)
            self.status_text.value = f"PNG guardado en: {target_path}"

        if self.page is not None:
            self.page.update()

    def handle_sumbit(self, e):
        data = json.loads(e.data)["rawValue"]
        parsed_data = json.loads(data)

        self.page.open(
            AlertDialog(
                content=Text(data),
                modal=True,
                actions=[
                    Button(
                        "Close",
                        on_click=lambda e: self.page.close(e.control),
                    )
                ],
            )
        )

    def open_scanner(self, e):
        # if not is_mobile_device(self.page.platform):
        #     return

        try:
            self.scanner.start()
        except Exception as e:
            self.page.open(
                AlertDialog(
                    content=Text(e),
                    modal=True,
                    actions=[
                        Button(
                            "Close",
                            on_click=lambda e: self.page.close(e.control.parent),
                        )
                    ],
                )
            )

    def _handle_navigation(self, e):
        idx = int(e.data)

        dests = {0: self.home_content, 1: self.scanner_content}

        self.controls = [dests.get(idx, dests.get(0))]

        self.update()


def main(page: Page):
    page.title = "QR Maker"
    page.padding = 24
    page.horizontal_alignment = CrossAxisAlignment.CENTER
    page.adaptive = True

    page.platform = PagePlatform.ANDROID

    if not is_mobile_device(page.platform):
        page.window.width = 500
        page.window.height = 850
        page.window.resizable = False

    router = FletRouter(
        page=page,
        initial_route="/",
    )

    @router.route("/")
    def home(params: Params):
        return Home(params)


app(target=main)
