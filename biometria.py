from flask import Flask, render_template, request, jsonify
import face_recognition
import numpy as np
import os
import json
import cv2
import base64

app = Flask(__name__)

# Caminhos
USERS_FILE = "static/users.json"
SAVED_PATH = "static/saved"

# Carregar usuários e rostos conhecidos
def carregar_usuarios():
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    rostos = []
    nomes = []
    for user in data["users"]:
        img_path = os.path.join(SAVED_PATH, user["digital"])
        if os.path.exists(img_path):
            imagem = face_recognition.load_image_file(img_path)
            encoding = face_recognition.face_encodings(imagem)
            if encoding:
                rostos.append(encoding[0])
                nomes.append(user["nome"])
    return rostos, nomes

rostos_conhecidos, nomes_conhecidos = carregar_usuarios()

@app.route("/")
def index():
    return render_template("main.html")

@app.route("/autenticar")
def autenticar():
    return render_template("autenticar.html")

@app.route("/verificar_rosto", methods=["POST"])
def verificar_rosto():
    data = request.json
    imagem_base64 = data.get("imagem")

    if not imagem_base64:
        return jsonify({"status": "erro", "mensagem": "Nenhuma imagem recebida"})

    # Converter imagem base64 para array OpenCV
    imagem_bytes = base64.b64decode(imagem_base64.split(",")[1])
    np_arr = np.frombuffer(imagem_bytes, np.uint8)
    frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

    # Processar rostos
    rostos_loc = face_recognition.face_locations(frame)
    encodings = face_recognition.face_encodings(frame, rostos_loc)

    for face_encoding in encodings:
        matches = face_recognition.compare_faces(rostos_conhecidos, face_encoding)
        face_distances = face_recognition.face_distance(rostos_conhecidos, face_encoding)
        best_match_index = np.argmin(face_distances)
        if matches[best_match_index]:
            nome = nomes_conhecidos[best_match_index]
            return jsonify({"status": "ok", "mensagem": f"Rosto reconhecido: {nome}"})

    return jsonify({"status": "falha", "mensagem": "Rosto não reconhecido"})

if __name__ == "__main__":
    app.run(debug=True)
