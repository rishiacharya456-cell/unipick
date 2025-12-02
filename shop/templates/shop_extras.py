from django import template

register = template.Library()

@register.filter(name='mul')
def mul(value, arg):
    """Multiply two numbers in templates"""
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0
