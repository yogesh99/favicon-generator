from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image
import io
from pathlib import Path
import zipfile
import uuid

# BASE DIRECTORIES
BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# VALID IMAGE TYPES
ALLOWED = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}

# ICO SIZES
SIZES = [
    (16, 16),
    (32, 32),
    (48, 48),
    (64, 64),
    (128, 128),
    (256, 256)
]

# FASTAPI APP
app = FastAPI(title="Favicon Generator")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# STATIC FILES (CSS)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


# HOME ROUTE → Load HTML page
@app.get("/", response_class=HTMLResponse)
async def index():
    html_path = BASE_DIR / "templates" / "index.html"
    return HTMLResponse(html_path.read_text(encoding="utf-8"))


# GENERATE ICONS
@app.post("/generate")
async def generate(file: UploadFile = File(...)):
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED:
        return {"error": "Unsupported file type"}

    contents = await file.read()

    try:
        img = Image.open(io.BytesIO(contents)).convert("RGBA")
    except:
        return {"error": "Could not process image"}

    uid = uuid.uuid4().hex
    zip_path = OUTPUT_DIR / f"icons_{uid}.zip"
    preview_folder = OUTPUT_DIR / f"preview_{uid}"
    preview_folder.mkdir(exist_ok=True)

    ico_files = []
    preview_urls = []

    for w, h in SIZES:

        resized = img.resize((w, h), Image.LANCZOS)

        # SAVE ICO
        ico_file = OUTPUT_DIR / f"favicon_{w}x{h}.ico"
        resized.save(ico_file, format="ICO", sizes=[(w, h)])
        ico_files.append(ico_file)

        # SAVE PNG PREVIEW
        preview_png = preview_folder / f"preview_{w}x{h}.png"
        resized.save(preview_png, format="PNG")
        preview_urls.append(f"/preview/{uid}/{preview_png.name}")

    # ZIP ALL ICO FILES
    with zipfile.ZipFile(zip_path, "w") as zf:
        for ico in ico_files:
            zf.write(ico, arcname=ico.name)

    return {
        "zip_url": f"/download/{zip_path.name}",
        "previews": preview_urls
    }


@app.get("/preview/{uid}/{filename}")
async def preview(uid: str, filename: str):
    file_path = OUTPUT_DIR / f"preview_{uid}" / filename
    return FileResponse(file_path)


@app.get("/download/{filename}")
async def download_file(filename: str):
    file_path = OUTPUT_DIR / filename
    return FileResponse(file_path, filename=filename)
