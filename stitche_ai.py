import os
import json
import base64
import requests

from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
CHAT_MODEL = "gpt-4o-mini"
IMAGE_MODEL = "gpt-image-1"

HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>STITCHÉ AI | Your Personal Fashion Designer</title>
<style>
:root {
    --navy:#071B35;
    --dark:#051329;
    --gold:#FFC928;
    --cream:#FFFDF7;
    --soft:#F8F3E7;
    --text:#26364A;
}
*{box-sizing:border-box}
body{
    margin:0;
    font-family:Arial,sans-serif;
    background:var(--cream);
    color:var(--text);
}
header{
    background:var(--navy);
    color:white;
    padding:22px 7%;
    display:flex;
    justify-content:space-between;
    align-items:center;
}
.logo{
    font-size:25px;
    font-weight:bold;
    letter-spacing:2px;
}
.logo span{color:var(--gold)}
header small{color:#e8dfc8}
.hero{
    text-align:center;
    padding:38px 15px 25px;
}
.hero h1{
    color:var(--navy);
    font-family:Georgia,serif;
    font-size:38px;
    margin-bottom:8px;
}
.hero p{color:#718096}
.container{
    width:min(1200px,94%);
    margin:auto;
    display:grid;
    grid-template-columns:1fr 1fr;
    gap:25px;
    padding-bottom:45px;
}
.panel{
    background:white;
    border:1px solid #eee7d8;
    border-radius:18px;
    padding:24px;
    box-shadow:0 8px 30px #071b350c;
}
h2{color:var(--navy);margin-top:0}
label{
    display:block;
    font-size:13px;
    font-weight:bold;
    margin:15px 0 7px;
}
input,select,textarea{
    width:100%;
    padding:12px;
    border:1px solid #ddd8cb;
    border-radius:9px;
    font-size:14px;
    background:#fffefa;
}
textarea{resize:vertical;min-height:95px}
button{
    border:0;
    border-radius:9px;
    padding:13px 18px;
    cursor:pointer;
    font-weight:bold;
    background:var(--gold);
    color:var(--navy);
}
button:hover{filter:brightness(.96)}
.primary{width:100%;margin-top:18px}
.chat{
    background:#faf8f1;
    border-radius:12px;
    padding:14px;
    height:190px;
    overflow-y:auto;
    font-size:14px;
    line-height:1.6;
    margin-bottom:12px;
}
.message{margin-bottom:10px}
.message b{color:var(--navy)}
.image-area{
    background:#faf8f1;
    min-height:390px;
    border-radius:14px;
    display:flex;
    align-items:center;
    justify-content:center;
    overflow:hidden;
    text-align:center;
    color:#89919c;
    padding:15px;
}
.image-area img{
    width:100%;
    max-height:600px;
    object-fit:contain;
    border-radius:10px;
}
#description{
    line-height:1.6;
    font-size:14px;
    margin-top:16px;
}
.status{
    font-size:13px;
    color:#7a6b45;
    margin-top:10px;
}
@media(max-width:800px){
    .container{grid-template-columns:1fr}
    .hero h1{font-size:30px}
}
</style>
</head>
<body>

<header>
    <div class="logo">STITCHÉ <span>AI</span></div>
    <small>YOUR PERSONAL AI FASHION DESIGNER</small>
</header>

<section class="hero">
    <h1>Imagine It. Design It. Wear It.</h1>
    <p>Create personalised fashion designs with the power of AI.</p>
</section>

<main class="container">

<section class="panel">
    <h2>Create Your Outfit</h2>

    <label>Describe your dream outfit</label>
    <textarea id="prompt" placeholder="Example: Design a pastel pink Anarkali with a sweetheart neckline, georgette fabric and floral embroidery..."></textarea>

    <label>Garment</label>
    <select id="garment">
        <option>Anarkali</option>
        <option>Kurti</option>
        <option>Saree Blouse</option>
        <option>Lehenga</option>
        <option>Gown</option>
        <option>Co-ord Set</option>
        <option>Dress</option>
    </select>

    <label>Colour</label>
    <select id="colour">
        <option>Pastel Pink</option>
        <option>Lavender</option>
        <option>Ivory</option>
        <option>Royal Blue</option>
        <option>Emerald Green</option>
        <option>Wine</option>
        <option>Peach</option>
        <option>Black</option>
        <option>Custom / From description</option>
    </select>

    <label>Fabric</label>
    <select id="fabric">
        <option>Georgette</option>
        <option>Silk</option>
        <option>Cotton</option>
        <option>Chanderi</option>
        <option>Rayon</option>
        <option>Crepe</option>
        <option>Satin</option>
        <option>Custom / From description</option>
    </select>

    <label>Neckline</label>
    <select id="neckline">
        <option>Sweetheart</option>
        <option>Round</option>
        <option>V-neck</option>
        <option>Square</option>
        <option>Boat Neck</option>
        <option>High Neck</option>
        <option>Custom / From description</option>
    </select>

    <label>Sleeves</label>
    <select id="sleeves">
        <option>Elbow Sleeves</option>
        <option>Full Sleeves</option>
        <option>Short Sleeves</option>
        <option>Sleeveless</option>
        <option>Puff Sleeves</option>
        <option>Custom / From description</option>
    </select>

    <label>Additional details</label>
    <input id="details" placeholder="Embroidery, print, flare, border details...">

    <button class="primary" onclick="generateDesign()">✦ Generate My Outfit</button>

    <p class="status" id="status"></p>
</section>

<section class="panel">
    <h2>Your AI Design Studio</h2>

    <div class="image-area" id="imageArea">
        Your generated outfit will appear here ✨
    </div>

    <div id="description"></div>

    <h2 style="margin-top:25px">Chat with STITCHÉ AI</h2>
    <div class="chat" id="chat">
        <div class="message"><b>STITCHÉ AI:</b> Hello! Tell me what outfit you dream of creating. Let's design something beautiful!</div>
    </div>

    <input id="editPrompt" placeholder="Example: Change the colour to lavender...">
    <button class="primary" onclick="editDesign()">✦ Edit My Design</button>
</section>

</main>

<script>
let currentDesign = "";
let conversation = [];

function addMessage(role, message) {
    const chat = document.getElementById("chat");
    const div = document.createElement("div");
    div.className = "message";

    const label = document.createElement("b");
    label.textContent = role + ": ";

    div.appendChild(label);
    div.appendChild(document.createTextNode(message));
    chat.appendChild(div);
    chat.scrollTop = chat.scrollHeight;
}

function getControls() {
    return {
        garment: document.getElementById("garment").value,
        colour: document.getElementById("colour").value,
        fabric: document.getElementById("fabric").value,
        neckline: document.getElementById("neckline").value,
        sleeves: document.getElementById("sleeves").value,
        details: document.getElementById("details").value
    };
}

async function generateDesign() {
    const prompt = document.getElementById("prompt").value.trim();

    if (!prompt) {
        alert("Please describe your dream outfit first!");
        return;
    }

    currentDesign = prompt;
    conversation = [];

    await sendDesignRequest(prompt, getControls());
}

async function editDesign() {
    const edit = document.getElementById("editPrompt").value.trim();

    if (!edit) {
        alert("Enter what you want to change!");
        return;
    }

    if (!currentDesign) {
        alert("Generate an outfit first!");
        return;
    }

    currentDesign += ". Requested change: " + edit;
    document.getElementById("editPrompt").value = "";

    conversation.push({role:"user", content:edit});
    addMessage("YOU", edit);

    await sendDesignRequest(currentDesign, getControls());
}

async function sendDesignRequest(prompt, controls) {
    const status = document.getElementById("status");
    const imageArea = document.getElementById("imageArea");

    status.textContent = "STITCHÉ AI is creating your design... This may take a little time.";
    imageArea.textContent = "✨ Your outfit is being designed...";

    try {
        const response = await fetch("/api/design", {
            method:"POST",
            headers:{"Content-Type":"application/json"},
            body:JSON.stringify({
                prompt:prompt,
                controls:controls,
                conversation:conversation
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Something went wrong.");
        }

        currentDesign = data.design.prompt;
        conversation.push({
            role:"assistant",
            content:data.design.description
        });

        const img = document.createElement("img");
        img.src = data.image;
        img.alt = "AI generated outfit design";

        imageArea.replaceChildren(img);

        document.getElementById("description").textContent =
            data.design.description;

        addMessage("STITCHÉ AI", data.design.description);
        status.textContent = "Your outfit design is ready! ✨";

    } catch(error) {
        status.textContent = "Error: " + error.message;
        imageArea.textContent = "Design generation failed. Please try again.";
    }
}
</script>

</body>
</html>
"""


def openai_chat(prompt, controls, conversation):
    system_prompt = """
You are STITCHÉ AI, a professional Indian fashion designer and stylist.

Analyse the customer's outfit requirements and create a detailed fashion design.

Return ONLY valid JSON with these fields:
{
 "description": "Detailed and helpful outfit description",
 "prompt": "A complete detailed visual prompt for generating the outfit image",
 "garment": "Garment type",
 "colour": "Colour",
 "fabric": "Fabric",
 "neckline": "Neckline",
 "sleeves": "Sleeve design",
 "embellishments": "Design details"
}

Respect the customer's instructions and manual selections.
Create realistic, elegant, wearable fashion designs.
The image prompt should request a full-length fashion product photograph
with the complete outfit clearly visible, a neutral studio background,
realistic fabric texture, professional fashion photography and no text.
"""

    messages = [
        {"role":"system", "content":system_prompt},
        {
            "role":"user",
            "content":json.dumps({
                "outfit_request":prompt,
                "manual_controls":controls
            })
        }
    ]

    for item in conversation[-6:]:
        if item.get("role") in ("user", "assistant"):
            messages.append(item)

    response = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={
            "Authorization":f"Bearer {OPENAI_API_KEY}",
            "Content-Type":"application/json"
        },
        json={
            "model":CHAT_MODEL,
            "messages":messages,
            "temperature":0.7,
            "response_format":{"type":"json_object"}
        },
        timeout=90
    )

    if not response.ok:
        raise RuntimeError("AI design analysis failed: " + response.text[:700])

    content = response.json()["choices"][0]["message"]["content"]
    return json.loads(content)


def generate_image(image_prompt):
    response = requests.post(
        "https://api.openai.com/v1/images/generations",
        headers={
            "Authorization":f"Bearer {OPENAI_API_KEY}",
            "Content-Type":"application/json"
        },
        json={
            "model":IMAGE_MODEL,
            "prompt":image_prompt,
            "size":"1024x1024",
            "quality":"medium"
        },
        timeout=180
    )

    if not response.ok:
        raise RuntimeError("Image generation failed: " + response.text[:700])

    result = response.json()
    image_data = result["data"][0].get("b64_json")

    if not image_data:
        raise RuntimeError("The image provider did not return image data.")

    return "data:image/png;base64," + image_data


@app.route("/")
def home():
    return render_template_string(HTML)


@app.route("/api/design", methods=["POST"])
def create_design():
    if not OPENAI_API_KEY:
        return jsonify({
            "error":"OPENAI_API_KEY is missing. Set your API key in Terminal."
        }), 500

    try:
        body = request.get_json(force=True)

        prompt = str(body.get("prompt", "")).strip()
        controls = body.get("controls", {})
        conversation = body.get("conversation", [])

        if not prompt:
            return jsonify({"error":"Please describe an outfit."}), 400

        if not isinstance(controls, dict) or not isinstance(conversation, list):
            return jsonify({"error":"Invalid design information."}), 400

        design = openai_chat(prompt, controls, conversation)

        image = generate_image(design["prompt"])

        return jsonify({
            "success":True,
            "design":design,
            "image":image
        })

    except requests.Timeout:
        return jsonify({"error":"The AI service took too long. Please retry."}), 504

    except Exception as error:
        app.logger.exception("STITCHÉ AI error")
        return jsonify({"error":str(error)}), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5055, debug=False)
