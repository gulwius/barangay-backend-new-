import json
import base64
import logging
from pywebpush import webpush, WebPushException
from django.conf import settings

logger = logging.getLogger(__name__)


def _load_vapid():
    key = settings.VAPID_PRIVATE_KEY
    if not key:
        logger.error('VAPID_PRIVATE_KEY is not set in .env')
        return None
    try:
        from py_vapid import Vapid01
        from cryptography.hazmat.primitives.serialization import (
            load_der_private_key, Encoding, PrivateFormat, NoEncryption
        )
        # Decode base64url-encoded DER to bytes
        padding = '=' * (-len(key) % 4)
        der_bytes = base64.urlsafe_b64decode(key + padding)
        # Load via cryptography, then re-export as PEM for py_vapid
        private_key = load_der_private_key(der_bytes, password=None)
        pem = private_key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption())
        return Vapid01.from_pem(pem)
    except Exception as exc:
        logger.error(f'Failed to load VAPID private key: {exc}')
        return None


def send_push(user, title, body, url='/'):
    subscriptions = list(user.push_subscriptions.all())
    if not subscriptions:
        logger.info(f'No push subscriptions for {user.email}')
        return

    vapid = _load_vapid()
    if not vapid:
        return

    for sub in subscriptions:
        try:
            webpush(
                subscription_info={
                    'endpoint': sub.endpoint,
                    'keys': {
                        'p256dh': sub.p256dh,
                        'auth': sub.auth,
                    },
                },
                data=json.dumps({'title': title, 'body': body, 'url': url}),
                vapid_private_key=vapid,
                vapid_claims={'sub': f'mailto:{settings.VAPID_EMAIL}'},
            )
            logger.info(f'Push sent to {user.email}')
        except WebPushException as exc:
            logger.warning(f'WebPushException for {user.email}: {exc}')
            if exc.response is not None and exc.response.status_code == 410:
                logger.info(f'Subscription expired, deleting: {sub.endpoint[:40]}')
                sub.delete()
        except Exception as exc:
            logger.error(f'Unexpected push error for {user.email}: {exc}')


def send_push(user, title, body, url='/'):
    subscriptions = list(user.push_subscriptions.all())
    if not subscriptions:
        logger.info(f'No push subscriptions for {user.email}')
        return

    vapid = _load_vapid()
    if not vapid:
        return

    for sub in subscriptions:
        try:
            webpush(
                subscription_info={
                    'endpoint': sub.endpoint,
                    'keys': {
                        'p256dh': sub.p256dh,
                        'auth': sub.auth,
                    },
                },
                data=json.dumps({'title': title, 'body': body, 'url': url}),
                vapid_private_key=vapid,
                vapid_claims={'sub': f'mailto:{settings.VAPID_EMAIL}'},
            )
            logger.info(f'Push sent to {user.email}')
        except WebPushException as exc:
            logger.warning(f'WebPushException for {user.email}: {exc}')
            if exc.response is not None and exc.response.status_code == 410:
                logger.info(f'Subscription expired, deleting: {sub.endpoint[:40]}')
                sub.delete()
        except Exception as exc:
            logger.error(f'Unexpected push error for {user.email}: {exc}')
