from backend.config.config import config
from email.message import EmailMessage
import aiosmtplib
class EmailService:
    @staticmethod
    async def send_verification_email(to_email: str, code: str) -> None:
        message = EmailMessage()
        message["From"] = f"Chess App <{config.mail.user}>"
        message["To"] = to_email
        message["Subject"] = "Kod pro overeni registrace"
        message.set_content(
            f"Ahoj!\n\n"
            f"Tvuj overovaci kod pro registraci je: {code}\n"
            f"Kod je platny 10 minut.\n\n"
            f"Pokud jsi o registraci nezadal, tento e-mail ignoruj."
        )

        await aiosmtplib.send(
            message,
            hostname=config.mail.host,
            port=config.mail.port,
            username=config.mail.user,
            password=config.mail.password,
            use_tls=True,
        )


    async def send_reset_password_email(to_email: str, code: str) -> None:
        message = EmailMessage()
        message["From"] = f"Chess App <{config.mail.user}>"
        message["To"] = to_email
        message["Subject"] = "Kod pro zmenu hesla"
        message.set_content(
            f"Ahoj!\n\n"
            f"Tvuj kod pro zmenu hesla je: {code}\n"
            f"Kod je platny 10 minut.\n\n"
            f"Pokud jsi o zmene hesla nezadal, tento e-mail ignoruj."
        )

        await aiosmtplib.send(
            message,
            hostname=config.mail.host,
            port=config.mail.port,
            username=config.mail.user,
            password=config.mail.password,
            use_tls=True,
        )