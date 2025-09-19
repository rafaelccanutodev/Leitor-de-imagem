from flask import Flask, render_template, request, send_file
from fpdf import FPDF
import easyocr
import os
from PIL import Image

app = Flask(__name__)
UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Inicializar EasyOCR com português
reader = easyocr.Reader(['pt'], gpu=False)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload():
    imagem = request.files['imagem']
    caminho_imagem = os.path.join(UPLOAD_FOLDER, imagem.filename)
    imagem.save(caminho_imagem)

    try:
        # OCR com EasyOCR
        resultados = reader.readtext(caminho_imagem, detail=0)
        texto = '\n'.join(resultados)

        # Separar texto por seções
        secoes = {}
        secao_atual = "Informações Gerais"

        for linha in texto.split('\n'):
            linha = linha.strip()
            if not linha:
                continue

            # Detectar início de seção (ex: "Network Setup", "Device Setup")
            if linha.isupper() and len(linha.split()) <= 4:
                secao_atual = linha
                secoes[secao_atual] = []
            else:
                secoes.setdefault(secao_atual, []).append(linha)

        # Salvar como TXT
        txt_path = os.path.join(UPLOAD_FOLDER, 'saida.txt')
        with open(txt_path, 'w', encoding='utf-8') as f:
            for titulo, linhas in secoes.items():
                f.write(f"\n=== {titulo} ===\n")
                for linha in linhas:
                    f.write(linha + '\n')

        # Criar PDF estilizado
        pdf_path = os.path.join(UPLOAD_FOLDER, 'saida.pdf')
        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)

        # Cabeçalho
        pdf.set_font("Arial", 'B', 16)
        pdf.set_text_color(0, 0, 128)
        pdf.cell(0, 10, "Relatório de Configuração OCR", ln=True, align='C')
        pdf.ln(10)

        # Conteúdo por seção
        for titulo, linhas in secoes.items():
            # Título da seção
            pdf.set_font("Arial", 'B', 14)
            pdf.set_text_color(0, 0, 0)
            pdf.cell(0, 10, titulo, ln=True)
            pdf.set_draw_color(180, 180, 180)
            pdf.line(10, pdf.get_y(), 200, pdf.get_y())
            pdf.ln(4)

            # Conteúdo da seção
            pdf.set_font("Arial", '', 12)
            for linha in linhas:
                linha = linha.encode('latin-1', 'replace').decode('latin-1')
                if ':' in linha:
                    campo, valor = linha.split(':', 1)
                    pdf.set_font("Arial", 'B', 12)
                    pdf.cell(50, 8, campo.strip() + ":", ln=0)
                    pdf.set_font("Arial", '', 12)
                    pdf.cell(0, 8, valor.strip(), ln=1)
                else:
                    pdf.multi_cell(0, 8, linha)
            pdf.ln(6)

        pdf.output(pdf_path)

        return f"""
        <h3>✅ OCR concluído com PDF organizado!</h3>
        <p><a href="/download/txt">Baixar TXT</a></p>
        <p><a href="/download/pdf">Baixar PDF</a></p>
        """

    except Exception as e:
        return f"<h3>❌ Erro ao processar imagem:</h3><pre>{str(e)}</pre>"

@app.route('/download/<tipo>')
def download(tipo):
    if tipo == 'txt':
        return send_file(os.path.join(UPLOAD_FOLDER, 'saida.txt'), as_attachment=True)
    elif tipo == 'pdf':
        return send_file(os.path.join(UPLOAD_FOLDER, 'saida.pdf'), as_attachment=True)
    else:
        return "Tipo de arquivo inválido."

if __name__ == '__main__':
    app.run(debug=True)
