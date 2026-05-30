import os
import json
import time
import base64
import uuid
from pathlib import Path
from flask import Flask, render_template, request, jsonify, Response, send_from_directory
from PIL import Image
import requests
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = Path("uploads")
app.config["OUTPUT_FOLDER"] = Path("outputs")
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50MB

OPENCODE_API_KEY = os.getenv("OPENCODE_API_KEY", "")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")

OPENCODE_BASE = "https://opencode.ai/zen/go/v1"
OPENROUTER_BASE = "https://openrouter.ai/api/v1"

STYLE_PRESETS = {
    "rubber-hose": {
        "name": "Rubber Hose (1930s)",
        "enhance": (
            "Analyze this image and create a detailed prompt for generating a Rubber Hose animation style version. "
            "Rubber Hose style features: bendy limbless characters with noodle-like arms and legs, pie-cut eyes, "
            "white gloves, button noses, vintage cel shading, thick outlines, muted pastel or sepia tones, "
            "1930s Fleischer Studios / early Disney aesthetic, bouncy exaggerated squash-and-stretch motion. "
            "Describe the scene, characters, poses, and background in detail. Output ONLY the generation prompt."
        ),
        "video": (
            "Analyze this Rubber Hose style reference image and create a video generation prompt. "
            "Describe motion: bouncy walk cycles, exaggerated arm waves, squash-and-stretch physics, "
            "wobbly movements. Include camera work: slight zoom, pan across the scene. "
            "Describe timing: rhythmic bouncing, syncopated motion. "
            "Output ONLY the video generation prompt, no explanation."
        ),
    },
    "american-comic": {
        "name": "American Comic",
        "enhance": (
            "Analyze this image and create a detailed prompt for generating an American Comic book style version. "
            "Features: bold ink outlines, Ben-Day dots, dramatic shading with hatching, vivid primary colors, "
            "dynamic action poses, speech bubbles, panel composition, Jack Kirby / Jim Lee energy. "
            "Muscular proportions, dramatic foreshortening, power poses. "
            "Describe the scene, characters, action, and composition in detail. Output ONLY the generation prompt."
        ),
        "video": (
            "Analyze this American Comic style reference image and create a video generation prompt. "
            "Describe motion: heroic power poses, dramatic entrances, impact frames, speed lines, "
            "comic panel transitions. Include camera: dramatic low angles, zoom into faces for expressions, "
            "whip pans during action. Describe timing: quick cuts, dramatic pauses, impact moments. "
            "Output ONLY the video generation prompt, no explanation."
        ),
    },
    "japanese-manga": {
        "name": "Japanese Manga",
        "enhance": (
            "Analyze this image and create a detailed prompt for generating a Japanese Manga style version. "
            "Features: expressive large eyes, sharp chin lines, screentones (dot patterns for shading), "
            "speed lines, sweat drops, exaggerated expressions, chibi reactions, dynamic panel layouts, "
            "shounen/seinen aesthetic. Black and white with occasional spot color. "
            "Describe the scene, characters, expressions, and composition in detail. Output ONLY the generation prompt."
        ),
        "video": (
            "Analyze this Japanese Manga style reference image and create a video generation prompt. "
            "Describe motion: dramatic hair and clothing flutter, speed line backgrounds during action, "
            "exaggerated emotional reactions, dramatic zooms. Include camera: panning across manga panels, "
            "dutch angles, extreme close-ups on eyes. Describe timing: pause-then-burst action rhythm. "
            "Output ONLY the video generation prompt, no explanation."
        ),
    },
    "anime": {
        "name": "Anime (Cel-Shaded)",
        "enhance": (
            "Analyze this image and create a detailed prompt for generating a Japanese Anime style version. "
            "Features: cel-shaded coloring, clean line art, detailed hair with individual strands, "
            "large expressive eyes with light reflections, soft gradients, Ghibli-esque backgrounds, "
            "sakura petals or atmospheric particles, warm or cool color grading. "
            "Describe the scene, characters, lighting, and mood in detail. Output ONLY the generation prompt."
        ),
        "video": (
            "Analyze this Anime style reference image and create a video generation prompt. "
            "Describe motion: gentle hair sway, floating petals or particles, smooth camera dollies, "
            "parallax scrolling backgrounds, emotional gestures. Include camera: slow push-ins, "
            "landscape establishing shots, rack focus between foreground and background. "
            "Describe timing: contemplative pacing with sudden dynamic bursts. "
            "Output ONLY the video generation prompt, no explanation."
        ),
    },
    "pixel-art": {
        "name": "Pixel Art (8-bit/16-bit)",
        "enhance": (
            "Analyze this image and create a detailed prompt for generating a Pixel Art style version. "
            "Features: limited color palette, visible pixel grid, 8-bit or 16-bit aesthetic, "
            "sprite-like characters, dithering for shading, scanline effects, retro game UI elements, "
            "NES/SNES/Sega Genesis look. Clean pixel edges, no anti-aliasing. "
            "Describe the scene, characters, and environment in pixel art terms. Output ONLY the generation prompt."
        ),
        "video": (
            "Analyze this Pixel Art style reference image and create a video generation prompt. "
            "Describe motion: frame-by-frame sprite animation, 12fps or 24fps retro feel, "
            "scrolling backgrounds (parallax layers), blinking cursor effects, screen shake. "
            "Include camera: horizontal/vertical scrolling, fixed camera with animated scene. "
            "Describe timing: chunky step-like motion, retro game feel. "
            "Output ONLY the video generation prompt, no explanation."
        ),
    },
    "claymation": {
        "name": "Claymation (Stop-Motion)",
        "enhance": (
            "Analyze this image and create a detailed prompt for generating a Claymation style version. "
            "Features: clay/plasticine texture, visible fingerprint marks, stop-motion look, "
            "rounded soft forms, miniature sets, warm studio lighting, slight motion blur, "
            "Aardman / Laika aesthetic. Characters with expressive clay faces. "
            "Describe the scene, characters, textures, and lighting in detail. Output ONLY the generation prompt."
        ),
        "video": (
            "Analyze this Claymation style reference image and create a video generation prompt. "
            "Describe motion: stop-motion frame-by-frame movement, slight wobble, clay deformation, "
            "squash and stretch with material texture. Include camera: miniature camera moves, "
            "tilt-shift depth of field, gentle rack focus. Describe timing: 12fps stop-motion rhythm, "
            "slight jerkiness that adds charm. Output ONLY the video generation prompt, no explanation."
        ),
    },
    "watercolor": {
        "name": "Watercolor",
        "enhance": (
            "Analyze this image and create a detailed prompt for generating a Watercolor painting style version. "
            "Features: soft washes of color, visible brush strokes, paint bleeding and pooling, "
            "wet-on-wet blending, white paper showing through, splatter effects, "
            "impressionistic loose forms, warm natural tones. "
            "Describe the scene, color palette, and brushwork in detail. Output ONLY the generation prompt."
        ),
        "video": (
            "Analyze this Watercolor style reference image and create a video generation prompt. "
            "Describe motion: paint flowing and spreading on paper, colors bleeding into each other, "
            "brush strokes appearing in real-time, ink diffusion effects. Include camera: slow zoom "
            "into the painting, gentle pan across the scene. Describe timing: meditative, flowing pace. "
            "Output ONLY the video generation prompt, no explanation."
        ),
    },
    "cyberpunk-neon": {
        "name": "Cyberpunk Neon",
        "enhance": (
            "Analyze this image and create a detailed prompt for generating a Cyberpunk Neon style version. "
            "Features: neon glow effects, holographic overlays, dark rainy streets, chrome and metal textures, "
            "futuristic cityscape, LED lighting, glitch effects, augmented reality HUD elements, "
            "Blade Runner / Ghost in the Shell aesthetic. High contrast, cyan/magenta/orange palette. "
            "Describe the scene, lighting, technology, and atmosphere in detail. Output ONLY the generation prompt."
        ),
        "video": (
            "Analyze this Cyberpunk Neon style reference image and create a video generation prompt. "
            "Describe motion: neon signs flickering, rain falling, holographic ads animating, "
            "steam rising from vents, flying vehicles passing. Include camera: slow tracking shots "
            "through neon-lit streets, dramatic reveals, lens flares from light sources. "
            "Describe timing: atmospheric slow burn with sudden action bursts. "
            "Output ONLY the video generation prompt, no explanation."
        ),
    },
}


