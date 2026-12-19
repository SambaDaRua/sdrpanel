import math
from datetime import timedelta

from axes.helpers import get_client_cache_keys, get_cool_off
from django.core.cache import cache
from django.shortcuts import render
from django.utils import timezone


def lockout_response(request, original_response=None, credentials=None):
    """Página de bloqueo con el tiempo que falta para poder entrar.

    django-axes no da ese dato, así que se guarda la hora de fin la primera vez
    que se muestra el bloqueo. add() no la cambia en los intentos siguientes, y
    caduca a la vez que el bloqueo.
    """
    now = timezone.now()
    cool_off = get_cool_off(request)
    key = 'lockout-end-' + get_client_cache_keys(request, credentials)[0]
    cache.add(key, now + cool_off, timeout=math.ceil(cool_off.total_seconds()))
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
