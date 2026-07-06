from flask import Flask, request, jsonify
import base64
import io
import re
import pdfplumber

app = Flask(__name__)

def extraire_infos(pdf_bytes):
    try:
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            texte = pdf.pages[0].extract_text()

        regex_nom_prenom = [r"Nom\s*:\s*([^\n]+?)\s+Matricule"]
        regex_matricule  = [r"Matricule\s*:\s*(\w+)"]
        regex_dates      = [r"du\s+(\d{2})/(\d{2})/(\d{4})\s+.*au\s+(\d{2})/(\d{2})/(\d{4})"]
        regex_action     = [r"Action de Formation\s*:\s*([A-Z]+\d+)"]

        def trouver_regex(texte, regex_list):
            for regex in regex_list:
                match = re.search(regex, texte)
                if match:
                    return match
            return None

        nom_prenom = trouver_regex(texte, regex_nom_prenom)
        matricule  = trouver_regex(texte, regex_matricule)
        dates      = trouver_regex(texte, regex_dates)
        action     = trouver_regex(texte, regex_action)

        manquants = []
        if not nom_prenom: manquants.append("Nom / Prénom")
        if not matricule:  manquants.append("Matricule")
        if not dates:      manquants.append("Dates")
        if not action:     manquants.append("Code Action")

        if manquants:
            return None, "Champs introuvables : " + ", ".join(manquants)

        parties = nom_prenom.group(1).strip().split()
        nom    = parties[0].upper()
        prenom = parties[1].upper() if len(parties) > 1 else ""

        nouveau_nom = (
            f"AF_{nom}_{prenom}_{matricule.group(1)}_"
            f"{dates.group(3)}_{dates.group(2)}_{dates.group(1)}_AU_"
            f"{dates.group(6)}_{dates.group(5)}_{dates.group(4)}_{action.group(1)}.pdf"
        )
        return nouveau_nom, None

    except Exception as e:
        return None, str(e)


@app.route('/extract-pdf', methods=['POST'])
def extract_pdf():
    try:
        data = request.json
        pdf_base64 = data.get('pdf_base64')

        if not pdf_base64:
            return jsonify({'success': False, 'error': 'Aucun PDF fourni'}), 400

        pdf_bytes = base64.b64decode(pdf_base64)
        nouveau_nom, erreur = extraire_infos(pdf_bytes)

        if nouveau_nom:
            return jsonify({'success': True, 'nouveau_nom': nouveau_nom})
        else:
            return jsonify({'success': False, 'error': erreur}), 422

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)