def image_to_base64(filepath: str) -> str:
    with open(filepath, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def get_mime_type(filepath: str) -> str:
    ext = Path(filepath).suffix.lower()
    return {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp", "gif": "image/gif"}.get(
        ext.lstrip("."), "image/png"
    )


def call_opencode_chat(messages: list, model: str = "mimo-v2-omni") -> str:
    headers = {
        "Authorization": f"Bearer {OPENCODE_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {"model": model, "messages": messages, "max_tokens": 2000}
    resp = requests.post(f"{OPENCODE_BASE}/chat/completions", headers=headers, json=payload, timeout=120)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]


def call_openrouter_chat(messages: list, model: str = "openai/gpt-5-image", aspect_ratio: str = "1:1") -> dict:
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:5000",
        "X-Title": "Animation Pipeline",
    }
    payload = {
        "model": model,
        "messages": messages,
        "modalities": ["image", "text"],
        "max_tokens": 4000,
        "image_config": {"aspect_ratio": aspect_ratio},
    }
    resp = requests.post(f"{OPENROUTER_BASE}/chat/completions", headers=headers, json=payload, timeout=180)
    if not resp.ok:
        try:
            err = resp.json()
            msg = err.get("error", {}).get("message", "") or err.get("message", "") or resp.text
        except Exception:
            msg = resp.text
        raise RuntimeError(f"OpenRouter {resp.status_code}: {msg}")
    return resp.json()


