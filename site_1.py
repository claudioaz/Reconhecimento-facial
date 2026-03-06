from flask import Flask, render_template, request, jsonify
import os
import face_recognition
import json
import base64

app = Flask(__name__)

# Caminhos principais
PATH_SAVED = "static/saved/"
PATH_TEMP = "static/temp/"
JSON_FILE = "static/users.json"

os.makedirs(PATH_SAVED, exist_ok=True)
os.makedirs(PATH_TEMP, exist_ok=True)

# Funções auxiliares

def carregar_usuarios():
    """Carrega os usuários do arquivo JSON"""
    if not os.path.exists(JSON_FILE):
        return {"users": []}
    with open(JSON_FILE, "r", encoding="utf-8") as js:
        return json.load(js)

def salvar_usuarios(data):
    """Salva os usuários no arquivo JSON"""
    with open(JSON_FILE, "w", encoding="utf-8") as js:
        json.dump(data, js, indent=4, ensure_ascii=False)

def encode_face(image_path):
    """Transforma imagem em vetor facial"""
    image = face_recognition.load_image_file(image_path)
    faces = face_recognition.face_encodings(image)
    if len(faces) == 0:
        return None
    return faces[0]

# ROTAS PRINCIPAIS

@app.route("/")
def index():
    return render_template("main.html")

@app.route("/salvar")
def salvar():
    return render_template("salvar.html")

@app.route("/autenticar")
def autenticar():
    return render_template("autenticar.html")


# ROTA - CADASTRAR USUÁRIO (UPLOAD)
@app.route("/upload_cadastro", methods=["POST"])
def upload_cadastro():
    nome = request.form["nome"].strip().lower()
    nivel = int(request.form["nivel"])
    arquivo = request.files["imagem"]

    if not arquivo or arquivo.filename == "":
        return render_template("erro.html", mensagem="Nenhuma imagem enviada!")

    # Verifica tipo de imagem
    ext = os.path.splitext(arquivo.filename)[1].lower()
    if ext not in [".jpg", ".jpeg", ".png"]:
        return render_template("erro.html", mensagem="Formato inválido! Envie uma imagem JPG ou PNG.")

    filename = f"{nome}{ext}"
    path_save = os.path.join(PATH_SAVED, filename)
    temp_path = os.path.join(PATH_TEMP, "temp_face" + ext)

    # Carrega usuários
    data = carregar_usuarios()

    # Evita nomes duplicados
    for user in data["users"]:
        if user["nome"].lower() == nome:
            return render_template("erro.html", mensagem=f"O usuário '{nome}' já está cadastrado no sistema.")

    # Salva a imagem temporária corretamente
    arquivo.save(temp_path)

    # Lê o rosto para verificar duplicação
    nova_face = encode_face(temp_path)
    if nova_face is None:
        os.remove(temp_path)
        return render_template("erro.html", mensagem="Nenhum rosto detectado na imagem enviada.")

    # Verifica se o rosto já existe
    for user in data["users"]:
        known_path = os.path.join(PATH_SAVED, user["digital"])
        if os.path.exists(known_path):
            known_face = encode_face(known_path)
            if known_face is not None:
                distance = face_recognition.face_distance([known_face], nova_face)[0]
                if distance < 0.45:
                    os.remove(temp_path)
                    return render_template("erro.html", mensagem=f"Este rosto já pertence ao usuário '{user['nome']}'.")

    # Move a imagem para o local definitivo
    os.rename(temp_path, path_save)

    # Adiciona ao JSON
    data["users"].append({"nome": nome, "digital": filename, "nivel": nivel})
    salvar_usuarios(data)

    return render_template("sucesso.html", mensagem=f"Usuário '{nome}' cadastrado com sucesso!")


# ROTA DE AUTENTICAÇÃO (WEBCAM)
@app.route("/verificar", methods=["POST"])
def verificar():
    """Recebe imagem da webcam em base64 e compara"""
    data = carregar_usuarios()
    imagem64 = request.form["imagem"]
    imagem_bytes = base64.b64decode(imagem64.split(",")[1])
    temp_path = os.path.join(PATH_TEMP, "webcam.jpg")

    with open(temp_path, "wb") as f:
        f.write(imagem_bytes)

    imagem_teste = face_recognition.load_image_file(temp_path)
    rostos = face_recognition.face_encodings(imagem_teste)

    if len(rostos) == 0:
        return jsonify({"success": False, "mensagem": "Nenhum rosto detectado"})

    encoding_teste = rostos[0]

    for user in data["users"]:
        known_path = os.path.join(PATH_SAVED, user["digital"])
        if not os.path.exists(known_path):
            continue

        known_image = face_recognition.load_image_file(known_path)
        known_encodings = face_recognition.face_encodings(known_image)
        if len(known_encodings) == 0:
            continue

        distance = face_recognition.face_distance([known_encodings[0]], encoding_teste)[0]
        print(f"Comparando com {user['nome']} | Distância: {distance:.3f}")
        if distance < 0.45:
            return jsonify({
                "success": True,
                "nome": user["nome"],
                "nivel": user["nivel"],
                "digital": user["digital"]
            })

    return jsonify({"success": False, "mensagem": "Acesso negado"})

@app.route("/autenticado/<nome>/<nivel>/<digital>")
def autenticado(nome, nivel, digital):
    nivel = int(nivel)

    # Redireciona ou mostra páginas diferentes por nível
    if nivel == 1:
        return render_template("nivel1.html", nome=nome, digital=digital)
    elif nivel == 2:
        return render_template("nivel2.html", nome=nome, digital=digital)
    elif nivel == 3:
        return render_template("nivel3.html", nome=nome, digital=digital)
    else:
        return render_template("erro.html", mensagem="Nível de acesso desconhecido.")
    
# INÍCIO DO APP
if __name__ == "__main__":
    app.run(debug=True)