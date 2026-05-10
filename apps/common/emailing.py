from django.conf import settings
from django.core.mail import EmailMultiAlternatives


def send_html_email(subject, body, recipients, html_body=None, fail_silently=True):
    if not recipients:
        return 0
    message = EmailMultiAlternatives(
        subject=subject,
        body=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=recipients,
    )
    if html_body:
        message.attach_alternative(html_body, "text/html")
    return message.send(fail_silently=fail_silently)
