from __future__ import annotations

import base64
from io import BytesIO
from pathlib import Path

import qrcode
from flet import *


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
            alignment=MainAxisAlignment.CENTER
        )
        self.expanded_width = expanded_width
        self.alignment = alignment.center
        self.padding = 10
        self.border_radius = 20
        self.bgcolor = color
        self.on_click = on_click
        self.ink = True

    def did_mount(self):
        if not self.page.platform in (
            PagePlatform.ANDROID,
            PagePlatform.IOS,
            PagePlatform.ANDROID_TV,
        ):
            self.alignment = None
            self.expand = False
            self.open = False
            self.text.visible = False
            self.width = 45 if not self.open else self.expanded_width
            self.animate = Animation(300, AnimationCurve.DECELERATE)
            self.on_hover = self._on_hover

    def _on_hover(self, e: HoverEvent):
        if self.page.platform in (
            PagePlatform.ANDROID,
            PagePlatform.IOS,
            PagePlatform.ANDROID_TV,
        ):
            return

        self.open = e.data == "true"
        self.text.visible = self.open
        self.width = 45 if not self.open else self.expanded_width
        self.text.update()
        self.update()


def main(page: Page):
    page.title = "Generador de QR en tiempo real"
    page.padding = 24
    page.horizontal_alignment = CrossAxisAlignment.CENTER

    page.platform = PagePlatform.ANDROID

    qr_image = Image(
        width=240,
        height=240,
        fit=ImageFit.CONTAIN,
        visible=False,
    )

    status_text = Text(
        "Escribe algo para generar el código QR...",
        color=Colors.GREY_600,
    )

    save_button = ElevatedButton(
        "Guardar QR como PNG",
        icon=Icons.DOWNLOAD,
        disabled=True,
    )

    def render_qr(data: str):
        texto = data.strip()
        if not texto:
            qr_image.visible = False
            qr_image.src_base64 = None
            save_button.disabled = True
            status_text.value = "Escribe algo para generar el código QR..."
            page.update()
            return

        # Crear una instancia limpia evita que se sumen textos anteriores
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=10,
            border=2,
        )
        qr.add_data(texto)
        qr.make(fit=True)

        img = qr.make_image(fill_color="black", back_color="white")

        buffer = BytesIO()
        img.save(buffer, format="PNG")
        b64_data = base64.b64encode(buffer.getvalue()).decode("utf-8")

        qr_image.src_base64 = b64_data
        qr_image.visible = True
        save_button.disabled = False
        status_text.value = f"Caracteres: {len(texto)} | Versión QR: {qr.version}"
        page.update()

    def on_text_change(e: ControlEvent):
        render_qr(e.control.value or "")

    def on_save_result(e: FilePickerResultEvent):
        if not e.path or not qr_image.src_base64:
            return

        target_path = Path(e.path)
        if target_path.suffix.lower() != ".png":
            target_path = target_path.with_suffix(".png")

        img_bytes = base64.b64decode(qr_image.src_base64)
        target_path.write_bytes(img_bytes)

        status_text.value = f"Guardado en: {target_path}"
        page.update()

    file_picker = FilePicker(on_result=on_save_result)
    page.overlay.append(file_picker)

    def save_img(e: ControlEvent):
        if not qr_image.src_base64:
            return
        file_picker.save_file(
            dialog_title="Guardar código QR",
            file_name="codigo_qr.png",
            allowed_extensions=["png"],
        )

    save_button.on_click = save_img

    data_field = TextField(
        value="https://google.com",
        label="Ingresa los datos para crear el QR",
        on_change=on_text_change,
        on_submit=on_text_change,
        autofocus=True,
        width=360,
    )

    page.add(
        Column(
            controls=[
                Container(
                    content=qr_image,
                    padding=12,
                    bgcolor=Colors.WHITE,
                    border_radius=12,
                ),
                data_field,
                Row(
                    controls=[
                        GeneratorButton(
                            text="Generar Link Para Whatsapp",
                            icon=Icons.CHAT,
                            color=Colors.GREEN_800,
                            on_click=lambda e: (
                                setattr(data_field, "value", "https://wa.me/numero"),
                                data_field.update(),
                            ),
                            expanded_width=235,
                        ),
                        GeneratorButton(
                            text="Generar Link",
                            icon=Icons.LINK,
                            color=Colors.BLUE,
                            on_click=lambda e: (
                                setattr(data_field, "value", "https://"),
                                data_field.update(),
                            ),
                            expanded_width=135,
                        ),
                        GeneratorButton(
                            text="Generar Desde Imagen",
                            icon=Icons.IMAGE,
                            color=Colors.BLUE_GREY_700,
                            on_click=lambda e: (
                                setattr(data_field, "value", "https://"),
                                data_field.update(),
                            ),
                            expanded_width=200,
                        ),
                    ],
                    scroll="auto",
                    expand=True,
                    wrap=True,
                ),
                save_button,
            ],
            horizontal_alignment=CrossAxisAlignment.CENTER,
            spacing=16,
        )
    )

    render_qr(data_field.value)


app(target=main)