def submit_video_job(prompt: str, ref_image_b64: str, duration: int, resolution: str, aspect_ratio: str, model: str = "google/veo-3.1-fast") -> dict:
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:5000",
        "X-Title": "Animation Pipeline",
    }
    payload = {
        "model": model,
        "prompt": prompt,
        "duration": duration,
        "resolution": resolution,
        "aspect_ratio": aspect_ratio,
        "generate_audio": True,
        "input_references": [
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{ref_image_b64}"}}
        ],
    }
    resp = requests.post(f"{OPENROUTER_BASE}/videos", headers=headers, json=payload, timeout=60)
    if not resp.ok:
        try:
            err = resp.json()
            msg = err.get("error", {}).get("message", "") or err.get("message", "") or resp.text
        except Exception:
            msg = resp.text
        raise RuntimeError(f"OpenRouter video {resp.status_code}: {msg}")
    return resp.json()


def poll_video_job(job_id: str) -> dict:
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
    }
    for _ in range(120):
        resp = requests.get(f"{OPENROUTER_BASE}/videos/{job_id}", headers=headers, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        if data.get("status") in ("completed", "failed", "cancelled", "expired"):
            return data
        time.sleep(5)
    return {"status": "timeout", "error": "Video generation timed out after 10 minutes"}


def download_video(job_id: str, output_path: str) -> str:
    headers = {"Authorization": f"Bearer {OPENROUTER_API_KEY}"}
    resp = requests.get(f"{OPENROUTER_BASE}/videos/{job_id}/content?index=0", headers=headers, timeout=120, stream=True)
    resp.raise_for_status()
    with open(output_path, "wb") as f:
        for chunk in resp.iter_content(chunk_size=8192):
            f.write(chunk)
    return output_path


RUNS = {}


def make_run(filename: str) -> dict:
    run_id = uuid.uuid4().hex
    run = {
        "id": run_id,
        "created_at": time.time(),
        "source": {"filename": filename},
        "artifacts": {},
        "config": {},
        "status": "source",
    }
    RUNS[run_id] = run
    return run


def get_run(run_id: str) -> dict | None:
    return RUNS.get(run_id)


def update_run_artifact(run_id: str | None, key: str, value):
    if not run_id:
        return
    run = get_run(run_id)
    if run:
        run["artifacts"][key] = value
        run["updated_at"] = time.time()


def update_run_config(run_id: str | None, config: dict):
    if not run_id:
        return
    run = get_run(run_id)
    if run:
        run["config"].update(config or {})
        run["updated_at"] = time.time()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/uploads/<path:filename>")
def serve_upload(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


@app.route("/outputs/<path:filename>")
def serve_output(filename):
    return send_from_directory(app.config["OUTPUT_FOLDER"], filename)


@app.route("/api/upload", methods=["POST"])
def upload_image():
    if "image" not in request.files:
        return jsonify({"error": "No image provided"}), 400
    file = request.files["image"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    ext = Path(file.filename).suffix.lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
        return jsonify({"error": "Unsupported file format"}), 400

    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = Path(app.config["UPLOAD_FOLDER"]) / filename
    file.save(str(filepath))

    img = Image.open(filepath)
    width, height = img.size

    run = make_run(filename)

    return jsonify({
        "run_id": run["id"],
        "filename": filename,
        "url": f"/uploads/{filename}",
        "width": width,
        "height": height,
        "size": os.path.getsize(str(filepath)),
    })


@app.route("/api/run/<run_id>", methods=["GET"])
def get_pipeline_run(run_id):
    run = get_run(run_id)
    if not run:
        return jsonify({"error": "Run not found"}), 404
    return jsonify(run)


@app.route("/api/analyze-source", methods=["POST"])
def analyze_source():
    data = request.json
    run_id = data.get("run_id")
    image_path = Path(app.config["UPLOAD_FOLDER"]) / data["filename"]
    user_prompt = data.get("user_prompt", "")
    prompt_model = data.get("model", "mimo-v2-omni")

    if not image_path.exists():
        return jsonify({"error": "Image not found"}), 404

    img_b64 = image_to_base64(str(image_path))
    mime = get_mime_type(str(image_path))

    system_msg = (
        "Analyze the source image for an animation pipeline. Return a compact but useful source brief with these sections: "
        "Subject identity anchors, scene and composition, colors and lighting, background and props, constraints to preserve, "
        "and animation opportunities. Do not invent facts outside the image. Output markdown with short headings."
    )
    if user_prompt:
        system_msg += f"\n\nUser creative intent: {user_prompt}"

    messages = [
        {"role": "system", "content": system_msg},
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "Create the source analysis brief for this image."},
                {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{img_b64}"}},
            ],
        },
    ]

    try:
        result = call_opencode_chat(messages, model=prompt_model)
        update_run_artifact(run_id, "source_analysis", result)
        update_run_config(run_id, {"user_prompt": user_prompt, "prompt_model": prompt_model})
        return jsonify({"analysis": result, "run_id": run_id})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/enhance-prompt", methods=["POST"])
def enhance_prompt():
    data = request.json
    run_id = data.get("run_id")
    image_path = Path(app.config["UPLOAD_FOLDER"]) / data["filename"]
    style_key = data["style"]
    user_prompt = data.get("user_prompt", "")
    prompt_model = data.get("model", "mimo-v2-omni")
    source_analysis = data.get("source_analysis", "")

    if not image_path.exists():
        return jsonify({"error": "Image not found"}), 404

    style = STYLE_PRESETS.get(style_key)
    if not style:
        return jsonify({"error": "Unknown style"}), 400

    img_b64 = image_to_base64(str(image_path))
    mime = get_mime_type(str(image_path))

    system_msg = (
        style["enhance"]
        + "\n\nUse the source analysis and user intent as continuity constraints. Preserve identity anchors and composition unless the user asks otherwise."
    )
    if user_prompt:
        system_msg += f"\n\nAdditional context from user: {user_prompt}"
    if source_analysis:
        system_msg += f"\n\nSource analysis to preserve:\n{source_analysis}"

    messages = [
        {"role": "system", "content": system_msg},
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "Analyze this image and generate the style-specific prompt."},
                {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{img_b64}"}},
            ],
        },
    ]

    try:
        result = call_opencode_chat(messages, model=prompt_model)
        update_run_artifact(run_id, "style_prompt", result)
        update_run_config(run_id, {"style": style_key, "prompt_model": prompt_model})
        return jsonify({"prompt": result, "style": style_key, "style_name": style["name"]})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/generate-image", methods=["POST"])
