from services.email_service import send_verification_code


TEST_EMAIL = "djaxe1996@gmail.com"


send_verification_code(
    to_email=TEST_EMAIL,
    code="482913",
)

print("Письмо успешно отправлено")