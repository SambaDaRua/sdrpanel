def get_client_ip(request):
    """IP del visitante, para el límite de intentos de entrada.

    El servidor web que hay delante añade la IP real al final de
    X-Forwarded-For. Lo anterior lo puede escribir el visitante, así que se
    ignora.
    """
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
    return forwarded.split(',')[-1].strip() or request.META.get('REMOTE_ADDR')
