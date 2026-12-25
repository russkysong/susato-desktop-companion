import json
from PySide6.QtGui import QImage
from tools.export_codex_companion import export_codex_companion, PICKS, ROWS


def test_export_uses_current_susato_and_valid_cells(tmp_path):
    manifest = export_codex_companion(tmp_path / 'susato')
    data = json.loads(manifest.read_text())
    assert data['id'] == 'susato'
    assert data['spriteVersionNumber'] == 1
    atlas = QImage(str(manifest.parent / data['spritesheetPath']))
    assert (atlas.width(), atlas.height()) == (1536, 1872)
    for row, (_, count) in enumerate(ROWS):
        for col in range(8):
            cell = atlas.copy(col * 192, row * 208, 192, 208)
            occupied = any(cell.pixelColor(x, y).alpha() for y in range(208) for x in range(192))
            assert occupied == (col < count)
            assert cell.pixelColor(0, 0).alpha() == 0
    jump = [atlas.copy(i * 192, 4 * 208, 192, 208) for i in range(5)]
    def feet(image):
        return max(y for y in range(208) for x in range(192) if image.pixelColor(x,y).alpha())
    assert feet(jump[2]) < feet(jump[0]) - 15
    assert feet(jump[0]) == feet(jump[4])


def test_every_row_has_its_own_drawing_and_none_falls_back(tmp_path, caplog):
    atlas = QImage(str(export_codex_companion(tmp_path).with_name('spritesheet.png')))
    assert 'falling back' not in caplog.text
    standing = atlas.copy(2 * 192, 0, 192, 208)
    waving, done = (atlas.copy(2 * 192, row * 208, 192, 208) for row in (3, 4))
    assert waving != standing and done != standing and waving != done


def test_each_codex_state_shows_a_different_motion():
    motions = [mood for mood, _ in ROWS]
    assert len(set(motions)) == len(motions)
    assert all(len(PICKS[mood]) == count for mood, count in ROWS if mood in PICKS)
