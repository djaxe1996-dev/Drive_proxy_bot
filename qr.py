import qrcode
from io import BytesIO


def generate_qr_bytes(data: str) -> bytes:
    qr = qrcode.QRCode(
        version=None,
        box_size=10,
        border=4,
    )
    qr.add_data(data)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")

    buffer = BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()