import hashlib
import math
from datetime import timedelta

from axes.helpers import get_client_cache_keys, get_client_username, get_cool_off
from django.core.cache import cache
from django.shortcuts import render
from django.utils import timezone


def _locks_key(username):
    # En minúsculas: la base de datos no distingue mayúsculas en el usuario
    digest = hashlib.sha256((username or '').lower().encode()).hexdigest()
    return 'lockout-keys-' + digest


def unlock_user(request, username):
    """Quita los bloqueos del usuario desde cualquier IP."""
    locks_key = _locks_key(username)
    keys = set(cache.get(locks_key, ()))
    # También los fallos sueltos desde la IP actual
    keys.update(get_client_cache_keys(request, {'username': username}))
    cache.delete_many([*keys, *('lockout-end-' + key for key in keys), locks_key])


def lockout_response(request, original_response=None, credentials=None):
    """Página de bloqueo con el tiempo que falta para poder entrar.

    django-axes no da ese dato, así que se guarda la hora de fin la primera vez
    que se muestra el bloqueo. add() no la cambia en los intentos siguientes, y
    caduca a la vez que el bloqueo.
    """
    now = timezone.now()
    cool_off = get_cool_off(request)
    timeout = math.ceil(cool_off.total_seconds())
    lock_key = get_client_cache_keys(request, credentials)[0]
    key = 'lockout-end-' + lock_key
    if cache.add(key, now + cool_off, timeout=timeout):
        # Apunta el bloqueo en el usuario, para poder quitarlo desde otra IP
        locks_key = _locks_key(get_client_username(request, credentials))
        cache.set(locks_key, {lock_key, *cache.get(locks_key, ())}, timeout=timeout)
    end = cache.get(key) or now + cool_off

    seconds = max(math.ceil((end - now).total_seconds()), 1)
    # Hora redondeada al minuto siguiente, para no decir una anterior al fin
    end_shown = (end + timedelta(seconds=59)).replace(second=0, microsecond=0)
    response = render(request, 'registration/bloqueado.html', {
        'minutes': math.ceil(seconds / 60),
        'end': end_shown,
    }, status=429)
    response['Retry-After'] = str(seconds)
    return response
