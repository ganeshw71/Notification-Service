from jinja2 import Template as JinjaTemplate

def render_text(template_str: str, context: dict) -> str:
    return JinjaTemplate(template_str).render(**context)
