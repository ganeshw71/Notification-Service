from app.template_engine import render_text

def test_template_render():
    out = render_text("Hello {{ name }}", {"name": "Ganesh"})
    assert out == "Hello Ganesh"
