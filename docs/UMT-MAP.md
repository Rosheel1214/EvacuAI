# EvacuAI · UMT-inspired campus with solar walkway

This student model shows one walk at a time. It uses made-up distances, paths and gates. Use it only as a classroom simulation. Real evacuation decisions require official campus information.

## First look

You can double-click the separate offline HTML file to open it in Chrome. It needs no installation. Both versions have the same controls.

1. Click **Solar walk**. You will see the shaded path in front of the field.
2. Click **Hide roof** to check the blue V-shaped supports, entrance steps and brick paving. Click **Show roof** to put the panels back.
3. Click **Full campus** to zoom out. Leave **SEN Building** and **Field edge** selected and click **Show path**.
4. Look for a yellow line and **217 map units**. The route goes from the door to the walkway, then turns through the hedge opening. The buildings flatten to make the walk easier to see. The field edge is a demonstration point only.
5. Try a different building or destination. The **Walkways** button shows all modeled paths. Turn off both the route and walkways to restore the tall buildings. Use **Fit** if you get lost while dragging or zooming. On a phone, zoom in to see additional labels.

## Run the Python version in your project

The project ZIP stands on its own alongside your Milestone 1 project. You can skip the earlier campus ZIP. There is no need to uninstall it if you already unpacked it. These ten files use new names.

1. Put the project ZIP in the same folder as `requirements.txt`.
2. In VS Code, open that folder and select **Terminal → New Terminal**. Use PowerShell.
3. Run this line once. Pause if a file already exists, so you can check your local changes.

```powershell
Expand-Archive -LiteralPath ".\EvacuAI-Solar-Walk.zip" -DestinationPath "."
```

4. Once the prompt returns, run the next line.

```powershell
.\.venv\Scripts\python.exe -m backend.umt_preview
```

5. Leave the terminal open and visit [the new preview](http://127.0.0.1:8011/) on your laptop. The earlier demos use ports 8000 and 8010. Stop the new server with **Ctrl+C** in its terminal.

This version reuses FastAPI, NetworkX, Uvicorn and PixiJS 8 from Milestone 1. It needs no Vite build. If you see a missing module error, confirm that you are in the main project folder and using its Python environment.

## What the six photos contributed

| Photo in upload order | Visible reference | Model detail |
| --- | --- | --- |
| 1 | Solar shade, trimmed shrubs and a striped curb | Planting and curb colours along the shaded walk |
| 2 | Blue V-shaped braces, steps, an arrow on a partially cropped library sign | Canopy frame, steps and an illustrative library sign |
| 3 | Brick paving and a break in the border facing the field | A walk through the opening to the edge of the field |
| 4 | Pale dome and an entrance with a contrasting arch | A decorative arch and dome on the model's long block |
| 5 | A broad, dry playing field | Brown and green grass with patches of wear |
| 6 | A long bank of panels, field and distant buildings | A long solar roof bordering one side of the playing field |

The building by the pale dome is unidentified. Its placement, the sign, the entrances and the canopy dimensions are artistic choices. The photos informed the drawing. The files contain no photo data or recognizable people from the pictures.

## How the pieces fit together

- `data/umt-campus.json` stores the model's geometry, including the new opening.
- `backend/umt_map.py` connects doors, turns and destinations to create a network. NetworkX uses Dijkstra's algorithm to find the shortest total distance. There are ten starting buildings and seven destinations. No queues, student movement or hazards are modeled yet.
- `backend/umt_preview.py` runs the local server and provides map data and routes.
- `frontend/umt/index.html` and `frontend/umt/style.css` define the page and controls.
- `frontend/umt/art.js` draws the buildings, solar roof, planting and field.
- `frontend/umt/map.js` controls zoom, labels and the highlighted path. The server version uses PixiJS. The offline version uses the browser's 2D canvas.
- `tests/test_umt_map.py` runs six checks including all 70 paths.
- `backend/umt_export.py` generates a standalone HTML file with a copy of the map and all 70 calculated paths. Regenerate it after changing the project. It does not update automatically.
- `docs/UMT-MAP.md` is this beginner's guide.

## Check the result

In a second PowerShell terminal in the project folder, run the following command.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_umt_map.py" -v
```

Look for **Ran 6 tests** and **OK**. The sample walk measures 42 units from the door, 118 along the covered path and 57 to the field. The sum is 217.

To make your own offline copy later, move any previous exported HTML file out of the project folder first. The export command refuses to overwrite it.

```powershell
.\.venv\Scripts\python.exe -m backend.umt_export
```

Keep downloaded archives and generated copies separate from source files when you commit. This preview and guide were prepared with AI assistance. Review the model and document the assistance according to your course requirements.
