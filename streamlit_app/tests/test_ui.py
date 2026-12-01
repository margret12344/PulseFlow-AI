from pulseflow_ui import ui


def test_text_blocks_follow_their_own_text_direction():
    html = ui.text_block("Restart the switch")

    assert 'dir="auto"' in html
    assert "text-align:start" in html


def test_text_blocks_escape_html():
    html = ui.text_block("<script>alert(1)</script>")

    assert "<script>" not in html
    assert "&lt;script&gt;" in html