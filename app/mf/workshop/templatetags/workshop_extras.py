import re

from django import template

register = template.Library()


@register.filter
def softwrap(value, width=30):
    """Parte las «palabras» más largas que `width` caracteres insertando un espacio.

    El generador de PDF (xhtml2pdf) solo corta líneas en los espacios, así que una
    cadena larga sin espacios (un texto pegado, un serial, un correo largo) se sale de
    la hoja. Las palabras normales no se tocan. Devuelve texto plano: el escape de HTML
    lo sigue haciendo la plantilla.
    """
    try:
        width = max(int(width), 5)
    except (TypeError, ValueError):
        width = 30
    text = '' if value is None else str(value)

    def split_long(match):
        word = match.group(0)
        return ' '.join(word[i:i + width] for i in range(0, len(word), width))

    return re.sub(r'\S{%d,}' % (width + 1), split_long, text)
