from django import template

register = template.Library()

@register.filter
def index(indexable, i):
    """Get item from list by index"""
    try:
        return indexable[int(i)]
    except (IndexError, ValueError, TypeError):
        return None