def generate_image():
    data = request.json
    run_id = data.get("run_id")
    prompt = data["prompt"]
    model = data.get("model", "openai/gpt-5-image")
    aspect_ratio = data.get("aspect_ratio", "1:1")

    messages = [
        {
            "role": "user",
            "content": prompt,
        }
    ]

    try:
        result = call_openrouter_chat(messages, model=model, aspect_ratio=aspect_ratio)

        content = result.get("choices", [{}])[0].get("message", {})
        images = content.get("images", [])

        if not images:
            return jsonify({"error": "No image generated", "raw": result}), 500

        img_data = images[0].get("image_url", {}).get("url", "")
        if not img_data:
            return jsonify({"error": "Empty image data", "raw": result}), 500

        if img_data.startswith("data:"):
            header, b64 = img_data.split(",", 1)
            ext = "png" if "png" in header else "jpg"
        else:
            b64 = img_data
            ext = "png"

        filename = f"ref_{uuid.uuid4().hex}.{ext}"
        output_path = Path(app.config["OUTPUT_FOLDER"]) / filename
        with open(output_path, "wb") as f:
            f.write(base64.b64decode(b64))

        text_content = content.get("content", "")

        update_run_artifact(run_id, "reference_image", {"filename": filename, "url": f"/outputs/{filename}", "model": model})
        update_run_config(run_id, {"image_model": model, "image_aspect_ratio": aspect_ratio})

        return jsonify({
            "filename": filename,
            "url": f"/outputs/{filename}",
            "text": text_content,
            "model": model,
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/generate-video-prompt", methods=["POST"])
def generate_video_prompt():
    data = request.json
    run_id = data.get("run_id")
    ref_image_filename = data["ref_image_filename"]
    style_key = data["style"]
    user_prompt = data.get("user_prompt", "")
    source_analysis = data.get("source_analysis", "")
    enhanced_prompt = data.get("enhanced_prompt", "")
    duration = data.get("duration", 8)
    resolution = data.get("resolution", "1080p")
    aspect_ratio = data.get("aspect_ratio", "16:9")
    video_model = data.get("video_model", "google/veo-3.1-fast")
    prompt_model = data.get("model", "mimo-v2-omni")

    ref_path = Path(app.config["OUTPUT_FOLDER"]) / ref_image_filename
    if not ref_path.exists():
        return jsonify({"error": "Reference image not found"}), 404

    style = STYLE_PRESETS.get(style_key)
    if not style:
        return jsonify({"error": "Unknown style"}), 400

    img_b64 = image_to_base64(str(ref_path))
    mime = get_mime_type(str(ref_path))

    system_msg = (
        style["video"]
        + "\n\nBuild a motion plan for the accepted reference image using all accepted upstream artifacts. "
        "Return only a production-ready video prompt, but organize it with concise markdown sections: "
        "Continuity, Subject motion, Camera, Environment motion, Timing, and Avoid. "
        "The plan must fit the requested duration, aspect ratio, resolution, and video model."
    )

    context = (
        f"User intent: {user_prompt or 'None'}\n\n"
        f"Source analysis:\n{source_analysis or 'Not provided'}\n\n"
        f"Accepted style prompt:\n{enhanced_prompt or 'Not provided'}\n\n"
        f"Video settings: duration={duration}s, resolution={resolution}, aspect_ratio={aspect_ratio}, model={video_model}"
    )

    messages = [
        {"role": "system", "content": system_msg},
        {
            "role": "user",
            "content": [
                {"type": "text", "text": f"Create the final motion plan from this context and reference image.\n\n{context}"},
                {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{img_b64}"}},
            ],
        },
    ]

    try:
        result = call_opencode_chat(messages, model=prompt_model)
        update_run_artifact(run_id, "motion_plan", result)
        update_run_config(run_id, {
            "duration": duration,
            "resolution": resolution,
            "video_aspect_ratio": aspect_ratio,
            "video_model": video_model,
            "prompt_model": prompt_model,
        })
        return jsonify({"video_prompt": result, "style": style_key})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/generate-video", methods=["POST"])
def generate_video():
    data = request.json
    run_id = data.get("run_id")
    video_prompt = data["video_prompt"]
    ref_image_filename = data["ref_image_filename"]
    duration = data.get("duration", 8)
    resolution = data.get("resolution", "1080p")
    aspect_ratio = data.get("aspect_ratio", "16:9")
    model = data.get("model", "google/veo-3.1-fast")

    ref_path = Path(app.config["OUTPUT_FOLDER"]) / ref_image_filename
    if not ref_path.exists():
        return jsonify({"error": "Reference image not found"}), 404

    ref_b64 = image_to_base64(str(ref_path))

    try:
        job = submit_video_job(video_prompt, ref_b64, duration, resolution, aspect_ratio, model=model)
        job_id = job.get("id")
        if not job_id:
            return jsonify({"error": "No job ID returned", "raw": job}), 500

        update_run_artifact(run_id, "video_job", {"job_id": job_id, "model": model})
        update_run_config(run_id, {
            "duration": duration,
            "resolution": resolution,
            "video_aspect_ratio": aspect_ratio,
            "video_model": model,
        })
        return jsonify({"job_id": job_id, "status": "submitted"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/video-status/<job_id>")
def video_status(job_id):
    try:
        result = poll_video_job(job_id)
        status = result.get("status", "unknown")

        if status == "completed":
            urls = result.get("unsigned_urls", [])
            if urls:
                video_filename = f"video_{uuid.uuid4().hex}.mp4"
                output_path = str(Path(app.config["OUTPUT_FOLDER"]) / video_filename)
                download_video(job_id, output_path)
                return jsonify({
                    "status": "completed",
                    "video_url": f"/outputs/{video_filename}",
                    "video_filename": video_filename,
                    "usage": result.get("usage", {}),
                })

        return jsonify({"status": status, "error": result.get("error", ""), "raw": result})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/video-stream/<job_id>")
def video_stream(job_id):
    def generate():
        headers = {"Authorization": f"Bearer {OPENROUTER_API_KEY}"}
        start = time.time()
        while time.time() - start < 600:
            try:
                resp = requests.get(f"{OPENROUTER_BASE}/videos/{job_id}", headers=headers, timeout=30)
                resp.raise_for_status()
                data = resp.json()
                status = data.get("status", "unknown")
                elapsed = int(time.time() - start)

                yield f"data: {json.dumps({'status': status, 'elapsed': elapsed})}\n\n"

                if status == "completed":
                    urls = data.get("unsigned_urls", [])
                    if urls:
                        video_filename = f"video_{uuid.uuid4().hex}.mp4"
                        output_path = str(Path(app.config["OUTPUT_FOLDER"]) / video_filename)
                        download_video(job_id, output_path)
                        yield f"data: {json.dumps({'status': 'downloaded', 'video_url': f'/outputs/{video_filename}', 'video_filename': video_filename})}\n\n"
                    return
                elif status in ("failed", "cancelled", "expired"):
                    yield f"data: {json.dumps({'status': status, 'error': data.get('error', 'Unknown error')})}\n\n"
                    return

                time.sleep(5)
            except Exception as e:
                yield f"data: {json.dumps({'status': 'error', 'error': str(e)})}\n\n"
                return

        yield f"data: {json.dumps({'status': 'timeout'})}\n\n"

    return Response(generate(), mimetype="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.route("/api/config", methods=["GET"])
def get_config():
    return jsonify({
        "styles": {k: v["name"] for k, v in STYLE_PRESETS.items()},
        "image_models": {
            "openai/gpt-5-image": "ChatGPT Image 2 (GPT-5)",
            "google/gemini-2.5-flash-image": "Nano Banana (Gemini 2.5 Flash) — Stable",
            "google/gemini-3.1-flash-image-preview": "Nano Banana 2 (Gemini 3.1 Flash) — Preview",
        },
        "video_models": {
            "google/veo-3.1-fast": "Veo 3.1 Fast",
            "google/veo-3.1": "Veo 3.1 (Full)",
            "google/veo-3.1-lite": "Veo 3.1 Lite",
            "openai/sora-2-pro": "Sora 2 Pro",
            "kwaivgi/kling-v3.0-pro": "Kling v3.0 Pro",
            "bytedance/seedance-2.0": "Seedance 2.0",
        },
        "prompt_models": {
            "mimo-v2-omni": "Mimo-V2-Omni",
            "mimo-v2.5-pro": "Mimo-V2.5-Pro",
        },
        "has_opencode_key": bool(OPENCODE_API_KEY),
        "has_openrouter_key": bool(OPENROUTER_API_KEY),
    })


@app.route("/api/settings", methods=["POST"])
def update_settings():
    global OPENCODE_API_KEY, OPENROUTER_API_KEY
    data = request.json
    if "opencode_key" in data:
        OPENCODE_API_KEY = data["opencode_key"]
    if "openrouter_key" in data:
        OPENROUTER_API_KEY = data["openrouter_key"]
    return jsonify({"ok": True, "has_opencode_key": bool(OPENCODE_API_KEY), "has_openrouter_key": bool(OPENROUTER_API_KEY)})


if __name__ == "__main__":
    app.config["UPLOAD_FOLDER"].mkdir(exist_ok=True)
    app.config["OUTPUT_FOLDER"].mkdir(exist_ok=True)
    print("\n  Animation Pipeline")
    print("  Open http://localhost:5000 in your browser\n")
    app.run(debug=True, port=5000, threaded=True)
